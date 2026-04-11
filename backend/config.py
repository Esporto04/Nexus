import os

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATABASE_DIR = os.path.join(BASE_DIR, "database")
DATABASE_PATH = os.path.join(DATABASE_DIR, "nexus.db")
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")
ASSETS_DIR = os.path.join(BASE_DIR, "assets")

SECRET_KEY = os.environ.get("NEXUS_SECRET_KEY", "nexus-dev-secret-change-in-production")
SQLALCHEMY_DATABASE_URI = f"sqlite:///{DATABASE_PATH.replace(chr(92), '/')}"
SQLALCHEMY_TRACK_MODIFICATIONS = False
MAX_CONTENT_LENGTH = 32 * 1024 * 1024

ADMIN_EMAIL = "admin04@gmail.com"
ADMIN_PASSWORD = "admin04@gmail.com"

ROLE_SLOTS = [
    "Planning Lead",
    "Pitch Lead",
    "Backend Developer",
    "Frontend Developer",
    "Research Lead",
]

SUBMISSION_TYPES = ["backend", "frontend", "pitch", "planning", "research"]
