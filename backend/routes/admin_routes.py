from flask import Blueprint, jsonify, request
from flask_login import current_user, login_required

from backend.database.db import db
from backend.models import Project, User

admin_bp = Blueprint("admin", __name__)


def _admin():
    if not current_user.is_authenticated or not current_user.is_admin:
        return jsonify({"error": "Admin only."}), 403
    return None


@admin_bp.route("/pending-users", methods=["GET"])
@login_required
def pending_users():
    err = _admin()
    if err:
        return err
    users = User.query.filter(
        User.is_approved.is_(False), User.is_admin.is_(False)
    ).all()
    return jsonify({"users": [u.to_public_dict() for u in users]})


@admin_bp.route("/approve/<int:user_id>", methods=["POST"])
@login_required
def approve_user(user_id):
    err = _admin()
    if err:
        return err
    u = User.query.get(user_id)
    if not u or u.is_admin:
        return jsonify({"error": "Not found."}), 404
    u.is_approved = True
    db.session.commit()
    return jsonify({"user": u.to_public_dict()})


@admin_bp.route("/users/<int:user_id>", methods=["DELETE"])
@login_required
def delete_user(user_id):
    err = _admin()
    if err:
        return err
    u = User.query.get(user_id)
    if not u:
        return jsonify({"error": "Not found."}), 404
    if u.is_admin:
        return jsonify({"error": "Cannot delete admin."}), 400
    db.session.delete(u)
    db.session.commit()
    return jsonify({"ok": True})


@admin_bp.route("/projects", methods=["GET"])
@login_required
def admin_projects():
    err = _admin()
    if err:
        return err
    items = Project.query.order_by(Project.id.desc()).limit(200).all()
    return jsonify({"projects": [p.to_dict() for p in items]})


@admin_bp.route("/points", methods=["POST"])
@login_required
def assign_points():
    err = _admin()
    if err:
        return err
    data = request.get_json(silent=True) or {}
    uid = data.get("public_uid") or data.get("user_uid")
    delta = int(data.get("points") or data.get("delta") or 0)
    u = User.query.filter_by(public_uid=uid).first() if uid else None
    if not u:
        return jsonify({"error": "User not found."}), 404
    u.points = max(0, (u.points or 0) + delta)
    db.session.commit()
    return jsonify({"user": u.to_public_dict()})


@admin_bp.route("/projects/<int:pid>/correction", methods=["POST"])
@login_required
def admin_project_correction(pid):
    err = _admin()
    if err:
        return err
    p = Project.query.get(pid)
    if not p:
        return jsonify({"error": "Not found."}), 404
    p.status = "correction_requested"
    db.session.commit()
    return jsonify({"project": p.to_dict()})
