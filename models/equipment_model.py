"""Equipment & gadgets management model."""

from datetime import date
import pymysql
from database import query_all, query_one, execute_query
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

EQUIPMENT_CATEGORIES = ("Surveillance", "Weaponry", "Comms", "Cyber", "Extraction", "Disguise", "Medical")
CONDITION_STATUSES = ("Operational", "Needs Maintenance", "Damaged", "Decommissioned")
AVAILABILITY_STATUSES = ("Available", "Assigned", "In Maintenance", "Retired")


def list_equipment(search: str = "", category: str = "", availability: str = "", condition: str = ""):
    """List equipment items with assigned agent details."""
    conditions = []
    params = []

    if search:
        like = f"%{search.strip()}%"
        conditions.append("(e.equipment_name LIKE %s OR e.serial_number LIKE %s OR COALESCE(e.notes,'') LIKE %s OR COALESCE(a.codename,'') LIKE %s)")
        params.extend([like, like, like, like])
    if category:
        conditions.append("e.category = %s")
        params.append(category.strip())
    if availability:
        conditions.append("e.availability_status = %s")
        params.append(availability.strip())
    if condition:
        conditions.append("e.condition_status = %s")
        params.append(condition.strip())

    where_sql = ("WHERE " + " AND ".join(conditions)) if conditions else ""
    sql = f"""
        SELECT
            e.equipment_id, e.equipment_name, e.serial_number, e.category,
            e.condition_status, e.availability_status, e.assigned_agent_id,
            e.assigned_date, e.notes,
            a.codename AS assigned_agent_codename,
            a.real_identity AS assigned_agent_name
        FROM equipment e
        LEFT JOIN agents a ON e.assigned_agent_id = a.agent_id
        {where_sql}
        ORDER BY e.equipment_id DESC
    """
    return serialize_rows(query_all(sql, tuple(params)))


def get_equipment(equipment_id: int):
    """Fetch a single equipment item."""
    row = query_one(
        """
        SELECT e.*, a.codename AS assigned_agent_codename
        FROM equipment e
        LEFT JOIN agents a ON e.assigned_agent_id = a.agent_id
        WHERE e.equipment_id = %s
        """,
        (equipment_id,),
    )
    if not row:
        raise NotFoundError("Equipment not found.")
    return serialize_row(row)


def _validate_equipment_payload(data: dict):
    name = require_str(data, "equipment_name", "Equipment name", 120)
    serial = require_str(data, "serial_number", "Serial number", 64).upper()
    category = require_enum(data, "category", "Category", EQUIPMENT_CATEGORIES)
    condition = require_enum(data, "condition_status", "Condition status", CONDITION_STATUSES, "Operational")
    availability = require_enum(data, "availability_status", "Availability status", AVAILABILITY_STATUSES, "Available")
    notes = optional_str(data, "notes", 255)

    raw_agent = data.get("assigned_agent_id")
    assigned_agent_id = None
    assigned_date = None
    if raw_agent is not None and str(raw_agent).strip() != "":
        try:
            assigned_agent_id = int(raw_agent)
        except (TypeError, ValueError) as exc:
            raise AppValidationError("Invalid assigned agent ID.") from exc
        if not query_one("SELECT agent_id FROM agents WHERE agent_id = %s", (assigned_agent_id,)):
            raise NotFoundError("Assigned agent not found.")
        if condition in ("Damaged", "Decommissioned"):
            raise AppValidationError("Damaged or decommissioned equipment cannot be assigned to an agent.")
        availability = "Assigned"
        assigned_date = parse_date(data.get("assigned_date"), "Assigned date", required=False) or date.today().isoformat()
    else:
        if availability == "Assigned":
            availability = "Available"
        if condition in ("Needs Maintenance", "Damaged"):
            availability = "In Maintenance"
        elif condition == "Decommissioned":
            availability = "Retired"

    return {
        "equipment_name": name,
        "serial_number": serial,
        "category": category,
        "condition_status": condition,
        "availability_status": availability,
        "assigned_agent_id": assigned_agent_id,
        "assigned_date": assigned_date,
        "notes": notes,
    }


