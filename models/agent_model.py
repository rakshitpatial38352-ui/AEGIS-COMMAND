"""Agent & Skill data access and business logic."""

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
    validate_email,
)

CLEARANCE_LEVELS = ("Confidential", "Secret", "Top Secret", "Eyes Only")
AGENT_STATUSES = ("Active", "On Mission", "Standby", "Retired", "MIA")
PROFICIENCY_LEVELS = ("Novice", "Proficient", "Expert", "Master")


def list_agents(search: str = "", status: str = "", clearance: str = ""):
    """List all agents with aggregated skill and active mission counts."""
    conditions = []
    params = []

    if search:
        like = f"%{search.strip()}%"
        conditions.append("(a.codename LIKE %s OR a.real_identity LIKE %s OR a.email LIKE %s OR a.contact_details LIKE %s)")
        params.extend([like, like, like, like])
    if status:
        conditions.append("a.status = %s")
        params.append(status.strip())
    if clearance:
        conditions.append("a.clearance_level = %s")
        params.append(clearance.strip())

    where_sql = ("WHERE " + " AND ".join(conditions)) if conditions else ""
    sql = f"""
        SELECT
            a.agent_id,
            a.codename,
            a.real_identity,
            a.contact_details,
            a.email,
            a.clearance_level,
            a.joining_date,
            a.status,
            a.created_at,
            COUNT(DISTINCT ask.skill_id) AS skill_count,
            COUNT(DISTINCT ma.mission_id) AS total_missions,
            SUM(CASE WHEN m.status = 'Ongoing' THEN 1 ELSE 0 END) AS ongoing_missions,
            GROUP_CONCAT(DISTINCT s.skill_name ORDER BY s.skill_name SEPARATOR ', ') AS skills_summary
        FROM agents a
        LEFT JOIN agent_skills ask ON a.agent_id = ask.agent_id
        LEFT JOIN skills s ON ask.skill_id = s.skill_id
        LEFT JOIN mission_assignments ma ON a.agent_id = ma.agent_id
        LEFT JOIN missions m ON ma.mission_id = m.mission_id
        {where_sql}
        GROUP BY a.agent_id
        ORDER BY a.agent_id DESC
    """
    return serialize_rows(query_all(sql, tuple(params)))


def get_agent_profile(agent_id: int):
    """Return full agent profile including skills, equipment, teams, and mission history."""
    agent = query_one("SELECT * FROM agents WHERE agent_id = %s", (agent_id,))
    if not agent:
        raise NotFoundError("Agent not found.")

    skills = query_all(
        """
        SELECT ask.agent_skill_id, s.skill_id, s.skill_name, s.category,
               ask.proficiency_level, ask.specialization_notes
        FROM agent_skills ask
        JOIN skills s ON ask.skill_id = s.skill_id
        WHERE ask.agent_id = %s
        ORDER BY FIELD(ask.proficiency_level, 'Master', 'Expert', 'Proficient', 'Novice'), s.skill_name
        """,
        (agent_id,),
    )
    equipment = query_all(
        """
        SELECT equipment_id, equipment_name, serial_number, category, condition_status, assigned_date
        FROM equipment
        WHERE assigned_agent_id = %s
        ORDER BY equipment_name
        """,
        (agent_id,),
    )
    teams = query_all(
        """
        SELECT t.team_id, t.team_name, t.status, tm.member_role, tm.joined_date,
               (t.team_leader_id = %s) AS is_leader
        FROM team_members tm
        JOIN teams t ON tm.team_id = t.team_id
        WHERE tm.agent_id = %s
        ORDER BY t.team_name
        """,
        (agent_id, agent_id),
    )
    missions = query_all(
        """
        SELECT m.mission_id, m.mission_code, m.mission_name, m.location, m.status AS mission_status,
               ma.role_in_mission, ma.assigned_date, ma.completion_date,
               ma.mission_outcome, ma.performance_rating, ma.performance_notes
        FROM mission_assignments ma
        JOIN missions m ON ma.mission_id = m.mission_id
        WHERE ma.agent_id = %s
        ORDER BY ma.assigned_date DESC
        """,
        (agent_id,),
    )

    profile = serialize_row(agent)
    profile["skills"] = serialize_rows(skills)
    profile["equipment"] = serialize_rows(equipment)
    profile["teams"] = serialize_rows(teams)
    profile["missions"] = serialize_rows(missions)
    return profile


