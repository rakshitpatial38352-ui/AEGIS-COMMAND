"""Intelligence Reports & Informant records model."""

from database import query_all, query_one, execute_query
from models import (
    AppValidationError,
    NotFoundError,
    parse_date,
    require_enum,
    require_str,
    serialize_row,
    serialize_rows,
)

CONFIDENTIALITY_LEVELS = ("Confidential", "Secret", "Top Secret", "Eyes Only")
RELIABILITY_LEVELS = ("Unverified", "Low", "Moderate", "High", "Confirmed")


def list_reports(search: str = "", confidentiality: str = "", mission_id: str = "", reliability: str = ""):
    """List intelligence reports with linked mission metadata."""
    conditions = []
    params = []

    if search:
        like = f"%{search.strip()}%"
        conditions.append(
            "(ir.report_title LIKE %s OR ir.informant_name LIKE %s OR ir.report_description LIKE %s OR m.mission_name LIKE %s OR m.mission_code LIKE %s)"
        )
        params.extend([like, like, like, like, like])
    if confidentiality:
        conditions.append("ir.confidentiality_level = %s")
        params.append(confidentiality.strip())
    if reliability:
        conditions.append("ir.informant_reliability = %s")
        params.append(reliability.strip())
    if mission_id:
        try:
            conditions.append("ir.mission_id = %s")
            params.append(int(mission_id))
        except ValueError:
            pass

    where_sql = ("WHERE " + " AND ".join(conditions)) if conditions else ""
    sql = f"""
        SELECT
            ir.report_id, ir.mission_id, ir.informant_name, ir.informant_contact,
            ir.informant_reliability, ir.report_title, ir.report_description,
            ir.report_date, ir.confidentiality_level, ir.created_at,
            m.mission_code, m.mission_name, m.location AS mission_location, m.status AS mission_status
        FROM intelligence_reports ir
        JOIN missions m ON ir.mission_id = m.mission_id
        {where_sql}
        ORDER BY ir.report_date DESC, ir.report_id DESC
    """
    return serialize_rows(query_all(sql, tuple(params)))


def get_report(report_id: int):
    """Fetch a single intelligence report."""
    row = query_one(
        """
        SELECT ir.*, m.mission_code, m.mission_name, m.location AS mission_location
        FROM intelligence_reports ir
        JOIN missions m ON ir.mission_id = m.mission_id
        WHERE ir.report_id = %s
        """,
        (report_id,),
    )
    if not row:
        raise NotFoundError("Intelligence report not found.")
    return serialize_row(row)


def _validate_report_payload(data: dict):
    try:
        mission_id = int(data.get("mission_id"))
    except (TypeError, ValueError) as exc:
        raise AppValidationError("Linked mission is required.") from exc
    if not query_one("SELECT mission_id FROM missions WHERE mission_id = %s", (mission_id,)):
        raise NotFoundError("Linked mission not found.")

    informant_name = require_str(data, "informant_name", "Informant name", 120)
    informant_contact = require_str(data, "informant_contact", "Informant contact", 120)
    reliability = require_enum(data, "informant_reliability", "Informant reliability", RELIABILITY_LEVELS, "Moderate")
    report_title = require_str(data, "report_title", "Report title", 160)
    report_description = require_str(data, "report_description", "Report description", 5000)
    report_date = parse_date(data.get("report_date"), "Report date", required=True)
    confidentiality = require_enum(data, "confidentiality_level", "Confidentiality level", CONFIDENTIALITY_LEVELS, "Secret")

    return {
        "mission_id": mission_id,
        "informant_name": informant_name,
        "informant_contact": informant_contact,
        "informant_reliability": reliability,
        "report_title": report_title,
        "report_description": report_description,
        "report_date": report_date,
        "confidentiality_level": confidentiality,
    }


def create_report(data: dict):
    """Create a new intelligence report."""
    payload = _validate_report_payload(data)
    res = execute_query(
        """
        INSERT INTO intelligence_reports
            (mission_id, informant_name, informant_contact, informant_reliability,
             report_title, report_description, report_date, confidentiality_level)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (
            payload["mission_id"],
            payload["informant_name"],
            payload["informant_contact"],
            payload["informant_reliability"],
            payload["report_title"],
            payload["report_description"],
            payload["report_date"],
            payload["confidentiality"],
        ),
    )
    return get_report(res["lastrowid"])


def update_report(report_id: int, data: dict):
    """Update an existing intelligence report."""
    if not query_one("SELECT report_id FROM intelligence_reports WHERE report_id = %s", (report_id,)):
        raise NotFoundError("Intelligence report not found.")
    payload = _validate_report_payload(data)
    execute_query(
        """
        UPDATE intelligence_reports
        SET mission_id = %s, informant_name = %s, informant_contact = %s,
            informant_reliability = %s, report_title = %s, report_description = %s,
            report_date = %s, confidentiality_level = %s
        WHERE report_id = %s
        """,
        (
            payload["mission_id"],
            payload["informant_name"],
            payload["informant_contact"],
            payload["informant_reliability"],
            payload["report_title"],
            payload["report_description"],
            payload["report_date"],
            payload["confidentiality"],
            report_id,
        ),
    )
    return get_report(report_id)


def delete_report(report_id: int):
    """Delete an intelligence report."""
    res = execute_query("DELETE FROM intelligence_reports WHERE report_id = %s", (report_id,))
    if res["rowcount"] == 0:
        raise NotFoundError("Intelligence report not found.")
    return True
