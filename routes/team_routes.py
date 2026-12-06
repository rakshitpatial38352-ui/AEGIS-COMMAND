"""REST API routes for Teams and Team Members."""

from flask import Blueprint, jsonify, request
from models.team_model import (
    add_team_members,
    create_team,
    delete_team,
    get_team_detail,
    list_teams,
    remove_team_member,
    update_team,
)
from routes import api_login_required, get_json_body, handle_api_errors

team_bp = Blueprint("team_api", __name__)


@team_bp.route("/api/teams", methods=["GET"])
@api_login_required
@handle_api_errors
def api_list_teams():
    teams = list_teams(
        search=request.args.get("search", ""),
        status=request.args.get("status", ""),
    )
    return jsonify({"success": True, "data": teams})


@team_bp.route("/api/teams", methods=["POST"])
@api_login_required
@handle_api_errors
def api_create_team():
    created = create_team(get_json_body())
    return jsonify({"success": True, "message": "Strike team established.", "data": created}), 201


@team_bp.route("/api/teams/<int:team_id>", methods=["GET"])
@api_login_required
@handle_api_errors
def api_get_team(team_id: int):
    return jsonify({"success": True, "data": get_team_detail(team_id)})


@team_bp.route("/api/teams/<int:team_id>", methods=["PUT"])
@api_login_required
@handle_api_errors
def api_update_team(team_id: int):
    updated = update_team(team_id, get_json_body())
    return jsonify({"success": True, "message": "Team details updated.", "data": updated})


@team_bp.route("/api/teams/<int:team_id>", methods=["DELETE"])
@api_login_required
@handle_api_errors
def api_delete_team(team_id: int):
    delete_team(team_id)
    return jsonify({"success": True, "message": "Team disbanded and deleted."})


@team_bp.route("/api/teams/<int:team_id>/members", methods=["POST"])
@api_login_required
@handle_api_errors
def api_add_team_members(team_id: int):
    body = get_json_body()
    updated = add_team_members(team_id, body.get("members"))
    return jsonify({"success": True, "message": "Team roster updated.", "data": updated})


@team_bp.route("/api/teams/<int:team_id>/members/<int:agent_id>", methods=["DELETE"])
@api_login_required
@handle_api_errors
def api_remove_team_member(team_id: int, agent_id: int):
    updated = remove_team_member(team_id, agent_id)
    return jsonify({"success": True, "message": "Operative removed from team.", "data": updated})
