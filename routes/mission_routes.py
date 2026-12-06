"""REST API routes for Missions, Assignments, and Mission History."""

from flask import Blueprint, jsonify, request
from models.mission_model import (
    assign_agents_to_mission,
    create_mission,
    delete_mission,
    get_mission_detail,
    list_mission_history,
    list_missions,
    record_mission_outcome,
    remove_agent_from_mission,
    update_mission,
)
from routes import api_login_required, get_json_body, handle_api_errors

mission_bp = Blueprint("mission_api", __name__)


@mission_bp.route("/api/missions", methods=["GET"])
@api_login_required
@handle_api_errors
def api_list_missions():
    missions = list_missions(
        search=request.args.get("search", ""),
        status=request.args.get("status", ""),
        priority=request.args.get("priority", ""),
    )
    return jsonify({"success": True, "data": missions})


@mission_bp.route("/api/missions", methods=["POST"])
@api_login_required
@handle_api_errors
def api_create_mission():
    created = create_mission(get_json_body())
    return jsonify({"success": True, "message": "Mission dossier created.", "data": created}), 201


@mission_bp.route("/api/missions/<int:mission_id>", methods=["GET"])
@api_login_required
@handle_api_errors
def api_get_mission(mission_id: int):
    return jsonify({"success": True, "data": get_mission_detail(mission_id)})


@mission_bp.route("/api/missions/<int:mission_id>", methods=["PUT"])
@api_login_required
@handle_api_errors
def api_update_mission(mission_id: int):
    updated = update_mission(mission_id, get_json_body())
    return jsonify({"success": True, "message": "Mission dossier updated.", "data": updated})


@mission_bp.route("/api/missions/<int:mission_id>", methods=["DELETE"])
@api_login_required
@handle_api_errors
def api_delete_mission(mission_id: int):
    delete_mission(mission_id)
    return jsonify({"success": True, "message": "Mission deleted."})


@mission_bp.route("/api/missions/<int:mission_id>/assignments", methods=["POST"])
@api_login_required
@handle_api_errors
def api_assign_agents(mission_id: int):
    body = get_json_body()
    assignments = body.get("assignments")
    updated = assign_agents_to_mission(mission_id, assignments)
    return jsonify({"success": True, "message": "Operatives assigned to mission.", "data": updated})


@mission_bp.route("/api/missions/<int:mission_id>/assignments/<int:agent_id>", methods=["DELETE"])
@api_login_required
@handle_api_errors
def api_unassign_agent(mission_id: int, agent_id: int):
    updated = remove_agent_from_mission(mission_id, agent_id)
    return jsonify({"success": True, "message": "Operative removed from mission.", "data": updated})


@mission_bp.route("/api/missions/<int:mission_id>/outcomes", methods=["PUT"])
@api_login_required
@handle_api_errors
def api_record_outcome(mission_id: int):
    updated = record_mission_outcome(mission_id, get_json_body())
    return jsonify({"success": True, "message": "Mission status & outcomes recorded.", "data": updated})


@mission_bp.route("/api/history", methods=["GET"])
@api_login_required
@handle_api_errors
def api_mission_history():
    history = list_mission_history(
        search=request.args.get("search", ""),
        outcome=request.args.get("outcome", ""),
        agent_id=request.args.get("agent_id", ""),
    )
    return jsonify({"success": True, "data": history})
