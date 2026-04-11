import os
import sys

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from flask import Flask, redirect, send_from_directory, url_for
from flask_cors import CORS
from flask_login import LoginManager, current_user

from backend.config import (
    ADMIN_EMAIL,
    ADMIN_PASSWORD,
    ASSETS_DIR,
    FRONTEND_DIR,
    MAX_CONTENT_LENGTH,
    SECRET_KEY,
    SQLALCHEMY_DATABASE_URI,
    UPLOAD_DIR,
)
from backend.database.db import db, init_db
from backend.models import User
from backend.routes import register_blueprints
from backend.utils.uid_generator import generate_public_uid


def create_app():
    app = Flask(__name__, static_folder=None)
    app.config["SECRET_KEY"] = SECRET_KEY
    app.config["SQLALCHEMY_DATABASE_URI"] = SQLALCHEMY_DATABASE_URI
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH

    CORS(
        app,
        resources={r"/api/*": {"origins": "*"}},
        supports_credentials=True,
    )

    init_db(app)
    login_manager = LoginManager(app)
    login_manager.login_view = "index_page"

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    register_blueprints(app)

    def _page(name: str):
        return send_from_directory(FRONTEND_DIR, name)

    @app.route("/")
    def index_page():
        return _page("index.html")

    @app.route("/dashboard")
    def dashboard_page():
        if not current_user.is_authenticated:
            return redirect(url_for("index_page"))
        return _page("dashboard.html")

    @app.route("/community")
    def community_page():
        if not current_user.is_authenticated:
            return redirect(url_for("index_page"))
        return _page("community.html")

    @app.route("/roles")
    def roles_page():
        if not current_user.is_authenticated:
            return redirect(url_for("index_page"))
        return _page("roles.html")

    @app.route("/hackathons")
    def hackathons_page():
        if not current_user.is_authenticated:
            return redirect(url_for("index_page"))
        return _page("hackathons.html")

    @app.route("/projects")
    def projects_page():
        if not current_user.is_authenticated:
            return redirect(url_for("index_page"))
        return _page("projects.html")

    @app.route("/profile")
    def profile_page():
        if not current_user.is_authenticated:
            return redirect(url_for("index_page"))
        return _page("profile.html")

    @app.route("/admin")
    def admin_page():
        if not current_user.is_authenticated or not current_user.is_admin:
            return redirect(url_for("dashboard_page"))
        return _page("admin.html")

    @app.route("/assets/<path:subpath>")
    def assets(subpath):
        return send_from_directory(ASSETS_DIR, subpath)

    @app.route("/uploads/<path:subpath>")
    def uploads(subpath):
        return send_from_directory(UPLOAD_DIR, subpath)

    def seed_admin():
        with app.app_context():
            if User.query.filter_by(email=ADMIN_EMAIL.lower()).first():
                return
            u = User(
                public_uid=generate_public_uid(),
                name="NEXUS Admin",
                email=ADMIN_EMAIL.lower(),
                phone=None,
                profile_photo=None,
                preferred_role="Planning Lead",
                skill_level="Expert",
                experience="Platform administrator",
                is_admin=True,
                is_approved=True,
                points=0,
            )
            u.set_password(ADMIN_PASSWORD)
            db.session.add(u)
            db.session.commit()

    seed_admin()
    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
