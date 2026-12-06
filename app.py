"""Main Flask application entry point for AEGIS Secret Agent & Spy Mission Management System."""
from dotenv import load_dotenv
load_dotenv()
from flask import Flask, jsonify, render_template, request, session
from config import Config
from routes import get_csrf_token
from routes.auth_routes import auth_bp
from routes.page_routes import pages_bp
from routes.dashboard_routes import dashboard_bp
from routes.agent_routes import agent_bp
from routes.mission_routes import mission_bp
from routes.equipment_routes import equipment_bp
from routes.team_routes import team_bp
from routes.report_routes import report_bp


def create_app() -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config.from_object(Config)

    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(pages_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(agent_bp)
    app.register_blueprint(mission_bp)
    app.register_blueprint(equipment_bp)
    app.register_blueprint(team_bp)
    app.register_blueprint(report_bp)

    @app.context_processor
    def inject_globals():
        return {
            "csrf_token": get_csrf_token(),
            "current_user": session.get("admin_user"),
        }

    @app.after_request
    def apply_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "SAMEORIGIN"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        if session.get("admin_user"):
            response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        return response

    @app.errorhandler(404)
    def handle_404(err):
        if request.path.startswith("/api/"):
            return jsonify({"success": False, "error": "API endpoint not found."}), 404
        if session.get("admin_user"):
            return render_template("dashboard.html", active_page="dashboard"), 404
        return render_template("login.html", error="Requested page not found.", username=""), 404

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
