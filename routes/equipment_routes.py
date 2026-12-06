"""REST API routes for Gadgets & Tactical Equipment."""

from flask import Blueprint, jsonify, request
from models.equipment_model import (
    assign_equipment,
    create_equipment,
    delete_equipment,
    get_equipment,
    list_equipment,
    update_equipment,
)
from routes import api_login_required, get_json_body, handle_api_errors

equipment_bp = Blueprint("equipment_api", __name__)


@equipment_bp.route("/api/equipment", methods=["GET"])
@api_login_required
@handle_api_errors
def api_list_equipment():
    items = list_equipment(
        search=request.args.get("search", ""),
        category=request.args.get("category", ""),
        availability=request.args.get("availability", ""),
        condition=request.args.get("condition", ""),
    )
    return jsonify({"success": True, "data": items})


@equipment_bp.route("/api/equipment", methods=["POST"])
@api_login_required
@handle_api_errors
def api_create_equipment():
    created = create_equipment(get_json_body())
    return jsonify({"success": True, "message": "Equipment logged into armory.", "data": created}), 201


@equipment_bp.route("/api/equipment/<int:equipment_id>", methods=["GET"])
@api_login_required
@handle_api_errors
def api_get_equipment(equipment_id: int):
    return jsonify({"success": True, "data": get_equipment(equipment_id)})


@equipment_bp.route("/api/equipment/<int:equipment_id>", methods=["PUT"])
@api_login_required
@handle_api_errors
def api_update_equipment(equipment_id: int):
    updated = update_equipment(equipment_id, get_json_body())
    return jsonify({"success": True, "message": "Equipment record updated.", "data": updated})


@equipment_bp.route("/api/equipment/<int:equipment_id>/assign", methods=["PUT"])
@api_login_required
@handle_api_errors
def api_assign_equipment(equipment_id: int):
    updated = assign_equipment(equipment_id, get_json_body())
    return jsonify({"success": True, "message": "Equipment assignment updated.", "data": updated})


@equipment_bp.route("/api/equipment/<int:equipment_id>", methods=["DELETE"])
@api_login_required
@handle_api_errors
def api_delete_equipment(equipment_id: int):
    delete_equipment(equipment_id)
    return jsonify({"success": True, "message": "Equipment removed from armory."})
