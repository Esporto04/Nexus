import os

from flask import Blueprint, jsonify, request
from flask_login import current_user, login_required
from werkzeug.utils import secure_filename

from backend.config import SUBMISSION_TYPES, UPLOAD_DIR
from backend.database.db import db
from backend.models import Project, ProjectMember, ProjectSubmission, User

project_bp = Blueprint("projects", __name__)


def _require_approved():
    if not current_user.is_authenticated:
        return jsonify({"error": "Authentication required."}), 401
    if not current_user.is_approved and not current_user.is_admin:
        return jsonify({"error": "Pending approval."}), 403
    return None


def _project_access(project: Project):
    if current_user.is_admin:
        return True
    if project.creator_id == current_user.id:
        return True
    return ProjectMember.query.filter_by(
        project_id=project.id, user_id=current_user.id
    ).first() is not None


def _all_members_submitted(project_id: int) -> bool:
    members = ProjectMember.query.filter_by(project_id=project_id).all()
    if not members:
        creator = Project.query.get(project_id)
        if not creator:
            return False
        members = [type("M", (), {"user_id": creator.creator_id})()]
    for m in members:
        n = ProjectSubmission.query.filter_by(
            project_id=project_id, user_id=m.user_id
        ).count()
        if n < 1:
            return False
    return True


@project_bp.route("", methods=["GET"])
@login_required
def list_projects():
    err = _require_approved()
    if err:
        return err
    q = (request.args.get("q") or "").strip().lower()
    mine = Project.query.filter(
        (Project.creator_id == current_user.id)
        | (
            Project.id.in_(
                db.session.query(ProjectMember.project_id).filter(
                    ProjectMember.user_id == current_user.id
                )
            )
        )
    )
    if q:
        mine = mine.filter(
            (Project.title.ilike(f"%{q}%"))
            | (Project.description.ilike(f"%{q}%"))
        )
    items = mine.order_by(Project.id.desc()).all()
    return jsonify({"projects": [p.to_dict() for p in items]})


@project_bp.route("", methods=["POST"])
@login_required
def create_project():
    err = _require_approved()
    if err:
        return err
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    if not title:
        return jsonify({"error": "Project title required."}), 400
    hid = data.get("hackathon_id")
    if hid is not None and (not isinstance(hid, int) or hid <= 0):
        try:
            hid = int(hid)
        except (TypeError, ValueError):
            hid = None
        if hid is not None and hid <= 0:
            hid = None
    tid = data.get("team_id")
    if tid is not None:
        try:
            tid = int(tid)
        except (TypeError, ValueError):
            tid = None
        if tid is not None and tid <= 0:
            tid = None
    p = Project(
        title=title,
        description=(data.get("description") or "").strip(),
        hackathon_id=hid,
        team_id=tid,
        deadline=(data.get("deadline") or "").strip(),
        status="active",
        creator_id=current_user.id,
    )
    db.session.add(p)
    db.session.flush()
    db.session.add(
        ProjectMember(project_id=p.id, user_id=current_user.id, role=None)
    )
    member_uids = data.get("team_members") or data.get("member_uids") or []
    if isinstance(member_uids, str):
        member_uids = [s.strip() for s in member_uids.split(",") if s.strip()]
    for uid in member_uids:
        u = User.query.filter_by(public_uid=uid.strip()).first()
        if not u:
            u = User.query.filter_by(email=uid.strip().lower()).first()
        if u and u.is_approved and u.id != current_user.id:
            if not ProjectMember.query.filter_by(
                project_id=p.id, user_id=u.id
            ).first():
                db.session.add(ProjectMember(project_id=p.id, user_id=u.id))
    db.session.commit()
    return jsonify({"project": p.to_dict()}), 201


@project_bp.route("/<int:pid>", methods=["GET"])
@login_required
def get_project(pid):
    err = _require_approved()
    if err:
        return err
    p = Project.query.get(pid)
    if not p or not _project_access(p):
        return jsonify({"error": "Not found."}), 404
    subs = ProjectSubmission.query.filter_by(project_id=pid).order_by(
        ProjectSubmission.id.desc()
    ).all()
    members = ProjectMember.query.filter_by(project_id=pid).all()
    if not members:
        members_list = [{"user_id": p.creator_id, "role": None}]
    else:
        members_list = [{"user_id": m.user_id, "role": m.role} for m in members]
    users_map = {}
    for m in members_list:
        u = User.query.get(m["user_id"])
        if u:
            users_map[m["user_id"]] = u.to_public_dict()
    return jsonify(
        {
            "project": p.to_dict(),
            "submissions": [s.to_dict() for s in subs],
            "members": members_list,
            "member_users": users_map,
            "all_submitted": _all_members_submitted(pid),
            "can_finish": _all_members_submitted(pid) and p.status not in (
                "completed",
            ),
        }
    )


