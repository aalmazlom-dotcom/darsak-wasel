"""Tests run against a real PostgreSQL database: set TEST_DATABASE_URL to an EMPTY database."""
import os
import sys
from io import BytesIO
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
os.environ["DATABASE_URL"] = os.environ["TEST_DATABASE_URL"]
os.environ.pop("EXTERNAL_DATABASE_URL", None)
os.environ["SECRET_KEY"] = "test-only-secret-key-0123456789-abcdef"
os.environ["APP_ENV"] = "development"

from app import create_app  # noqa: E402
from app.models import Setting, db, now  # noqa: E402
from seed.seed import seed  # noqa: E402

ADMIN_PW, DEMO_PW = "Admin-test-2026", "Demo-test-2026"
PDF = b"%PDF-1.4\n1 0 obj<</Type/Catalog>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n"


@pytest.fixture(scope="session")
def app():
    app = create_app({"TESTING": True})
    with app.app_context():
        db.drop_all()
        db.create_all()
        db.session.add(Setting(key="installed_at", value=now().isoformat()))
        app.seed_total = seed(ADMIN_PW, DEMO_PW)
    yield app


class Client:
    """A browser-like client that keeps the cookie and sends the CSRF token."""

    def __init__(self, app, email=None, password=DEMO_PW):
        self.http = app.test_client()
        self.csrf = self.http.get("/api/v1/session").json["csrf"]
        if email:
            r = self.call("POST", "/session", {"email": email, "password": password})
            assert r.status_code == 200, r.json
            self.csrf, self.user = r.json["csrf"], r.json["user"]

    def call(self, method, path, data=None, files=None, headers=None):
        headers = {"X-CSRF-Token": self.csrf, **(headers or {})}
        if files is not None:
            form = {**(data or {}), **{k: (BytesIO(b), n) for k, (n, b) in files.items()}}
            return self.http.open("/api/v1" + path, method=method, data=form, headers=headers,
                                  content_type="multipart/form-data")
        return self.http.open("/api/v1" + path, method=method, json=data, headers=headers)

    def get(self, path, **kw):
        return self.call("GET", path, **kw)


@pytest.fixture
def admin(app):
    return Client(app, "admin@darsak.example", ADMIN_PW)


@pytest.fixture
def doctor(app):
    return Client(app, "doctor@darsak.example")


@pytest.fixture
def other_doctor(app):
    return Client(app, "instructor2@darsak.example")


@pytest.fixture
def student(app):
    return Client(app, "student@darsak.example")


@pytest.fixture
def classmate(app):
    return Client(app, "student2@darsak.example")


@pytest.fixture
def outsider(app):
    return Client(app, "student12@darsak.example")  # not enrolled in DBS202 or WEB210


@pytest.fixture
def anyone(app):
    return Client(app)


@pytest.fixture
def cid(admin):
    """Course ids by code."""
    return {c["code"]: c["id"] for c in admin.get("/courses").json["items"]}
