"""Protected frontend page routes."""

from flask import Blueprint, redirect, render_template, session, url_for
from routes import login_required

pages_bp = Blueprint("pages", __name__)


@pages_bp.route("/")
def index():
    """Root entry point redirects based on session state."""
    if session.get("admin_user"):
        return redirect(url_for("pages.dashboard"))
    return redirect(url_for("auth.login"))


@pages_bp.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html", active_page="dashboard")


@pages_bp.route("/agents")
@login_required
def agents():
    return render_template("agents.html", active_page="agents")


@pages_bp.route("/missions")
@login_required
def missions():
    return render_template("missions.html", active_page="missions")


@pages_bp.route("/equipment")
@login_required
def equipment():
    return render_template("equipment.html", active_page="equipment")


@pages_bp.route("/teams")
@login_required
def teams():
    return render_template("teams.html", active_page="teams")


@pages_bp.route("/reports")
@login_required
def reports():
    return render_template("reports.html", active_page="reports")


@pages_bp.route("/history")
@login_required
def history():
    return render_template("history.html", active_page="history")