def _validate_agent_payload(data: dict):
    codename = require_str(data, "codename", "Codename", 64).upper()
    real_identity = require_str(data, "real_identity", "Real identity", 120)
    contact_details = require_str(data, "contact_details", "Contact details", 120)
    email = validate_email(require_str(data, "email", "Email", 120).lower())
    clearance_level = require_enum(data, "clearance_level", "Clearance level", CLEARANCE_LEVELS, "Top Secret")
    joining_date = parse_date(data.get("joining_date"), "Joining date", required=True)
    status = require_enum(data, "status", "Status", AGENT_STATUSES, "Active")
    return {
        "codename": codename,
        "real_identity": real_identity,
        "contact_details": contact_details,
        "email": email,
        "clearance_level": clearance_level,
        "joining_date": joining_date,
        "status": status,
    }


def create_agent(data: dict):
    """Create a new secret agent record."""
    payload = _validate_agent_payload(data)
    try:
        res = execute_query(
            """
            INSERT INTO agents (codename, real_identity, contact_details, email, clearance_level, joining_date, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                payload["codename"],
                payload["real_identity"],
                payload["contact_details"],
                payload["email"],
                payload["clearance_level"],
                payload["joining_date"],
                payload["status"],
            ),
        )
    except pymysql.IntegrityError as exc:
        raise ConflictError("An agent with this codename or email already exists.") from exc
    return get_agent_profile(res["lastrowid"])


def update_agent(agent_id: int, data: dict):
    """Update an existing agent record."""
    if not query_one("SELECT agent_id FROM agents WHERE agent_id = %s", (agent_id,)):
        raise NotFoundError("Agent not found.")
    payload = _validate_agent_payload(data)
    try:
        execute_query(
            """
            UPDATE agents
            SET codename = %s, real_identity = %s, contact_details = %s,
                email = %s, clearance_level = %s, joining_date = %s, status = %s
            WHERE agent_id = %s
            """,
            (
                payload["codename"],
                payload["real_identity"],
                payload["contact_details"],
                payload["email"],
                payload["clearance_level"],
                payload["joining_date"],
                payload["status"],
                agent_id,
            ),
        )
    except pymysql.IntegrityError as exc:
        raise ConflictError("Another agent already uses this codename or email.") from exc
    return get_agent_profile(agent_id)


def delete_agent(agent_id: int):
    """Delete an agent record."""
    res = execute_query("DELETE FROM agents WHERE agent_id = %s", (agent_id,))
    if res["rowcount"] == 0:
        raise NotFoundError("Agent not found.")
    return True


def list_skills():
    """Return all master skills with usage counts."""
    return serialize_rows(
        query_all(
            """
            SELECT s.skill_id, s.skill_name, s.category, s.description,
                   COUNT(ask.agent_id) AS agent_count
            FROM skills s
            LEFT JOIN agent_skills ask ON s.skill_id = ask.skill_id
            GROUP BY s.skill_id
            ORDER BY s.skill_name
            """
        )
    )


def create_skill(data: dict):
    """Add a new master skill to the catalog."""
    skill_name = require_str(data, "skill_name", "Skill name", 80)
    category = require_str(data, "category", "Category", 60)
    description = require_str(data, "description", "Description", 1000)
    try:
        res = execute_query(
            "INSERT INTO skills (skill_name, category, description) VALUES (%s, %s, %s)",
            (skill_name, category, description),
        )
    except pymysql.IntegrityError as exc:
        raise ConflictError("Skill with this name already exists.") from exc
    return serialize_row(query_one("SELECT * FROM skills WHERE skill_id = %s", (res["lastrowid"],)))


def assign_skill_to_agent(agent_id: int, data: dict):
    """Assign or update a skill for an agent."""
    if not query_one("SELECT agent_id FROM agents WHERE agent_id = %s", (agent_id,)):
        raise NotFoundError("Agent not found.")
    try:
        skill_id = int(data.get("skill_id"))
    except (TypeError, ValueError) as exc:
        raise AppValidationError("Valid skill_id is required.") from exc
    if not query_one("SELECT skill_id FROM skills WHERE skill_id = %s", (skill_id,)):
        raise NotFoundError("Skill not found.")

    proficiency = require_enum(data, "proficiency_level", "Proficiency level", PROFICIENCY_LEVELS, "Proficient")
    notes = optional_str(data, "specialization_notes", 255)

    with db_cursor(commit=True) as cursor:
        cursor.execute(
            """
            INSERT INTO agent_skills (agent_id, skill_id, proficiency_level, specialization_notes)
            VALUES (%s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                proficiency_level = VALUES(proficiency_level),
                specialization_notes = VALUES(specialization_notes)
            """,
            (agent_id, skill_id, proficiency, notes),
        )
    return get_agent_profile(agent_id)


def remove_skill_from_agent(agent_id: int, skill_id: int):
    """Unlink a skill from an agent."""
    res = execute_query(
        "DELETE FROM agent_skills WHERE agent_id = %s AND skill_id = %s",
        (agent_id, skill_id),
    )
    if res["rowcount"] == 0:
        raise NotFoundError("Agent skill mapping not found.")
    return get_agent_profile(agent_id)
