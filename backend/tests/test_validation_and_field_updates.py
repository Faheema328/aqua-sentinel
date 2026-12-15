from fastapi.testclient import TestClient

from main import app
from database import get_db, Base, engine
from models import User
from auth import hash_password


def _setup_users():
    Base.metadata.create_all(bind=engine)
    db = next(get_db())
    for uname, role, team in [
        ("test_auth_val", "AUTHORITY", None),
        ("test_field_val", "FIELD_TEAM", "Team Alpha"),
    ]:
        if not db.query(User).filter(User.username == uname).first():
            db.add(
                User(
                    username=uname,
                    password_hash=hash_password("TestPass123!"),
                    role=role,
                    team_name=team,
                    is_active=True,
                )
            )
    db.commit()


def _login(client: TestClient, username: str) -> dict:
    r = client.post("/api/v1/auth/login", json={"username": username, "password": "TestPass123!"})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_complaint_rejects_empty_and_whitespace_text():
    client = TestClient(app)

    r_empty = client.post(
        "/api/v1/complaints",
        json={"text": "", "lat": 12.8794, "lng": 80.0526, "zone_id": "ZONE_A"},
    )
    assert r_empty.status_code == 422

    r_ws = client.post(
        "/api/v1/complaints",
        json={"text": "   \t\n  ", "lat": 12.8794, "lng": 80.0526, "zone_id": "ZONE_A"},
    )
    assert r_ws.status_code == 422

    r_valid = client.post(
        "/api/v1/complaints",
        json={"text": "Low water pressure near Dhaanish College", "lat": 12.8794, "lng": 80.0526, "zone_id": "ZONE_A"},
    )
    assert r_valid.status_code == 200


def test_field_update_supported_statuses_and_history():
    _setup_users()
    client = TestClient(app)
    auth_hdr = _login(client, "test_auth_val")
    field_hdr = _login(client, "test_field_val")

    client.post("/api/v1/simulator/reset", headers=auth_hdr)
    for step in (1, 2, 3):
        assert client.post("/api/v1/simulator/scenario/trigger", json={"step": step, "zone_id": "ZONE_A"}, headers=auth_hdr).status_code == 200

    inc_id = client.get("/api/v1/incidents/active", headers=auth_hdr).json()[0]["id"]
    assert client.post(f"/api/v1/incidents/{inc_id}/verify", json={}, headers=auth_hdr).status_code == 200
    assert client.post(f"/api/v1/incidents/{inc_id}/assign", json={"team_name": "Team Alpha"}, headers=auth_hdr).status_code == 200

    aid = client.get("/api/v1/field/assignments", headers=field_hdr).json()[0]["assignment_id"]

    # Invalid status is rejected with 400
    r_bad = client.post(
        "/api/v1/field/updates",
        params={"assignment_id": aid},
        json={"status_change": "ON_SITE", "notes": "Bad status", "actor": "test_field_val"},
        headers=field_hdr,
    )
    assert r_bad.status_code == 400

    # Supported status INVESTIGATING succeeds and is recorded in history
    r_inv = client.post(
        "/api/v1/field/updates",
        params={"assignment_id": aid},
        json={"status_change": "INVESTIGATING", "notes": "Inspecting main valve", "actor": "test_field_val"},
        headers=field_hdr,
    )
    assert r_inv.status_code == 200
    assert r_inv.json()["new_status"] == "INVESTIGATING"

    assignments = client.get("/api/v1/field/assignments", headers=field_hdr).json()
    updates = assignments[0]["updates"]
    assert any(u["status_change"] == "INVESTIGATING" and u["notes"] == "Inspecting main valve" for u in updates)
