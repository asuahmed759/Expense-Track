import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest


@pytest.fixture
def app(tmp_path, monkeypatch):
    db_path = str(tmp_path / "spendly_test.db")
    monkeypatch.setenv("SPENDLY_DB_PATH", db_path)

    import database.db as db_module
    db_module.DB_PATH = db_path

    from app import app as flask_app

    flask_app.config.update(TESTING=True)

    with flask_app.app_context():
        db_module.init_db()
        db_module.seed_db()

    yield flask_app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def login(client):
    """Register + log in a fresh user, returning their user_id. Usage: user_id = login()"""

    def _login(name="Test User", email="test@example.com", password="password123"):
        client.post(
            "/register",
            data={"name": name, "email": email, "password": password},
            follow_redirects=True,
        )
        with client.session_transaction() as sess:
            return sess["user_id"]

    return _login
