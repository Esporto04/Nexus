from backend.routes.admin_routes import admin_bp
from backend.routes.auth_routes import auth_bp
from backend.routes.hackathon_routes import hackathon_bp
from backend.routes.project_routes import project_bp
from backend.routes.user_routes import user_bp


def register_blueprints(app):
    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(user_bp, url_prefix="/api/users")
    app.register_blueprint(project_bp, url_prefix="/api/projects")
    app.register_blueprint(admin_bp, url_prefix="/api/admin")
    app.register_blueprint(hackathon_bp, url_prefix="/api")
