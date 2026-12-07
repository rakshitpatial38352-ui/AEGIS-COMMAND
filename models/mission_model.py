"""Mission, Mission Assignments, History & Dashboard analytics model."""

from datetime import date
import pymysql
from database import query_all, query_one, execute_query, db_cursor
from models import (
    AppValidationError,
    ConflictError,
    NotFoundError,
    optional_str,
    parse_date,
    require_enum,
    require_str,
    serialize_row,
    serialize_rows,
)

MISSION_PRIORITIES = ("Low", "Medium", "High", "Critical")
MISSION_STATUSES = ("Planned", "Ongoing", "Completed", "Aborted", "Compromised")
MISSION_OUTCOMES = ("Pending", "Success", "Partial Success", "Failed", "Aborted")


def list_missions(search: str = "", status: str = "", priority: str = ""):
    """List missions with assigned agent counts and codename summary."""
    conditions = []
    params = []

    if search:
        like = f"%{search.strip()}%"
        conditions.append("(m.mission_code LIKE %s OR m.mission_name LIKE %s OR m.location LIKE %s OR m.objectives LIKE %s)")
        params.extend([like, like, like, like])
    if status:
        conditions.append("m.status = %s")
        params.append(status.strip())
    if priority:
        conditions.append("m.priority = %s")
        params.append(priority.strip())

    where_sql = ("WHERE " + " AND ".join(conditions)) if conditions else ""
    sql = f"""
        SELECT
            m.mission_id,
            m.mission_code,
            m.mission_name,
            m.objectives,
            m.location,
            m.start_date,
            m.end_date,
            m.priority,
            m.status,
            m.created_at,
            COUNT(DISTINCT ma.agent_id) AS assigned_count,
            COUNT(DISTINCT ir.report_id) AS report_count,
            GROUP_CONCAT(DISTINCT a.codename ORDER BY a.codename SEPARATOR ', ') AS assigned_codenames
        FROM missions m
        LEFT JOIN mission_assignments ma ON m.mission_id = ma.mission_id
        LEFT JOIN agents a ON ma.agent_id = a.agent_id
        LEFT JOIN intelligence_reports ir ON m.mission_id = ir.mission_id
        {where_sql}
        GROUP BY m.mission_id
        ORDER BY FIELD(m.status, 'Ongoing', 'Planned', 'Compromised', 'Completed', 'Aborted'), m.start_date DESC
    """
    return serialize_rows(query_all(sql, tuple(params)))


def get_mission_detail(mission_id: int):
    """Fetch full mission info, assigned agents, and linked intelligence reports."""
    mission = query_one("SELECT * FROM missions WHERE mission_id = %s", (mission_id,))
    if not mission:
        raise NotFoundError("Mission not found.")

    assignments = query_all(
        """
        SELECT ma.assignment_id, ma.mission_id, ma.agent_id, a.codename, a.real_identity,
               a.clearance_level, a.status AS agent_status,
               ma.role_in_mission, ma.assigned_date, ma.completion_date,
               ma.mission_outcome, ma.performance_rating, ma.performance_notes
        FROM mission_assignments ma
        JOIN agents a ON ma.agent_id = a.agent_id
        WHERE ma.mission_id = %s
        ORDER BY ma.assigned_date ASC, a.codename ASC
        """,
        (mission_id,),
    )
    reports = query_all(
        """
        SELECT report_id, informant_name, informant_reliability, report_title,
               report_date, confidentiality_level
        FROM intelligence_reports
        WHERE mission_id = %s
        ORDER BY report_date DESC
        """,
        (mission_id,),
    )
    out = serialize_row(mission)
    out["assignments"] = serialize_rows(assignments)
    out["reports"] = serialize_rows(reports)
    return out


def _validate_mission_payload(data: dict):
    mission_code = require_str(data, "mission_code", "Mission code", 32).upper()
    mission_name = require_str(data, "mission_name", "Mission name", 150)
    objectives = require_str(data, "objectives", "Objectives", 4000)
    location = require_str(data, "location", "Location", 150)
    start_date = parse_date(data.get("start_date"), "Start date", required=True)
    end_date = parse_date(data.get("end_date"), "End date", required=False)
    if end_date and end_date < start_date:
        raise AppValidationError("End date cannot be earlier than start date.")
    priority = require_enum(data, "priority", "Priority", MISSION_PRIORITIES, "High")
    status = require_enum(data, "status", "Status", MISSION_STATUSES, "Planned")
    return {
        "mission_code": mission_code,
        "mission_name": mission_name,
        "objectives": objectives,
        "location": location,
        "start_date": start_date,
        "end_date": end_date,
        "priority": priority,
        "status": status,
    }


