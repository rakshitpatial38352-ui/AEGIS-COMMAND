"""REST API routes for Intelligence Reports & Informants."""

from flask import Blueprint, jsonify, request
from models.report_model import (
    create_report,
    delete_report,
    get_report,
    list_reports,
    update_report,
)
from routes import api_login_required, get_json_body, handle_api_errors

report_bp = Blueprint("report_api", __name__)


@report_bp.route("/api/reports", methods=["GET"])
@api_login_required
@handle_api_errors
def api_list_reports():
    reports = list_reports(
        search=request.args.get("search", ""),
        confidentiality=request.args.get("confidentiality", ""),
        mission_id=request.args.get("mission_id", ""),
        reliability=request.args.get("reliability", ""),
    )
    return jsonify({"success": True, "data": reports})


@report_bp.route("/api/reports", methods=["POST"])
@api_login_required
@handle_api_errors
def api_create_report():
    created = create_report(get_json_body())
    return jsonify({"success": True, "message": "Intelligence report filed.", "data": created}), 201


@report_bp.route("/api/reports/<int:report_id>", methods=["GET"])
@api_login_required
@handle_api_errors
def api_get_report(report_id: int):
    return jsonify({"success": True, "data": get_report(report_id)})


@report_bp.route("/api/reports/<int:report_id>", methods=["PUT"])
@api_login_required
@handle_api_errors
def api_update_report(report_id: int):
    updated = update_report(report_id, get_json_body())
    return jsonify({"success": True, "message": "Intelligence report updated.", "data": updated})


@report_bp.route("/api/reports/<int:report_id>", methods=["DELETE"])
@api_login_required
@handle_api_errors
def api_delete_report(report_id: int):
    delete_report(report_id)
    return jsonify({"success": True, "message": "Intelligence report purged."})
