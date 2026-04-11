import os

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def init_db(app):
    from backend.config import DATABASE_DIR, UPLOAD_DIR

    os.makedirs(DATABASE_DIR, exist_ok=True)
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    os.makedirs(os.path.join(UPLOAD_DIR, "photos"), exist_ok=True)
    os.makedirs(os.path.join(UPLOAD_DIR, "projects"), exist_ok=True)
    db.init_app(app)
    with app.app_context():
        db.create_all()
