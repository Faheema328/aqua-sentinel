import datetime
from auth import hash_password, verify_password, create_access_token
from models import User


def _make_user(test_db, username: str, role: str, team_name: str | None = None) -> User:
    u = User(
        username=username,
        password_hash=hash_password("TestPass!2026"),
        role=role,
        team_name=team_name,
        is_active=True,
    )
    test_db.add(u)
    test_db.commit()
    test_db.refresh(u)
    return u


def test_password_hashing_and_verification():
    hashed = hash_password("MySecretPass!99")
    assert hashed != "MySecretPass!99"
    assert verify_password("MySecretPass!99", hashed) is True
    assert verify_password("WrongPass", hashed) is False


def test_login_success_and_failure(client, authority_user):
    ok = client.post(
        "/api/v1/auth/login",
        json={"username": "test_authority", "password": "StrongAuthPass!123"},
    )
    assert ok.status_code == 200
    body = ok.json()
    assert body["role"] == "AUTHORITY"
    assert body["token_type"] == "bearer"
    assert len(body["access_token"]) > 20

    bad = client.post(
        "/api/v1/auth/login",
        json={"username": "test_authority", "password": "wrong"},
    )
    assert bad.status_code == 401


def test_missing_invalid_and_expired_jwt(client, authority_user):
    assert client.get("/api/v1/complaints").status_code == 401
    assert (
        client.get(
            "/api/v1/complaints",
            headers={"Authorization": "Bearer not.a.valid.jwt"},
        ).status_code
        == 401
    )
    expired = create_access_token(
        authority_user, expires_delta=datetime.timedelta(seconds=-10)
    )
    assert (
        client.get(
            "/api/v1/complaints",
            headers={"Authorization": f"Bearer {expired}"},
        ).status_code
        == 401
    )


def test_public_citizen_complaint_allowed_without_token(client):
    res = client.post(
        "/api/v1/complaints",
        json={"text": "No water in street", "lat": 12.9, "lng": 80.1, "zone_id": "ZONE_A"},
    )
    assert res.status_code == 200


def test_citizen_and_field_team_blocked_from_authority_routes(client, test_db):
    citizen = _make_user(test_db, "citizen_1", "CITIZEN")
    field = _make_user(test_db, "field_alpha", "FIELD_TEAM", team_name="Alpha")

    for u in (citizen, field):
        headers = {"Authorization": f"Bearer {create_access_token(u)}"}
        assert client.get("/api/v1/complaints", headers=headers).status_code == 403
        assert (
            client.post(
                "/api/v1/simulator/scenario/trigger",
                json={"scenario_type": "PIPE_BURST", "step": 1},
                headers=headers,
            ).status_code
            == 403
        )
        assert client.post("/api/v1/simulator/reset", headers=headers).status_code == 403
        assert (
            client.post(
                "/api/v1/auth/users",
                json={"username": "rogue", "password": "Password123!", "role": "AUTHORITY"},
                headers=headers,
            ).status_code
            == 403
        )


def test_field_team_isolation_between_teams(client, test_db, authority_headers):
    from simulator import TelemetrySimulator

    TelemetrySimulator.seed_initial_data(test_db)
    for step in (1, 2, 3):
        client.post(
            "/api/v1/simulator/scenario/trigger",
            json={"scenario_type": "PIPE_BURST", "step": step},
            headers=authority_headers,
        )
    inc_id = client.get("/api/v1/incidents/active", headers=authority_headers).json()[0]["id"]
    assign_res = client.post(
        f"/api/v1/incidents/{inc_id}/assign",
        json={"team_name": "Alpha"},
        headers=authority_headers,
    )
    aid = assign_res.json()["assignment_id"]

    team_alpha = _make_user(test_db, "alpha_user", "FIELD_TEAM", team_name="Alpha")
    team_beta = _make_user(test_db, "beta_user", "FIELD_TEAM", team_name="Beta")
    alpha_headers = {"Authorization": f"Bearer {create_access_token(team_alpha)}"}
    beta_headers = {"Authorization": f"Bearer {create_access_token(team_beta)}"}

    # Alpha sees its assignment; Beta sees 0
    assert len(client.get("/api/v1/field/assignments", headers=alpha_headers).json()) == 1
    assert len(client.get("/api/v1/field/assignments", headers=beta_headers).json()) == 0

    # Beta cannot update Alpha's assignment
    assert (
        client.post(
            f"/api/v1/field/updates?assignment_id={aid}",
            json={"actor": "Beta", "status_change": "INVESTIGATING", "notes": "Hijack"},
            headers=beta_headers,
        ).status_code
        == 403
    )

    # Alpha can update its own assignment
    assert (
        client.post(
            f"/api/v1/field/updates?assignment_id={aid}",
            json={"actor": "Alpha", "status_change": "INVESTIGATING", "notes": "On site"},
            headers=alpha_headers,
        ).status_code
        == 200
    )


def test_authority_can_provision_field_user(client, authority_headers):
    res = client.post(
        "/api/v1/auth/users",
        json={
            "username": "field_gamma",
            "password": "GammaPassword!123",
            "role": "FIELD_TEAM",
            "team_name": "Gamma",
        },
        headers=authority_headers,
    )
    assert res.status_code == 201
    assert res.json()["role"] == "FIELD_TEAM"
