import os

from flask import Blueprint, jsonify, request
from flask_login import current_user, login_required, login_user, logout_user
from werkzeug.utils import secure_filename

from backend.config import UPLOAD_DIR
from backend.database.db import db
from backend.models import User
from backend.utils.uid_generator import generate_public_uid

auth_bp = Blueprint("auth", __name__)


def _unique_uid():
    for _ in range(20):
        u = generate_public_uid()
        if not User.query.filter_by(public_uid=u).first():
            return u
    return generate_public_uid() + generate_public_uid()


@auth_bp.route("/register", methods=["POST"])
def register():
    if request.content_type and "multipart/form-data" in request.content_type:
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip() or None
        password = request.form.get("password", "")
        preferred_role = request.form.get("preferred_role", "").strip() or None
        skill_level = request.form.get("skill_level", "").strip() or None
        experience = request.form.get("experience", "").strip() or None
        photo_path = None
        if "profile_photo" in request.files:
            f = request.files["profile_photo"]
            if f and f.filename:
                fn = secure_filename(f.filename)
                ext = os.path.splitext(fn)[1].lower()
                if ext not in (".png", ".jpg", ".jpeg", ".gif", ".webp"):
                    ext = ".jpg"
                sub = f"photos/{_unique_uid()}{ext}"
                full = os.path.join(UPLOAD_DIR, sub)
                os.makedirs(os.path.dirname(full), exist_ok=True)
                f.save(full)
                photo_path = "/uploads/" + sub.replace("\\", "/")
    else:
        data = request.get_json(silent=True) or {}
        name = (data.get("name") or "").strip()
        email = (data.get("email") or "").strip().lower()
        phone = (data.get("phone") or "").strip() or None
        password = data.get("password") or ""
        preferred_role = (data.get("preferred_role") or "").strip() or None
        skill_level = (data.get("skill_level") or "").strip() or None
        experience = (data.get("experience") or "").strip() or None
        photo_path = None

    if not name or not email or not password:
        return jsonify({"error": "Name, email, and password are required."}), 400
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "Email already registered."}), 400
    if phone and User.query.filter_by(phone=phone).first():
        return jsonify({"error": "Phone already registered."}), 400

    user = User(
        public_uid=_unique_uid(),
        name=name,
        email=email,
        phone=phone,
        profile_photo=photo_path,
        preferred_role=preferred_role,
        skill_level=skill_level,
        experience=experience,
        is_admin=False,
        is_approved=False,
        points=0,
    )
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return (
        jsonify(
            {
                "message": "Your request is pending admin approval.",
                "pending": True,
                "user": user.to_public_dict(),
            }
        ),
        201,
    )


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return jsonify({"error": "Invalid email or password."}), 401
    if not user.is_approved and not user.is_admin:
        return (
            jsonify(
                {
                    "error": "Your request is pending admin approval.",
                    "pending": True,
                }
            ),
            403,
        )
    login_user(user, remember=True)
    return jsonify({"user": user.to_public_dict()})


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    return jsonify({"ok": True})


@auth_bp.route("/me", methods=["GET"])
def me():
    if not current_user.is_authenticated:
        return jsonify({"user": None}), 200
    return jsonify({"user": current_user.to_public_dict()})
