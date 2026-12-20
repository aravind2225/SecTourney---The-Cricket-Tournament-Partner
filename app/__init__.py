
import os
from datetime import datetime

from flask import Flask

from config import Config


def create_app():
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static"
    )

    # --------------------------------------------------
    # 1. APPLICATION CONFIGURATION
    # --------------------------------------------------
    app.config.from_object(Config)

    # Ensure upload directory exists
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # Session and cookie security
    app.config.update(
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=app.config.get(
            "SESSION_COOKIE_SECURE", False
        ),
        PERMANENT_SESSION_LIFETIME=app.config.get(
            "PERMANENT_SESSION_LIFETIME", 604800
        )
    )

    # --------------------------------------------------
    # 2. REGISTER BLUEPRINTS
    # --------------------------------------------------
    from app.routes.auth_routes import auth_bp
    from app.routes.tournament_routes import tournament_bp
    from app.routes.match_routes import match_bp
    from app.routes.squad_routes import squad_bp
    from app.routes.stats_routes import stats_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(tournament_bp)
    app.register_blueprint(match_bp)
    app.register_blueprint(squad_bp)
    app.register_blueprint(stats_bp)

    # --------------------------------------------------
    # 3. GLOBAL TEMPLATE CONTEXT
    # --------------------------------------------------
    @app.context_processor
    def inject_global_template_data():
        from app.services.auth_service import get_current_user

        return {
            "current_user": get_current_user(),
            "current_year": datetime.now().year
        }

    # --------------------------------------------------
    # 4. GLOBAL CSRF PROTECTION
    # --------------------------------------------------
    # Protect every POST request across all blueprints.
    # Login and registration routes are also protected.
    from app.routes.auth_routes import validate_csrf

    @app.before_request
    def protect_post_requests():
        from flask import request, abort

        if request.method == "POST":
            if not validate_csrf():
                abort(400, description="Invalid or missing CSRF token.")

    return app
