from flask import Blueprint, jsonify, request
from flask_login import current_user, login_required

from backend.config import ROLE_SLOTS
from backend.database.db import db
from backend.models import (
    Hackathon,
    Team,
    TeamInvitation,
    TeamMember,
    User,
)

hackathon_bp = Blueprint("hackathons", __name__)


def _require_approved():
    if not current_user.is_authenticated:
        return jsonify({"error": "Authentication required."}), 401
    if not current_user.is_approved and not current_user.is_admin:
        return jsonify({"error": "Pending approval."}), 403
    return None


def _require_admin():
    if not current_user.is_authenticated or not current_user.is_admin:
        return jsonify({"error": "Admin only."}), 403
    return None


@hackathon_bp.route("/hackathons", methods=["GET"])
@login_required
def list_hackathons():
    err = _require_approved()
    if err:
        return err
    items = Hackathon.query.order_by(Hackathon.id.desc()).all()
    return jsonify({"hackathons": [h.to_dict() for h in items]})


@hackathon_bp.route("/hackathons", methods=["POST"])
@login_required
def create_hackathon():
    err = _require_admin()
    if err:
        return err
    data = request.get_json(silent=True) or {}
    h = Hackathon(
        name=(data.get("name") or "").strip() or "Untitled",
        date_str=(data.get("date") or "").strip(),
        mode=(data.get("mode") or "").strip(),
        location=(data.get("location") or "").strip(),
        description=(data.get("description") or "").strip(),
        official_link=(data.get("official_link") or "").strip(),
        team_size=int(data.get("team_size") or 5),
        creator_id=current_user.id,
    )
    db.session.add(h)
    db.session.commit()
    return jsonify({"hackathon": h.to_dict()}), 201


@hackathon_bp.route("/hackathons/<int:hid>/teams", methods=["GET"])
@login_required
def teams_for_hackathon(hid):
    err = _require_approved()
    if err:
        return err
    teams = Team.query.filter_by(hackathon_id=hid).all()
    out = []
    for t in teams:
        members = TeamMember.query.filter_by(team_id=t.id).all()
        invs = TeamInvitation.query.filter_by(team_id=t.id, status="pending").all()
        out.append(
            {
                **t.to_dict(),
                "members": [
                    {
                        "user_id": m.user_id,
                        "role": m.role,
                        "user": User.query.get(m.user_id).to_public_dict()
                        if User.query.get(m.user_id)
                        else None,
                    }
                    for m in members
                ],
                "pending_invites": len(invs),
            }
        )
    return jsonify({"teams": out})


@hackathon_bp.route("/hackathons/<int:hid>/teams", methods=["POST"])
@login_required
def create_team(hid):
    err = _require_approved()
    if err:
        return err
    hack = Hackathon.query.get(hid)
    if not hack:
        return jsonify({"error": "Hackathon not found."}), 404
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip() or f"{current_user.name}'s Team"
    t = Team(hackathon_id=hid, name=name, leader_id=current_user.id)
    db.session.add(t)
    db.session.flush()
    db.session.add(
        TeamMember(team_id=t.id, user_id=current_user.id, role="Planning Lead")
    )
    db.session.commit()
    return jsonify({"team": t.to_dict()}), 201


@hackathon_bp.route("/teams/<int:tid>", methods=["GET"])
@login_required
def get_team(tid):
    err = _require_approved()
    if err:
        return err
    t = Team.query.get(tid)
    if not t:
        return jsonify({"error": "Team not found."}), 404
    members = TeamMember.query.filter_by(team_id=t.id).all()
    return jsonify(
        {
            **t.to_dict(),
            "members": [
                {
                    "user_id": m.user_id,
                    "role": m.role,
                    "user": User.query.get(m.user_id).to_public_dict()
                    if User.query.get(m.user_id)
                    else None,
                }
                for m in members
            ],
            "role_slots": ROLE_SLOTS,
        }
    )


@hackathon_bp.route("/teams/<int:tid>/join", methods=["POST"])
@login_required
def join_team(tid):
    err = _require_approved()
    if err:
        return err
    t = Team.query.get(tid)
    if not t:
        return jsonify({"error": "Team not found."}), 404
    hack = Hackathon.query.get(t.hackathon_id)
    data = request.get_json(silent=True) or {}
    role = (data.get("role") or "").strip() or "Research Lead"
    if role not in ROLE_SLOTS:
        role = "Research Lead"
    count = TeamMember.query.filter_by(team_id=t.id).count()
    if hack and count >= (hack.team_size or 99):
        return jsonify({"error": "Team is full."}), 400
    if TeamMember.query.filter_by(team_id=t.id, user_id=current_user.id).first():
        return jsonify({"error": "Already a member."}), 400
    db.session.add(TeamMember(team_id=t.id, user_id=current_user.id, role=role))
    db.session.commit()
    return jsonify({"ok": True})