def create_mission(data: dict):
    """Create a new mission and optionally assign initial agents."""
    payload = _validate_mission_payload(data)
    try:
        res = execute_query(
            """
            INSERT INTO missions (mission_code, mission_name, objectives, location, start_date, end_date, priority, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                payload["mission_code"],
                payload["mission_name"],
                payload["objectives"],
                payload["location"],
                payload["start_date"],
                payload["end_date"],
                payload["priority"],
                payload["status"],
            ),
        )
    except pymysql.IntegrityError as exc:
        raise ConflictError("A mission with this mission code already exists.") from exc

    mission_id = res["lastrowid"]
    initial_agents = data.get("agent_ids")
    if isinstance(initial_agents, list) and initial_agents:
        assign_agents_to_mission(
            mission_id,
            [{"agent_id": aid, "role_in_mission": "Field Operative"} for aid in initial_agents],
        )
    return get_mission_detail(mission_id)


def update_mission(mission_id: int, data: dict):
    """Update mission metadata."""
    if not query_one("SELECT mission_id FROM missions WHERE mission_id = %s", (mission_id,)):
        raise NotFoundError("Mission not found.")
    payload = _validate_mission_payload(data)
    try:
        execute_query(
            """
            UPDATE missions
            SET mission_code = %s, mission_name = %s, objectives = %s, location = %s,
                start_date = %s, end_date = %s, priority = %s, status = %s
            WHERE mission_id = %s
            """,
            (
                payload["mission_code"],
                payload["mission_name"],
                payload["objectives"],
                payload["location"],
                payload["start_date"],
                payload["end_date"],
                payload["priority"],
                payload["status"],
                mission_id,
            ),
        )
    except pymysql.IntegrityError as exc:
        raise ConflictError("Another mission already uses this mission code.") from exc
    return get_mission_detail(mission_id)


def delete_mission(mission_id: int):
    """Delete a mission."""
    res = execute_query("DELETE FROM missions WHERE mission_id = %s", (mission_id,))
    if res["rowcount"] == 0:
        raise NotFoundError("Mission not found.")
    return True


def assign_agents_to_mission(mission_id: int, assignments: list):
    """Assign one or multiple agents to a mission."""
    mission = query_one("SELECT mission_id, status FROM missions WHERE mission_id = %s", (mission_id,))
    if not mission:
        raise NotFoundError("Mission not found.")
    if not isinstance(assignments, list) or len(assignments) == 0:
        raise AppValidationError("Please select at least one agent to assign.")

    today = date.today().isoformat()
    with db_cursor(commit=True) as cursor:
        for item in assignments:
            try:
                agent_id = int(item.get("agent_id"))
            except (TypeError, ValueError) as exc:
                raise AppValidationError("Invalid agent ID in assignment list.") from exc

            cursor.execute("SELECT agent_id FROM agents WHERE agent_id = %s", (agent_id,))
            if not cursor.fetchone():
                raise NotFoundError(f"Agent ID {agent_id} not found.")

            role = require_str(item, "role_in_mission", "Role in mission", 100) if item.get("role_in_mission") else "Field Operative"
            assigned_date = parse_date(item.get("assigned_date"), "Assigned date", required=False) or today
            notes = optional_str(item, "performance_notes", 1000)

            cursor.execute(
                """
                INSERT INTO mission_assignments (mission_id, agent_id, role_in_mission, assigned_date, performance_notes)
                VALUES (%s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    role_in_mission = VALUES(role_in_mission),
                    performance_notes = COALESCE(VALUES(performance_notes), performance_notes)
                """,
                (mission_id, agent_id, role, assigned_date, notes),
            )
            if mission["status"] == "Ongoing":
                cursor.execute(
                    "UPDATE agents SET status = 'On Mission' WHERE agent_id = %s AND status IN ('Active', 'Standby')",
                    (agent_id,),
                )
    return get_mission_detail(mission_id)


def remove_agent_from_mission(mission_id: int, agent_id: int):
    """Remove an agent from a mission assignment."""
    res = execute_query(
        "DELETE FROM mission_assignments WHERE mission_id = %s AND agent_id = %s",
        (mission_id, agent_id),
    )
    if res["rowcount"] == 0:
        raise NotFoundError("Mission assignment not found.")
    return get_mission_detail(mission_id)


def record_mission_outcome(mission_id: int, data: dict):
    """Update mission status and record outcomes, completion dates & ratings in mission_assignments."""
    mission = query_one("SELECT * FROM missions WHERE mission_id = %s", (mission_id,))
    if not mission:
        raise NotFoundError("Mission not found.")

    new_status = require_enum(data, "status", "Mission status", MISSION_STATUSES, mission["status"])
    completion_date = parse_date(data.get("completion_date"), "Completion date", required=False) or date.today().isoformat()
    default_outcome = require_enum(data, "mission_outcome", "Mission outcome", MISSION_OUTCOMES, "Success")
    agent_outcomes = data.get("agent_outcomes", [])

    with db_cursor(commit=True) as cursor:
        cursor.execute(
            """
            UPDATE missions
            SET status = %s,
                end_date = CASE WHEN %s IN ('Completed', 'Aborted') THEN COALESCE(%s, end_date) ELSE end_date END
            WHERE mission_id = %s
            """,
            (new_status, new_status, completion_date, mission_id),
        )

        if isinstance(agent_outcomes, list) and agent_outcomes:
            for ao in agent_outcomes:
                try:
                    agent_id = int(ao.get("agent_id"))
                except (TypeError, ValueError) as exc:
                    raise AppValidationError("Invalid agent_id in agent_outcomes.") from exc
                outcome = require_enum(ao, "mission_outcome", "Agent mission outcome", MISSION_OUTCOMES, default_outcome)
                rating = ao.get("performance_rating")
                if rating is not None and str(rating).strip() != "":
                    try:
                        rating = int(rating)
                    except (TypeError, ValueError) as exc:
                        raise AppValidationError("Performance rating must be an integer between 1 and 10.") from exc
                    if rating < 1 or rating > 10:
                        raise AppValidationError("Performance rating must be between 1 and 10.")
                else:
                    rating = None
                notes = optional_str(ao, "performance_notes", 2000)

                cursor.execute(
                    """
                    UPDATE mission_assignments
                    SET mission_outcome = %s,
                        completion_date = %s,
                        performance_rating = %s,
                        performance_notes = COALESCE(%s, performance_notes)
                    WHERE mission_id = %s AND agent_id = %s
                    """,
                    (outcome, completion_date if new_status in ("Completed", "Aborted") else None, rating, notes, mission_id, agent_id),
                )
        elif new_status in ("Completed", "Aborted"):
            cursor.execute(
                """
                UPDATE mission_assignments
                SET mission_outcome = %s,
                    completion_date = COALESCE(completion_date, %s)
                WHERE mission_id = %s
                """,
                (default_outcome, completion_date, mission_id),
            )

        # Free agents whose only ongoing mission just concluded
        if new_status in ("Completed", "Aborted"):
            cursor.execute(
                """
                UPDATE agents a
                SET a.status = 'Active'
                WHERE a.status = 'On Mission'
                  AND NOT EXISTS (
                      SELECT 1
                      FROM mission_assignments ma
                      JOIN missions m ON ma.mission_id = m.mission_id
                      WHERE ma.agent_id = a.agent_id AND m.status = 'Ongoing'
                  )
                """
            )

    return get_mission_detail(mission_id)


def list_mission_history(search: str = "", outcome: str = "", agent_id: str = ""):
    """Return completed/aborted missions and detailed agent assignment history."""
    mission_conds = ["m.status IN ('Completed', 'Aborted')"]
    mission_params = []

    if search:
        like = f"%{search.strip()}%"
        mission_conds.append("(m.mission_code LIKE %s OR m.mission_name LIKE %s OR m.location LIKE %s)")
        mission_params.extend([like, like, like])

    missions = query_all(
        f"""
        SELECT
            m.mission_id, m.mission_code, m.mission_name, m.objectives, m.location,
            m.start_date, m.end_date, m.priority, m.status,
            MAX(ma.completion_date) AS completion_date,
            COUNT(DISTINCT ma.agent_id) AS agent_count,
            ROUND(AVG(ma.performance_rating), 1) AS avg_rating,
            GROUP_CONCAT(DISTINCT a.codename ORDER BY a.codename SEPARATOR ', ') AS agents_involved,
            GROUP_CONCAT(DISTINCT ma.mission_outcome SEPARATOR ', ') AS outcomes_summary
        FROM missions m
        LEFT JOIN mission_assignments ma ON m.mission_id = ma.mission_id
        LEFT JOIN agents a ON ma.agent_id = a.agent_id
        WHERE {' AND '.join(mission_conds)}
        GROUP BY m.mission_id
        ORDER BY COALESCE(MAX(ma.completion_date), m.end_date, m.start_date) DESC
        """,
        tuple(mission_params),
    )

    hist_conds = []
    hist_params = []
    if search:
        like = f"%{search.strip()}%"
        hist_conds.append("(m.mission_code LIKE %s OR m.mission_name LIKE %s OR a.codename LIKE %s OR ma.role_in_mission LIKE %s)")
        hist_params.extend([like, like, like, like])
    if outcome:
        hist_conds.append("ma.mission_outcome = %s")
        hist_params.append(outcome.strip())
    if agent_id:
        try:
            hist_conds.append("a.agent_id = %s")
            hist_params.append(int(agent_id))
        except ValueError:
            pass

    hist_where = ("WHERE " + " AND ".join(hist_conds)) if hist_conds else ""
    assignments = query_all(
        f"""
        SELECT
            ma.assignment_id, ma.mission_id, m.mission_code, m.mission_name, m.location,
            m.status AS mission_status,
            a.agent_id, a.codename, a.real_identity,
            ma.role_in_mission, ma.assigned_date, ma.completion_date,
            ma.mission_outcome, ma.performance_rating, ma.performance_notes
        FROM mission_assignments ma
        JOIN missions m ON ma.mission_id = m.mission_id
        JOIN agents a ON ma.agent_id = a.agent_id
        {hist_where}
        ORDER BY COALESCE(ma.completion_date, ma.assigned_date) DESC, ma.assignment_id DESC
        """,
        tuple(hist_params),
    )

    return {
        "completed_missions": serialize_rows(missions),
        "agent_history": serialize_rows(assignments),
    }


def get_dashboard_overview():
    """Compute live KPIs, chart data, recent missions, and latest intelligence reports."""
    kpis = query_one(
        """
        SELECT
            (SELECT COUNT(*) FROM agents WHERE status IN ('Active', 'On Mission')) AS active_agents,
            (SELECT COUNT(*) FROM agents) AS total_agents,
            (SELECT COUNT(*) FROM missions) AS total_missions,
            (SELECT COUNT(*) FROM missions WHERE status = 'Ongoing') AS ongoing_missions,
            (SELECT COUNT(*) FROM missions WHERE status = 'Completed') AS completed_missions,
            (SELECT COUNT(*) FROM equipment WHERE availability_status = 'Available' AND condition_status = 'Operational') AS available_equipment,
            (SELECT COUNT(*) FROM equipment) AS total_equipment,
            (SELECT COUNT(*) FROM teams WHERE status = 'Active') AS active_teams
        """
    )

    mission_status_stats = query_all(
        """
        SELECT status, COUNT(*) AS count
        FROM missions
        GROUP BY status
        ORDER BY FIELD(status, 'Ongoing', 'Planned', 'Completed', 'Compromised', 'Aborted')
        """
    )

    mission_monthly = query_all(
        """
        SELECT DATE_FORMAT(start_date, '%%Y-%%m') AS month_key,
               DATE_FORMAT(start_date, '%%b %%Y') AS month_label,
               COUNT(*) AS total,
               SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END) AS completed,
               SUM(CASE WHEN status = 'Ongoing' THEN 1 ELSE 0 END) AS ongoing
        FROM missions
        GROUP BY month_key, month_label
        ORDER BY month_key ASC
        LIMIT 12
        """
    )

    agent_status_stats = query_all(
        """
        SELECT status, COUNT(*) AS count
        FROM agents
        GROUP BY status
        ORDER BY FIELD(status, 'On Mission', 'Active', 'Standby', 'Retired', 'MIA')
        """
    )

    agent_clearance_stats = query_all(
        """
        SELECT clearance_level, COUNT(*) AS count
        FROM agents
        GROUP BY clearance_level
        """
    )

    recent_missions = query_all(
        """
        SELECT m.mission_id, m.mission_code, m.mission_name, m.location,
               m.priority, m.status, m.start_date, m.end_date,
               COUNT(DISTINCT ma.agent_id) AS agent_count
        FROM missions m
        LEFT JOIN mission_assignments ma ON m.mission_id = ma.mission_id
        GROUP BY m.mission_id
        ORDER BY m.updated_at DESC, m.start_date DESC
        LIMIT 6
        """
    )

    latest_reports = query_all(
        """
        SELECT ir.report_id, ir.report_title, ir.informant_name, ir.informant_reliability,
               ir.report_date, ir.confidentiality_level,
               m.mission_code, m.mission_name
        FROM intelligence_reports ir
        JOIN missions m ON ir.mission_id = m.mission_id
        ORDER BY ir.report_date DESC, ir.report_id DESC
        LIMIT 6
        """
    )

    return {
        "kpis": kpis,
        "charts": {
            "mission_status": mission_status_stats,
            "mission_monthly": mission_monthly,
            "agent_status": agent_status_stats,
            "agent_clearance": agent_clearance_stats,
        },
        "recent_missions": serialize_rows(recent_missions),
        "latest_reports": serialize_rows(latest_reports),
    }
