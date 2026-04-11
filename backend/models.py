from datetime import datetime

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from backend.database.db import db


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    public_uid = db.Column(db.String(32), unique=True, nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False)
    phone = db.Column(db.String(40), unique=True, nullable=True)
    profile_photo = db.Column(db.String(512), nullable=True)
    preferred_role = db.Column(db.String(80), nullable=True)
    skill_level = db.Column(db.String(40), nullable=True)
    experience = db.Column(db.Text, nullable=True)
    password_hash = db.Column(db.String(256), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    is_approved = db.Column(db.Boolean, default=False)
    points = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def to_public_dict(self):
        return {
            "id": self.id,
            "public_uid": self.public_uid,
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
            "profile_photo": self.profile_photo,
            "preferred_role": self.preferred_role,
            "skill_level": self.skill_level,
            "experience": self.experience,
            "points": self.points,
            "is_approved": self.is_approved,
            "is_admin": self.is_admin,
        }


class Hackathon(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    date_str = db.Column(db.String(100))
    mode = db.Column(db.String(80))
    location = db.Column(db.String(200))
    description = db.Column(db.Text)
    official_link = db.Column(db.String(512))
    team_size = db.Column(db.Integer, default=5)
    creator_id = db.Column(db.Integer, db.ForeignKey("user.id"))

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "date": self.date_str,
            "mode": self.mode,
            "location": self.location,
            "description": self.description,
            "official_link": self.official_link,
            "team_size": self.team_size,
            "creator_id": self.creator_id,
        }


class Team(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    hackathon_id = db.Column(db.Integer, db.ForeignKey("hackathon.id"), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    leader_id = db.Column(db.Integer, db.ForeignKey("user.id"))

    def to_dict(self):
        return {
            "id": self.id,
            "hackathon_id": self.hackathon_id,
            "name": self.name,
            "leader_id": self.leader_id,
        }


class TeamMember(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey("team.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    role = db.Column(db.String(80), nullable=False)
    __table_args__ = (db.UniqueConstraint("team_id", "user_id", name="uq_team_user"),)


class TeamInvitation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey("team.id"), nullable=False)
    inviter_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    invitee_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    role = db.Column(db.String(80), nullable=False)
    status = db.Column(db.String(20), default="pending")


class Project(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    hackathon_id = db.Column(db.Integer, db.ForeignKey("hackathon.id"), nullable=True)
    team_id = db.Column(db.Integer, db.ForeignKey("team.id"), nullable=True)
    deadline = db.Column(db.String(100))
    status = db.Column(db.String(40), default="active")
    deployment_link = db.Column(db.String(512))
    github_repo = db.Column(db.String(512))
    creator_id = db.Column(db.Integer, db.ForeignKey("user.id"))

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "hackathon_id": self.hackathon_id,
            "team_id": self.team_id,
            "deadline": self.deadline,
            "status": self.status,
            "deployment_link": self.deployment_link,
            "github_repo": self.github_repo,
            "creator_id": self.creator_id,
        }


class ProjectMember(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey("project.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    role = db.Column(db.String(80), nullable=True)
    __table_args__ = (db.UniqueConstraint("project_id", "user_id", name="uq_project_user"),)


class ProjectSubmission(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey("project.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    submission_type = db.Column(db.String(40), nullable=False)
    link_url = db.Column(db.String(1024), nullable=True)
    file_path = db.Column(db.String(512), nullable=True)
    note = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "project_id": self.project_id,
            "user_id": self.user_id,
            "submission_type": self.submission_type,
            "link_url": self.link_url,
            "file_path": self.file_path,
            "note": self.note,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