@hackathon_bp.route("/teams/<int:tid>/invite", methods=["POST"])
@login_required
def invite_to_team(tid):
    err = _require_approved()
    if err:
        return err
    t = Team.query.get(tid)
    if not t:
        return jsonify({"error": "Team not found."}), 404
    if not TeamMember.query.filter_by(team_id=t.id, user_id=current_user.id).first():
        return jsonify({"error": "You must be on the team to invite."}), 403
    data = request.get_json(silent=True) or {}
    invitee_uid = (data.get("user_uid") or data.get("public_uid") or "").strip()
    role = (data.get("role") or "").strip() or "Research Lead"
    if role not in ROLE_SLOTS:
        role = "Research Lead"
    u = User.query.filter_by(public_uid=invitee_uid).first()
    if not u:
        u = User.query.filter_by(email=invitee_uid.lower()).first()
    if not u or not u.is_approved:
        return jsonify({"error": "User not found or not approved."}), 404
    if TeamMember.query.filter_by(team_id=t.id, user_id=u.id).first():
        return jsonify({"error": "User already on team."}), 400
    inv = TeamInvitation(
        team_id=t.id,
        inviter_id=current_user.id,
        invitee_id=u.id,
        role=role,
        status="pending",
    )
    db.session.add(inv)
    db.session.commit()
    return jsonify({"ok": True, "invitation_id": inv.id})


@hackathon_bp.route("/invitations/my", methods=["GET"])
@login_required
def my_invitations():
    err = _require_approved()
    if err:
        return err
    invs = TeamInvitation.query.filter_by(
        invitee_id=current_user.id, status="pending"
    ).all()
    out = []
    for i in invs:
        t = Team.query.get(i.team_id)
        out.append(
            {
                "id": i.id,
                "team": t.to_dict() if t else None,
                "role": i.role,
                "inviter_id": i.inviter_id,
            }
        )
    return jsonify({"invitations": out})


@hackathon_bp.route("/invitations/<int:iid>/accept", methods=["POST"])
@login_required
def accept_invite(iid):
    err = _require_approved()
    if err:
        return err
    inv = TeamInvitation.query.get(iid)
    if not inv or inv.invitee_id != current_user.id:
        return jsonify({"error": "Not found."}), 404
    if inv.status != "pending":
        return jsonify({"error": "Already handled."}), 400
    t = Team.query.get(inv.team_id)
    hack = Hackathon.query.get(t.hackathon_id) if t else None
    count = TeamMember.query.filter_by(team_id=inv.team_id).count()
    if hack and count >= (hack.team_size or 99):
        return jsonify({"error": "Team is full."}), 400
    if TeamMember.query.filter_by(team_id=inv.team_id, user_id=current_user.id).first():
        inv.status = "declined"
        db.session.commit()
        return jsonify({"error": "Already on team."}), 400
    inv.status = "accepted"
    db.session.add(
        TeamMember(
            team_id=inv.team_id, user_id=current_user.id, role=inv.role
        )
    )
    db.session.commit()
    return jsonify({"ok": True})


@hackathon_bp.route("/roles/catalog", methods=["GET"])
@login_required
def roles_catalog():
    err = _require_approved()
    if err:
        return err
    catalog = [
        {
            "name": "Planning Lead",
            "description": "Owns roadmap, milestones, and documentation quality.",
            "skills": ["Roadmapping", "Specs", "Stakeholder sync", "Notion/Linear"],
        },
        {
            "name": "Pitch Lead",
            "description": "Shapes narrative, demo flow, and judging alignment.",
            "skills": ["Storytelling", "Slides", "Demo scripting", "Presentation"],
        },
        {
            "name": "Backend Developer",
            "description": "APIs, data models, integrations, and deployment plumbing.",
            "skills": ["Python/Node", "REST", "SQL", "Auth", "Cloud"],
        },
        {
            "name": "Frontend Developer",
            "description": "UI/UX implementation, accessibility, and polish.",
            "skills": ["HTML/CSS/JS", "React/Vue", "Design systems", "Performance"],
        },
        {
            "name": "Research Lead",
            "description": "Problem discovery, competitive scan, and validation.",
            "skills": ["User research", "Data synthesis", "Experiment design"],
        },
    ]
    for item in catalog:
        members = User.query.filter(
            User.is_approved.is_(True),
            User.preferred_role == item["name"],
        ).all()
        item["members"] = [u.to_public_dict() for u in members[:12]]
    return jsonify({"roles": catalog})
