import pytest

from app import create_app
from app.config import TestConfig
from app.extensions import db
from app.models import Department, JobRole, User
from app.seed import seed_all


@pytest.fixture()
def app():
    application = create_app(TestConfig)
    yield application


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def login():
    def _login(client, username, password):
        return client.post(
            "/login",
            data={"username": username, "password": password},
            follow_redirects=True,
        )

    return _login


@pytest.fixture()
def dept_role_ids(app):
    with app.app_context():
        eng = Department.query.filter_by(code="ENG").first()
        fin = Department.query.filter_by(code="FIN").first()
        engineer = JobRole.query.filter_by(code="ENGINEER").first()
        analyst = JobRole.query.filter_by(code="ANALYST").first()
        return {
            "eng": eng.id,
            "fin": fin.id,
            "engineer": engineer.id,
            "analyst": analyst.id,
        }
