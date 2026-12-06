"""Teams & Team Members management model."""

from datetime import date
import pymysql
from database import query_all, query_one, execute_query, db_cursor
from models import (
    AppValidationError,
    ConflictError,
    NotFoundError,
    parse_date,
    require_enum,
    require_str,
    serialize_row,
    serialize_rows,
)

TEAM_STATUSES = ("Active", "Standby", "Disbanded")


def list_teams(search: str = "", status: str = ""):
    """List teams with leader details and member counts."""
    conditions = []
    params = []
    if search:
        like = f"%{search.strip()}%"
        conditions.append("(t.team_name LIKE %s OR t.description LIKE %s OR COALESCE(a.codename,'') LIKE %s)")
        params.extend([like, like, like])
    if status:
        conditions.append("t.status = %s")
        params.append(status.strip())

    where_sql = ("WHERE " + " AND ".join(conditions)) if conditions else ""
    sql = f"""
        SELECT
            t.team_id, t.team_name, t.team_leader_id, t.description, t.status, t.created_at,
            a.codename AS leader_codename, a.real_identity AS leader_name,
            COUNT(DISTINCT tm.agent_id) AS member_count,
            GROUP_CONCAT(DISTINCT m_ag.codename ORDER BY m_ag.codename SEPARATOR ', ') AS member_codenames
        FROM teams t
        LEFT JOIN agents a ON t.team_leader_id = a.agent_id
        LEFT JOIN team_members tm ON t.team_id = tm.team_id
        LEFT JOIN agents m_ag ON tm.agent_id = m_ag.agent_id
        {where_sql}
        GROUP BY t.team_id
        ORDER BY FIELD(t.status, 'Active', 'Standby', 'Disbanded'), t.team_name ASC
    """
    return serialize_rows(query_all(sql, tuple(params)))


def get_team_detail(team_id: int):
    """Fetch a single team and its full member roster."""
    team = query_one(
        """
        SELECT t.*, a.codename AS leader_codename, a.real_identity AS leader_name
        FROM teams t
        LEFT JOIN agents a ON t.team_leader_id = a.agent_id
        WHERE t.team_id = %s
        """,
        (team_id,),
    )
    if not team:
        raise NotFoundError("Team not found.")

    members = query_all(
        """
        SELECT tm.team_member_id, tm.team_id, tm.agent_id, tm.member_role, tm.joined_date,
               a.codename, a.real_identity, a.clearance_level, a.status AS agent_status,
               (t.team_leader_id = tm.agent_id) AS is_leader
        FROM team_members tm
        JOIN teams t ON tm.team_id = t.team_id
        JOIN agents a ON tm.agent_id = a.agent_id
        WHERE tm.team_id = %s
        ORDER BY (t.team_leader_id = tm.agent_id) DESC, a.codename ASC
        """,
        (team_id,),
    )
    out = serialize_row(team)
    out["members"] = serialize_rows(members)
    return out


def _validate_team_payload(data: dict):
    team_name = require_str(data, "team_name", "Team name", 100)
    description = require_str(data, "description", "Description", 2000)
    status = require_enum(data, "status", "Status", TEAM_STATUSES, "Active")

    raw_leader = data.get("team_leader_id")
    leader_id = None
    if raw_leader is not None and str(raw_leader).strip() != "":
        try:
            leader_id = int(raw_leader)
        except (TypeError, ValueError) as exc:
            raise AppValidationError("Invalid team leader ID.") from exc
        if not query_one("SELECT agent_id FROM agents WHERE agent_id = %s", (leader_id,)):
            raise NotFoundError("Selected team leader agent does not exist.")

    return {
        "team_name": team_name,
        "team_leader_id": leader_id,
        "description": description,
        "status": status,
    }


