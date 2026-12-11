def test_cors_allowed_and_untrusted_origins(client):
    # Allowed origin preflight
    ok_preflight = client.options(
        "/api/v1/complaints",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Content-Type,Authorization",
        },
    )
    assert ok_preflight.status_code == 200
    assert ok_preflight.headers.get("access-control-allow-origin") == "http://localhost:5173"

    # Untrusted origin rejected
    bad_req = client.get(
        "/api/v1/health",
        headers={"Origin": "https://untrusted.example.com"},
    )
    assert bad_req.status_code == 200
    assert bad_req.headers.get("access-control-allow-origin") is None


def test_login_rate_limiting(client, authority_user):
    for _ in range(10):
        res = client.post(
            "/api/v1/auth/login",
            json={"username": "test_authority", "password": "wrong"},
        )
        assert res.status_code == 401

    blocked = client.post(
        "/api/v1/auth/login",
        json={"username": "test_authority", "password": "StrongAuthPass!123"},
    )
    assert blocked.status_code == 429
    assert "retry-after" in blocked.headers


def test_complaint_rate_limiting(client):
    payload = {"text": "No water", "lat": 12.9, "lng": 80.1, "zone_id": "ZONE_A"}
    for _ in range(15):
        assert client.post("/api/v1/complaints", json=payload).status_code == 200

    blocked = client.post("/api/v1/complaints", json=payload)
    assert blocked.status_code == 429


def test_simulator_rate_limiting_and_polling_unaffected(client, authority_headers):
    for _ in range(20):
        res = client.post(
            "/api/v1/simulator/scenario/trigger",
            json={"scenario_type": "PIPE_BURST", "step": 1},
            headers=authority_headers,
        )
        assert res.status_code == 200

    blocked = client.post(
        "/api/v1/simulator/scenario/trigger",
        json={"scenario_type": "PIPE_BURST", "step": 1},
        headers=authority_headers,
    )
    assert blocked.status_code == 429

    # Normal GET polling remains unaffected
    for _ in range(25):
        assert client.get("/api/v1/sensors/live", headers=authority_headers).status_code == 200
