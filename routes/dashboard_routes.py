"""Dashboard analytics and health-check API routes."""

from flask import Blueprint, jsonify
from database import check_db_health
from models.mission_model import get_dashboard_overview
from routes import api_login_required, handle_api_errors

dashboard_bp = Blueprint("dashboard_api", __name__)


@dashboard_bp.route("/api/health", methods=["GET"])
def health():
    """Check application and MySQL database connectivity."""
    ok, info = check_db_health()
    status_code = 200 if ok else 503
    return jsonify({"ok": ok, "database": info}), status_code


@dashboard_bp.route("/api/dashboard", methods=["GET"])
@api_login_required
@handle_api_errors
def dashboard_data():
    """Return live KPIs, chart datasets, recent missions, and intelligence reports."""
    data = get_dashboard_overview()
    return jsonify({"success": True, "data": data})