def create_equipment(data: dict):
    """Create a new gadget/equipment record."""
    payload = _validate_equipment_payload(data)
    try:
        res = execute_query(
            """
            INSERT INTO equipment
                (equipment_name, serial_number, category, condition_status, availability_status,
                 assigned_agent_id, assigned_date, notes)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                payload["equipment_name"],
                payload["serial_number"],
                payload["category"],
                payload["condition_status"],
                payload["availability_status"],
                payload["assigned_agent_id"],
                payload["assigned_date"],
                payload["notes"],
            ),
        )
    except pymysql.IntegrityError as exc:
        raise ConflictError("Equipment with this serial number already exists.") from exc
    return get_equipment(res["lastrowid"])


def update_equipment(equipment_id: int, data: dict):
    """Update an existing equipment record."""
    if not query_one("SELECT equipment_id FROM equipment WHERE equipment_id = %s", (equipment_id,)):
        raise NotFoundError("Equipment not found.")
    payload = _validate_equipment_payload(data)
    try:
        execute_query(
            """
            UPDATE equipment
            SET equipment_name = %s, serial_number = %s, category = %s,
                condition_status = %s, availability_status = %s,
                assigned_agent_id = %s, assigned_date = %s, notes = %s
            WHERE equipment_id = %s
            """,
            (
                payload["equipment_name"],
                payload["serial_number"],
                payload["category"],
                payload["condition_status"],
                payload["availability_status"],
                payload["assigned_agent_id"],
                payload["assigned_date"],
                payload["notes"],
                equipment_id,
            ),
        )
    except pymysql.IntegrityError as exc:
        raise ConflictError("Another item already uses this serial number.") from exc
    return get_equipment(equipment_id)


def assign_equipment(equipment_id: int, data: dict):
    """Assign or unassign equipment to an agent."""
    eq = query_one("SELECT * FROM equipment WHERE equipment_id = %s", (equipment_id,))
    if not eq:
        raise NotFoundError("Equipment not found.")

    raw_agent = data.get("agent_id")
    if raw_agent is None or str(raw_agent).strip() == "":
        new_avail = "In Maintenance" if eq["condition_status"] in ("Needs Maintenance", "Damaged") else (
            "Retired" if eq["condition_status"] == "Decommissioned" else "Available"
        )
        execute_query(
            "UPDATE equipment SET assigned_agent_id = NULL, assigned_date = NULL, availability_status = %s WHERE equipment_id = %s",
            (new_avail, equipment_id),
        )
        return get_equipment(equipment_id)

    try:
        agent_id = int(raw_agent)
    except (TypeError, ValueError) as exc:
        raise AppValidationError("Valid agent ID is required.") from exc
    if not query_one("SELECT agent_id FROM agents WHERE agent_id = %s", (agent_id,)):
        raise NotFoundError("Agent not found.")
    if eq["condition_status"] in ("Damaged", "Decommissioned"):
        raise AppValidationError("Cannot assign damaged or decommissioned equipment.")

    assigned_date = parse_date(data.get("assigned_date"), "Assigned date", required=False) or date.today().isoformat()
    execute_query(
        """
        UPDATE equipment
        SET assigned_agent_id = %s, assigned_date = %s, availability_status = 'Assigned'
        WHERE equipment_id = %s
        """,
        (agent_id, assigned_date, equipment_id),
    )
    return get_equipment(equipment_id)


def delete_equipment(equipment_id: int):
    """Delete an equipment record."""
    res = execute_query("DELETE FROM equipment WHERE equipment_id = %s", (equipment_id,))
    if res["rowcount"] == 0:
        raise NotFoundError("Equipment not found.")
    return True
