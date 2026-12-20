"""Functional and attack tests for the Travelista API.

Run:  cd backend && pytest -q
"""
import os
import tempfile
from datetime import date, timedelta

_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
os.environ["DATABASE_URL"] = f"sqlite:///{_db.name}"
os.environ["ADMIN_TOKEN"] = "test-admin-token-123456789"
os.environ["ALLOWED_ORIGINS"] = "https://sakibratul.github.io"
os.environ["RATE_LIMIT_PER_MINUTE"] = "5"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import func, inspect, select  # noqa: E402

from app.database import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Booking, ContactMessage, Subscriber  # noqa: E402
from app.security import limiter  # noqa: E402

ADMIN = {"Authorization": "Bearer test-admin-token-123456789"}
SITE = {"Origin": "https://sakibratul.github.io"}


@pytest.fixture(autouse=True)
def client():
    limiter.reset()
    with TestClient(app) as c:
        yield c


def count(model):
    with SessionLocal() as s:
        return s.execute(select(func.count()).select_from(model)).scalar_one()


def booking(**over):
    start = date.today() + timedelta(days=10)
    data = {"name": "Sakib Ratul", "email": "sakib@example.com", "phone": "01712-345678",
            "start_date": start.isoformat(), "end_date": (start + timedelta(days=3)).isoformat(),
            "package": "Bandarban", "people": 2, "comments": "Window seats please"}
    data.update(over)
    return data


# ---------- normal use ----------------------------------------------------------
def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_contact_saved(client):
    n = count(ContactMessage)
    r = client.post("/api/contact", json={"name": "Anna Müller", "email": "Anna@Example.com", "subject": "Hi", "message": "Hello there"})
    assert r.status_code == 201 and r.json()["ok"]
    assert count(ContactMessage) == n + 1
    with SessionLocal() as s:
        row = s.execute(select(ContactMessage).order_by(ContactMessage.id.desc())).scalars().first()
        assert row.email == "anna@example.com"
        assert len(row.ip_hash) == 64 and "." not in row.ip_hash  # raw IP never stored


def test_booking_saved(client):
    n = count(Booking)
    assert client.post("/api/bookings", json=booking()).status_code == 201
    assert count(Booking) == n + 1


def test_newsletter_duplicate_is_silent(client):
    assert client.post("/api/newsletter", json={"email": "reader@example.com"}).status_code == 201
    r = client.post("/api/newsletter", json={"email": "READER@example.com"})
    assert r.status_code == 201  # same answer: attackers can't test which emails are subscribed
    with SessionLocal() as s:
        assert s.execute(select(func.count()).select_from(Subscriber).where(Subscriber.email == "reader@example.com")).scalar_one() == 1


# ---------- SQL injection ---------------------------------------------------------
@pytest.mark.parametrize("payload", [
    "'; DROP TABLE bookings; --",
    "\" OR \"1\"=\"1",
    "1; DELETE FROM contact_messages WHERE 1=1",
    "Robert'); DROP TABLE contact_messages;--",
])
def test_sql_injection_is_stored_as_plain_text(client, payload):
    r = client.post("/api/contact", json={"name": "Test User", "email": "t@example.com", "subject": payload, "message": payload})
    assert r.status_code == 201
    tables = inspect(engine).get_table_names()
    assert {"bookings", "contact_messages", "newsletter_subscribers"} <= set(tables)
    with SessionLocal() as s:
        row = s.execute(select(ContactMessage).order_by(ContactMessage.id.desc())).scalars().first()
        assert row.subject == payload  # stored literally, never executed


def test_sql_injection_in_name_is_rejected(client):
    r = client.post("/api/contact", json={"name": "x' OR 1=1 --", "email": "t@example.com", "subject": "s", "message": "hello"})
    assert r.status_code == 422


def test_injection_in_choice_field_rejected(client):
    assert client.post("/api/bookings", json=booking(package="Bandarban' OR '1'='1")).status_code == 422


# ---------- XSS / malicious content --------------------------------------------------
def test_script_in_name_rejected(client):
    r = client.post("/api/contact", json={"name": "<script>alert(1)</script>", "email": "t@example.com", "subject": "s", "message": "m!"})
    assert r.status_code == 422


def test_control_characters_rejected(client):
    r = client.post("/api/contact", json={"name": "Test User", "email": "t@example.com", "subject": "a\x00b", "message": "hello"})
    assert r.status_code == 422


def test_responses_are_json_with_safe_headers(client):
    r = client.post("/api/contact", json={"name": "Test User", "email": "t@example.com", "subject": "<b>x</b>", "message": "<img src=x onerror=alert(1)>"})
    assert r.headers["content-type"].startswith("application/json")
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["x-frame-options"] == "DENY"
    assert "frame-ancestors 'none'" in r.headers["content-security-policy"]


