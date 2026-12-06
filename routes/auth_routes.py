"""Authentication routes for control room login and logout."""

from urllib.parse import urlparse
from flask import Blueprint, jsonify, redirect, render_template, request, session, url_for
from database import DatabaseError
from models.admin_model import authenticate_admin
from routes import get_csrf_token, verify_csrf_token

auth_bp = Blueprint("auth", __name__)


def _safe_next_url(next_url: str) -> str:
    """Allow only relative internal redirect targets."""
    if not next_url:
        return url_for("pages.dashboard")
    parsed = urlparse(next_url)
    if parsed.scheme or parsed.netloc or not next_url.startswith("/"):
        return url_for("pages.dashboard")
    return next_url


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Render secure login screen and authenticate admin credentials."""
    if session.get("admin_user") and request.method == "GET":
        return redirect(url_for("pages.dashboard"))

    error = None
    username = ""
    if request.method == "POST":
        if not verify_csrf_token():
            error = "Security token expired. Please reload and try again."
            return render_template("login.html", error=error, username=username), 403

        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""

        if not username or not password:
            error = "Operative ID and authorization passcode are required."
        else:
            try:
                user = authenticate_admin(username, password)
                if user:
                    session.clear()
                    session.permanent = True
                    session["admin_user"] = user
                    get_csrf_token()
                    return redirect(_safe_next_url(request.args.get("next")))
                error = "Invalid operative credentials. Access denied."
            except DatabaseError as exc:
                error = f"Database link unavailable: {exc}"

    return render_template("login.html", error=error, username=username)


@auth_bp.route("/logout", methods=["GET", "POST"])
def logout():
    """Terminate admin session and redirect to login."""
    session.clear()
    return redirect(url_for("auth.login"))


@auth_bp.route("/api/auth/me", methods=["GET"])
def current_admin():
    """Return currently authenticated admin info."""
    user = session.get("admin_user")
    if not user:
        return jsonify({"success": False, "error": "Not authenticated."}), 401
    return jsonify({"success": True, "data": user})
