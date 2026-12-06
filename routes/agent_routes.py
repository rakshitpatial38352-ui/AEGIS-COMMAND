"""REST API routes for Secret Agents & Skills."""

from flask import Blueprint, jsonify, request
from models.agent_model import (
    assign_skill_to_agent,
    create_agent,
    create_skill,
    delete_agent,
    get_agent_profile,
    list_agents,
    list_skills,
    remove_skill_from_agent,
    update_agent,
)
from routes import api_login_required, get_json_body, handle_api_errors

agent_bp = Blueprint("agent_api", __name__)


@agent_bp.route("/api/agents", methods=["GET"])
@api_login_required
@handle_api_errors
def api_list_agents():
    agents = list_agents(
        search=request.args.get("search", ""),
        status=request.args.get("status", ""),
        clearance=request.args.get("clearance", ""),
    )
    return jsonify({"success": True, "data": agents})


@agent_bp.route("/api/agents", methods=["POST"])
@api_login_required
@handle_api_errors
def api_create_agent():
    created = create_agent(get_json_body())
    return jsonify({"success": True, "message": "Agent profile created.", "data": created}), 201


@agent_bp.route("/api/agents/<int:agent_id>", methods=["GET"])
@api_login_required
@handle_api_errors
def api_get_agent(agent_id: int):
    profile = get_agent_profile(agent_id)
    return jsonify({"success": True, "data": profile})


@agent_bp.route("/api/agents/<int:agent_id>", methods=["PUT"])
@api_login_required
@handle_api_errors
def api_update_agent(agent_id: int):
    updated = update_agent(agent_id, get_json_body())
    return jsonify({"success": True, "message": "Agent profile updated.", "data": updated})


@agent_bp.route("/api/agents/<int:agent_id>", methods=["DELETE"])
@api_login_required
@handle_api_errors
def api_delete_agent(agent_id: int):
    delete_agent(agent_id)
    return jsonify({"success": True, "message": "Agent deleted permanently."})


@agent_bp.route("/api/skills", methods=["GET"])
@api_login_required
@handle_api_errors
def api_list_skills():
    return jsonify({"success": True, "data": list_skills()})


@agent_bp.route("/api/skills", methods=["POST"])
@api_login_required
@handle_api_errors
def api_create_skill():
    skill = create_skill(get_json_body())
    return jsonify({"success": True, "message": "New skill added to registry.", "data": skill}), 201


@agent_bp.route("/api/agents/<int:agent_id>/skills", methods=["POST"])
@api_login_required
@handle_api_errors
def api_assign_agent_skill(agent_id: int):
    profile = assign_skill_to_agent(agent_id, get_json_body())
    return jsonify({"success": True, "message": "Agent skill specialization saved.", "data": profile})


@agent_bp.route("/api/agents/<int:agent_id>/skills/<int:skill_id>", methods=["DELETE"])
@api_login_required
@handle_api_errors
def api_remove_agent_skill(agent_id: int, skill_id: int):
    profile = remove_skill_from_agent(agent_id, skill_id)
    return jsonify({"success": True, "message": "Skill removed from agent.", "data": profile})
