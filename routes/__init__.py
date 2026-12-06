"""Shared route decorators, CSRF protection, and API error handling."""

import secrets
from functools import wraps
from flask import jsonify, redirect, request, session, url_for
from database import DatabaseError
from models import AppValidationError, ConflictError, NotFoundError


def get_csrf_token() -> str:
    """Retrieve or generate a per-session CSRF token."""
    token = session.get("csrf_token")
    if not token:
        token = secrets.token_hex(32)
        session["csrf_token"] = token
    return token


def verify_csrf_token() -> bool:
    """Validate CSRF token on state-changing requests."""
    session_token = session.get("csrf_token")
    if not session_token:
        return False
    req_token = request.headers.get("X-CSRFToken") or request.form.get("csrf_token")
    if not req_token:
        return False
    return secrets.compare_digest(session_token, req_token)


def login_required(fn):
    """Protect HTML page routes; redirect unauthenticated users to login."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("admin_user"):
            return redirect(url_for("auth.login", next=request.path))
        return fn(*args, **kwargs)

    return wrapper


def api_login_required(fn):
    """Protect JSON API routes and enforce CSRF validation on mutating verbs."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("admin_user"):
            return jsonify({"success": False, "error": "Authentication required."}), 401
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            if not verify_csrf_token():
                return jsonify({"success": False, "error": "Invalid or missing security token. Please refresh."}), 403
        return fn(*args, **kwargs)

    return wrapper


def handle_api_errors(fn):
    """Convert domain and database exceptions into clean JSON API responses."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except AppValidationError as exc:
            return jsonify({"success": False, "error": str(exc)}), 400
        except NotFoundError as exc:
            return jsonify({"success": False, "error": str(exc)}), 404
        except ConflictError as exc:
            return jsonify({"success": False, "error": str(exc)}), 409
        except DatabaseError as exc:
            return jsonify({"success": False, "error": str(exc)}), 503
        except Exception:
            return jsonify({"success": False, "error": "An unexpected internal error occurred."}), 500

    return wrapper


def get_json_body() -> dict:
    """Safely parse JSON request payload."""
    data = request.get_json(silent=True)
    if data is None or not isinstance(data, dict):
        raise AppValidationError("Invalid JSON request body.")
    return data