def create_team(data: dict):
    """Create a new team and optionally add the leader & initial members."""
    payload = _validate_team_payload(data)
    try:
        res = execute_query(
            "INSERT INTO teams (team_name, team_leader_id, description, status) VALUES (%s, %s, %s, %s)",
            (payload["team_name"], payload["team_leader_id"], payload["description"], payload["status"]),
        )
    except pymysql.IntegrityError as exc:
        raise ConflictError("A team with this name already exists.") from exc

    team_id = res["lastrowid"]
    today = date.today().isoformat()
    with db_cursor(commit=True) as cursor:
        if payload["team_leader_id"]:
            cursor.execute(
                """
                INSERT IGNORE INTO team_members (team_id, agent_id, member_role, joined_date)
                VALUES (%s, %s, 'Team Leader', %s)
                """,
                (team_id, payload["team_leader_id"], today),
            )
        member_ids = data.get("member_ids")
        if isinstance(member_ids, list):
            for mid in member_ids:
                try:
                    aid = int(mid)
                except (TypeError, ValueError):
                    continue
                if aid != payload["team_leader_id"]:
                    cursor.execute(
                        """
                        INSERT IGNORE INTO team_members (team_id, agent_id, member_role, joined_date)
                        VALUES (%s, %s, 'Field Operative', %s)
                        """,
                        (team_id, aid, today),
                    )
    return get_team_detail(team_id)


def update_team(team_id: int, data: dict):
    """Update team details and ensure team leader is part of roster if specified."""
    if not query_one("SELECT team_id FROM teams WHERE team_id = %s", (team_id,)):
        raise NotFoundError("Team not found.")
    payload = _validate_team_payload(data)
    try:
        execute_query(
            "UPDATE teams SET team_name = %s, team_leader_id = %s, description = %s, status = %s WHERE team_id = %s",
            (payload["team_name"], payload["team_leader_id"], payload["description"], payload["status"], team_id),
        )
    except pymysql.IntegrityError as exc:
        raise ConflictError("Another team already uses this name.") from exc

    if payload["team_leader_id"]:
        execute_query(
            """
            INSERT IGNORE INTO team_members (team_id, agent_id, member_role, joined_date)
            VALUES (%s, %s, 'Team Leader', %s)
            """,
            (team_id, payload["team_leader_id"], date.today().isoformat()),
        )
    return get_team_detail(team_id)


def delete_team(team_id: int):
    """Delete a team."""
    res = execute_query("DELETE FROM teams WHERE team_id = %s", (team_id,))
    if res["rowcount"] == 0:
        raise NotFoundError("Team not found.")
    return True


def add_team_members(team_id: int, members: list):
    """Add one or more agents to a team."""
    if not query_one("SELECT team_id FROM teams WHERE team_id = %s", (team_id,)):
        raise NotFoundError("Team not found.")
    if not isinstance(members, list) or not members:
        raise AppValidationError("Select at least one agent to add.")

    today = date.today().isoformat()
    with db_cursor(commit=True) as cursor:
        for item in members:
            try:
                agent_id = int(item.get("agent_id"))
            except (TypeError, ValueError) as exc:
                raise AppValidationError("Invalid agent ID.") from exc
            cursor.execute("SELECT agent_id FROM agents WHERE agent_id = %s", (agent_id,))
            if not cursor.fetchone():
                raise NotFoundError(f"Agent ID {agent_id} not found.")
            role = require_str(item, "member_role", "Member role", 80) if item.get("member_role") else "Field Operative"
            joined = parse_date(item.get("joined_date"), "Joined date", required=False) or today
            cursor.execute(
                """
                INSERT INTO team_members (team_id, agent_id, member_role, joined_date)
                VALUES (%s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE member_role = VALUES(member_role)
                """,
                (team_id, agent_id, role, joined),
            )
    return get_team_detail(team_id)


def remove_team_member(team_id: int, agent_id: int):
    """Remove an agent from a team (and clear leader if they were leader)."""
    res = execute_query("DELETE FROM team_members WHERE team_id = %s AND agent_id = %s", (team_id, agent_id))
    if res["rowcount"] == 0:
        raise NotFoundError("Team member not found.")
    execute_query(
        "UPDATE teams SET team_leader_id = NULL WHERE team_id = %s AND team_leader_id = %s",
        (team_id, agent_id),
    )
    return get_team_detail(team_id)
