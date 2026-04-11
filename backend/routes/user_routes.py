from flask import Blueprint, jsonify, request
from flask_login import current_user, login_required

from backend.models import Project, ProjectMember, User

user_bp = Blueprint("users", __name__)


def _require_member():
    if not current_user.is_authenticated:
        return jsonify({"error": "Authentication required."}), 401
    if not current_user.is_approved and not current_user.is_admin:
        return jsonify({"error": "Your account is pending admin approval."}), 403
    return None


@user_bp.route("", methods=["GET"])
@login_required
def list_users():
    err = _require_member()
    if err:
        return err
    q = (request.args.get("q") or "").strip().lower()
    query = User.query.filter(User.is_approved.is_(True))
    if q:
        query = query.filter(
            (User.name.ilike(f"%{q}%")) | (User.email.ilike(f"%{q}%"))
        )
    users = query.order_by(User.points.desc()).all()
    return jsonify(
        {
            "users": [
                {
                    **u.to_public_dict(),
                    "profile_photo": u.profile_photo,
                }
                for u in users
            ]
        }
    )


@user_bp.route("/leaderboard", methods=["GET"])
def leaderboard():
    if not current_user.is_authenticated:
        return jsonify({"error": "Authentication required."}), 401
    err = _require_member()
    if err:
        return err
    top = (
        User.query.filter(User.is_approved.is_(True))
        .order_by(User.points.desc())
        .limit(50)
        .all()
    )
    return jsonify({"users": [u.to_public_dict() for u in top]})


@user_bp.route("/<public_uid>", methods=["GET"])
@login_required
def get_profile(public_uid):
    err = _require_member()
    if err:
        return err
    user = User.query.filter_by(public_uid=public_uid).first()
    if not user or not user.is_approved:
        return jsonify({"error": "User not found."}), 404
    projects = (
        Project.query.filter(Project.creator_id == user.id)
        .order_by(Project.id.desc())
        .limit(50)
        .all()
    )
    member_projects = []
    for pm in ProjectMember.query.filter_by(user_id=user.id).all():
        p = Project.query.get(pm.project_id)
        if p:
            member_projects.append(p)
    seen = {p.id for p in projects}
    for p in member_projects:
        if p.id not in seen:
            projects.append(p)
            seen.add(p.id)
    return jsonify(
        {
            "user": user.to_public_dict(),
            "projects": [p.to_dict() for p in projects[:30]],
        }
    )