@project_bp.route("/<int:pid>/submissions", methods=["POST"])
@login_required
def add_submission(pid):
    err = _require_approved()
    if err:
        return err
    p = Project.query.get(pid)
    if not p or not _project_access(p):
        return jsonify({"error": "Not found."}), 404
    stype = None
    link_url = None
    note = None
    file_path = None
    if request.content_type and "multipart/form-data" in request.content_type:
        stype = (request.form.get("submission_type") or "").strip().lower()
        link_url = (request.form.get("link_url") or "").strip() or None
        note = (request.form.get("note") or "").strip() or None
        if "file" in request.files:
            f = request.files["file"]
            if f and f.filename:
                fn = secure_filename(f.filename)
                sub = f"projects/{pid}_{current_user.id}_{fn}"
                full = os.path.join(UPLOAD_DIR, sub)
                os.makedirs(os.path.dirname(full), exist_ok=True)
                f.save(full)
                file_path = "/uploads/" + sub.replace("\\", "/")
    else:
        data = request.get_json(silent=True) or {}
        stype = (data.get("submission_type") or "").strip().lower()
        link_url = (data.get("link_url") or "").strip() or None
        note = (data.get("note") or "").strip() or None
    if stype not in SUBMISSION_TYPES:
        return jsonify({"error": "Invalid submission_type."}), 400
    if not link_url and not file_path:
        return jsonify({"error": "Provide link_url or file."}), 400
    prev = (
        ProjectSubmission.query.filter_by(
            project_id=pid,
            user_id=current_user.id,
            submission_type=stype,
        )
        .order_by(ProjectSubmission.id.desc())
        .first()
    )
    if prev:
        db.session.delete(prev)
    sub = ProjectSubmission(
        project_id=pid,
        user_id=current_user.id,
        submission_type=stype,
        link_url=link_url,
        file_path=file_path,
        note=note,
    )
    db.session.add(sub)
    db.session.commit()
    return jsonify({"submission": sub.to_dict()}), 201


@project_bp.route("/<int:pid>/submissions/<int:sid>", methods=["DELETE"])
@login_required
def delete_submission(pid, sid):
    err = _require_approved()
    if err:
        return err
    p = Project.query.get(pid)
    if not p or not _project_access(p):
        return jsonify({"error": "Not found."}), 404
    s = ProjectSubmission.query.get(sid)
    if not s or s.project_id != pid:
        return jsonify({"error": "Not found."}), 404
    if s.user_id != current_user.id and not current_user.is_admin:
        return jsonify({"error": "Forbidden."}), 403
    if s.file_path and s.file_path.startswith("/uploads/"):
        rel = s.file_path.replace("/uploads/", "").replace("/", os.sep)
        fp = os.path.join(UPLOAD_DIR, rel)
        if os.path.isfile(fp):
            try:
                os.remove(fp)
            except OSError:
                pass
    db.session.delete(s)
    db.session.commit()
    return jsonify({"ok": True})


@project_bp.route("/<int:pid>/final-submit", methods=["POST"])
@login_required
def final_submit(pid):
    err = _require_approved()
    if err:
        return err
    p = Project.query.get(pid)
    if not p or not _project_access(p):
        return jsonify({"error": "Not found."}), 404
    data = request.get_json(silent=True) or {}
    dep = (data.get("deployment_link") or "").strip()
    gh = (data.get("github_repo") or "").strip()
    if not dep or not gh:
        return jsonify({"error": "Deployment link and GitHub repo required."}), 400
    p.deployment_link = dep
    p.github_repo = gh
    p.status = "submitted"
    db.session.commit()
    return jsonify({"project": p.to_dict()})


@project_bp.route("/<int:pid>/finish", methods=["POST"])
@login_required
def finish_project(pid):
    err = _require_approved()
    if err:
        return err
    p = Project.query.get(pid)
    if not p or not _project_access(p):
        return jsonify({"error": "Not found."}), 404
    if not _all_members_submitted(pid):
        return jsonify({"error": "All team members must submit work first."}), 400
    p.status = "completed"
    member_rows = ProjectMember.query.filter_by(project_id=pid).all()
    user_ids = {m.user_id for m in member_rows} if member_rows else {p.creator_id}
    for uid in user_ids:
        u = User.query.get(uid)
        if u:
            u.points = (u.points or 0) + 25
    db.session.commit()
    return jsonify({"project": p.to_dict()})


@project_bp.route("/<int:pid>/correction", methods=["POST"])
@login_required
def request_correction(pid):
    if not current_user.is_authenticated or not current_user.is_admin:
        return jsonify({"error": "Admin only."}), 403
    p = Project.query.get(pid)
    if not p:
        return jsonify({"error": "Not found."}), 404
    data = request.get_json(silent=True) or {}
    note = (data.get("note") or "").strip()
    p.status = "correction_requested"
    db.session.commit()
    return jsonify({"project": p.to_dict(), "admin_note": note})
