from pathlib import Path

from dotenv import load_dotenv
from flask import Flask

from app.config import Config
from app.extensions import csrf, db, login_manager


def create_app(config_object=Config):
    load_dotenv()
    app = Flask(__name__, instance_relative_config=False)
    app.config.from_object(config_object)

    # Ensure sqlite folder exists for file-backed DBs
    db_uri = app.config["SQLALCHEMY_DATABASE_URI"]
    if db_uri.startswith("sqlite:///") and ":memory:" not in db_uri:
        db_path = Path(db_uri.replace("sqlite:///", "", 1))
        if not db_path.is_absolute():
            db_path = Path(__file__).resolve().parent.parent / db_path
        db_path.parent.mkdir(parents=True, exist_ok=True)
        app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{db_path}"

    db.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)

    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    _register_blueprints(app)

    with app.app_context():
        db.create_all()
        from app.seed import seed_all

        seed_all()

    return app


def _register_blueprints(app):
    from app.blueprints.admin import admin_bp
    from app.blueprints.approvals import approvals_bp
    from app.blueprints.audit import audit_bp
    from app.blueprints.auth import auth_bp
    from app.blueprints.employees import employees_bp
    from app.blueprints.hr import hr_bp
    from app.blueprints.jml import jml_bp
    from app.blueprints.reports import reports_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(hr_bp)
    app.register_blueprint(employees_bp)
    app.register_blueprint(approvals_bp)
    app.register_blueprint(jml_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(audit_bp)