# ---------- validation -------------------------------------------------------------
@pytest.mark.parametrize("bad", [
    {"email": "not-an-email"},
    {"people": 0}, {"people": 51}, {"people": "lots"},
    {"phone": "call me"},
    {"start_date": date.today().isoformat()},                       # not in the future
    {"end_date": (date.today() + timedelta(days=5)).isoformat()},   # before start
    {"package": "Paris"},
    {"comments": "x" * 2001},
    {"name": "A" * 81},
])
def test_booking_validation(client, bad):
    assert client.post("/api/bookings", json=booking(**bad)).status_code == 422


def test_unknown_fields_rejected(client):
    assert client.post("/api/bookings", json=booking(status="confirmed")).status_code == 422
    assert client.post("/api/bookings", json=booking(id=1)).status_code == 422


def test_errors_do_not_leak_internals(client):
    r = client.post("/api/bookings", json=booking(email="nope"))
    body = r.text.lower()
    assert "traceback" not in body and "sqlalchemy" not in body and "select" not in body


# ---------- abuse --------------------------------------------------------------------
def test_honeypot_bot_gets_fake_success_and_nothing_stored(client):
    n = count(ContactMessage)
    r = client.post("/api/contact", json={"name": "Bot Bot", "email": "b@example.com", "subject": "s", "message": "spam", "_honey": "gotcha"})
    assert r.status_code == 201
    assert count(ContactMessage) == n


def test_rate_limit(client):
    codes = [client.post("/api/newsletter", json={"email": f"u{i}@example.com"}).status_code for i in range(7)]
    assert codes[:5] == [201] * 5
    assert codes[5] == 429 and codes[6] == 429


def test_oversized_body_rejected(client):
    r = client.post("/api/contact", content=b'{"x":"' + b"a" * 20000 + b'"}', headers={"Content-Type": "application/json"})
    assert r.status_code == 413


def test_get_on_post_endpoint_not_allowed(client):
    assert client.get("/api/bookings").status_code == 405


# ---------- CORS: only the real website may call the API from a browser --------------
def test_cors_allows_site(client):
    r = client.options("/api/contact", headers={**SITE, "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"})
    assert r.headers.get("access-control-allow-origin") == "https://sakibratul.github.io"


def test_cors_blocks_other_sites(client):
    r = client.options("/api/contact", headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "POST"})
    assert "access-control-allow-origin" not in r.headers


# ---------- admin -------------------------------------------------------------------
def test_admin_needs_token(client):
    assert client.get("/api/admin/bookings").status_code == 401
    assert client.get("/api/admin/bookings", headers={"Authorization": "Bearer wrong"}).status_code == 401


def test_admin_lists_bookings(client):
    client.post("/api/bookings", json=booking())
    r = client.get("/api/admin/bookings?limit=5", headers=ADMIN)
    assert r.status_code == 200 and r.json() and "ip_hash" not in r.json()[0]


def test_admin_query_params_are_validated(client):
    assert client.get("/api/admin/bookings?limit=1;DROP TABLE bookings", headers=ADMIN).status_code == 422
    assert client.get("/api/admin/bookings?limit=100000", headers=ADMIN).status_code == 422


def test_docs_hidden_in_production(client):
    assert client.get("/docs").status_code == 404
    assert client.get("/openapi.json").status_code == 404


# ---------- hardening added in the full recheck ---------------------------------
def test_chunked_oversized_body_rejected_without_content_length(client):
    def chunks():
        for _ in range(40):
            yield b"x" * 1024  # 40 KB, no Content-Length header
    r = client.post("/api/contact", content=chunks(), headers={"Content-Type": "application/json"})
    assert r.status_code == 413


def test_admin_brute_force_is_locked_out(client):
    from app.security import failed_admin
    failed_admin.reset()
    for _ in range(10):
        assert client.get("/api/admin/bookings", headers={"Authorization": "Bearer wrong"}).status_code == 401
    assert client.get("/api/admin/bookings", headers={"Authorization": "Bearer wrong"}).status_code == 429
    # even the right token is refused while locked out
    assert client.get("/api/admin/bookings", headers=ADMIN).status_code == 429
    failed_admin.reset()
    assert client.get("/api/admin/bookings", headers=ADMIN).status_code == 200


def test_admin_subscribers_paginated(client):
    assert client.get("/api/admin/subscribers?limit=0", headers=ADMIN).status_code == 422
    assert client.get("/api/admin/subscribers?limit=5", headers=ADMIN).status_code == 200


def test_config_warns_about_weak_settings():
    from app.config import Settings
    s = Settings()
    s.admin_token = "short"
    s.enable_docs = True
    s.allowed_origins = ["*"]
    text = " ".join(s.problems())
    assert "ADMIN_TOKEN" in text and "ENABLE_DOCS" in text and "'*'" in text
