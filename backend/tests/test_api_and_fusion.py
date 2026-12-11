def test_health_endpoint(client):
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ONLINE"
    assert "Aqua-Sentinel" in data["system"]


def test_complaint_lifecycle_and_validation(client, authority_headers):
    # Invalid payload -> 422
    bad = client.post("/api/v1/complaints", json={"invalid": 1})
    assert bad.status_code == 422

    # Valid complaint
    payload = {
        "text": "No water in the whole street since morning",
        "lat": 12.9001,
        "lng": 80.1001,
        "zone_id": "ZONE_A",
    }
    res1 = client.post("/api/v1/complaints", json=payload)
    assert res1.status_code == 200
    c1 = res1.json()
    assert c1["symptom"] == "NO_WATER"
    assert c1["scope"] == "ENTIRE_STREET"
    assert c1["zone_id"] == "ZONE_A"

    # Duplicate complaint in same zone
    res2 = client.post("/api/v1/complaints", json=payload)
    assert res2.status_code == 200

    listed = client.get("/api/v1/complaints", headers=authority_headers).json()
    assert len(listed) == 2


def test_different_zones_create_separate_complaints(client, authority_headers):
    client.post("/api/v1/simulator/reset", headers=authority_headers)
    client.post(
        "/api/v1/complaints",
        json={"text": "No water in Zone A", "lat": 12.90, "lng": 80.10, "zone_id": "ZONE_A"},
    )
    client.post(
        "/api/v1/complaints",
        json={"text": "Dirty water in Zone B", "lat": 12.95, "lng": 80.15, "zone_id": "ZONE_B"},
    )
    complaints = client.get("/api/v1/complaints", headers=authority_headers).json()
    zones = {c["zone_id"] for c in complaints}
    assert "ZONE_A" in zones
    assert "ZONE_B" in zones


def test_simulator_scenarios_assignment_and_reset(client, authority_headers):
    client.post("/api/v1/simulator/reset", headers=authority_headers)
    for step in (1, 2, 3):
        res = client.post(
            "/api/v1/simulator/scenario/trigger",
            json={"scenario_type": "PIPE_BURST", "step": step},
            headers=authority_headers,
        )
        assert res.status_code == 200

    # Invalid incident assignment -> 404
    bad_assign = client.post(
        "/api/v1/incidents/NON_EXISTENT_ID/assign",
        json={"team_name": "Pytest-Team-1"},
        headers=authority_headers,
    )
    assert bad_assign.status_code == 404

    # Reset simulator
    reset_res = client.post("/api/v1/simulator/reset", headers=authority_headers)
    assert reset_res.status_code == 200
    assert client.get("/api/v1/incidents/active", headers=authority_headers).json() == []


def test_incident_verify_and_field_workflow(client, test_db, authority_headers):
    from simulator import TelemetrySimulator

    TelemetrySimulator.seed_initial_data(test_db)
    for step in (1, 2, 3):
        res = client.post(
            "/api/v1/simulator/scenario/trigger",
            json={"scenario_type": "PIPE_BURST", "step": step},
            headers=authority_headers,
        )
        assert res.status_code == 200

    incidents = client.get("/api/v1/incidents/active", headers=authority_headers).json()
    assert len(incidents) >= 1
    inc_id = incidents[0]["id"]

    # Verify missing incident -> 404
    assert (
        client.post(
            "/api/v1/incidents/MISSING_ID/verify",
            json={"operator_name": "Op1"},
            headers=authority_headers,
        ).status_code
        == 404
    )

    # Verify valid incident
    v_res = client.post(
        f"/api/v1/incidents/{inc_id}/verify",
        json={"operator_name": "Op1", "notes": "Confirmed"},
        headers=authority_headers,
    )
    assert v_res.status_code == 200
    assert v_res.json()["new_status"] == "VERIFIED"

    # Assign team
    a_res = client.post(
        f"/api/v1/incidents/{inc_id}/assign",
        json={"team_name": "Field-Alpha"},
        headers=authority_headers,
    )
    assert a_res.status_code == 200
    assignment_id = a_res.json()["assignment_id"]

    # Get field assignments
    fa_list = client.get("/api/v1/field/assignments", headers=authority_headers).json()
    assert len(fa_list) == 1
    assert fa_list[0]["assignment_id"] == assignment_id
    assert fa_list[0]["team_name"] == "Field-Alpha"

    # Field update: missing assignment -> 404
    assert (
        client.post(
            "/api/v1/field/updates?assignment_id=99999",
            json={"actor": "Tech1", "status_change": "INVESTIGATING", "notes": "En route"},
            headers=authority_headers,
        ).status_code
        == 404
    )

    # Field update: invalid status -> 400
    assert (
        client.post(
            f"/api/v1/field/updates?assignment_id={assignment_id}",
            json={"actor": "Tech1", "status_change": "INVALID_STATUS", "notes": "Bad"},
            headers=authority_headers,
        ).status_code
        == 400
    )

    # Field update: valid transition
    u_res = client.post(
        f"/api/v1/field/updates?assignment_id={assignment_id}",
        json={"actor": "Tech1", "status_change": "INVESTIGATING", "notes": "Inspecting valve"},
        headers=authority_headers,
    )
    assert u_res.status_code == 200
    assert u_res.json()["new_status"] == "INVESTIGATING"

    # Reset cleans up simulation state
    assert client.post("/api/v1/simulator/reset", headers=authority_headers).status_code == 200
    assert client.get("/api/v1/incidents/active", headers=authority_headers).json() == []
