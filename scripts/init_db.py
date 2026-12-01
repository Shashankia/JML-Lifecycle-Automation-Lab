from app import create_app
from app.extensions import db


if __name__ == "__main__":
    application = create_app()
    with application.app_context():
        db.create_all()
        print("Database initialized.")
