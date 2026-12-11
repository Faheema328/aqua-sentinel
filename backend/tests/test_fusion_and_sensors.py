import datetime
from models import Complaint, Sensor, TelemetryReading, Zone
from fusion_engine import IncidentFusionEngine
from trust_engine import calculate_sensor_data_trust


from simulator import TelemetrySimulator


def test_fusion_empty_zone_returns_none(test_db):
    res = IncidentFusionEngine.evaluate_zone_fusion(test_db, "ZONE_EMPTY")
    assert res is None


def test_fusion_with_complaints_and_telemetry_anomaly(test_db):
    now = datetime.datetime.now(datetime.UTC).replace(tzinfo=None)
    zone = Zone(id="ZONE_TEST", name="Test Zone", center_lat=12.9, center_lng=80.1)
    test_db.add(zone)
    sensor = Sensor(
        id="SENS-TEST-1",
        name="Test Sensor",
        zone_id="ZONE_TEST",
        lat=12.9,
        lng=80.1,
        baseline_pressure=60.0,
    )
    test_db.add(sensor)
    test_db.add(
        TelemetryReading(
            sensor_id="SENS-TEST-1",
            pressure_psi=15.0,
            flow_rate_lpm=250.0,
            is_anomaly=True,
            recorded_at=now,
        )
    )
    for i in range(3):
        test_db.add(
            Complaint(
                original_text=f"No water in street {i}",
                symptom="NO_WATER",
                scope="ENTIRE_STREET",
                time_clue="SINCE_MORNING",
                lat=12.9 + i * 0.0001,
                lng=80.1 + i * 0.0001,
                zone_id="ZONE_TEST",
                grid_id="GRID_TEST",
                created_at=now,
            )
        )
    test_db.commit()

    res = IncidentFusionEngine.evaluate_zone_fusion(test_db, "ZONE_TEST")
    assert res["complaint_count"] == 3
    assert res["evidence_score"] > 50.0
    signal_types = {e["signal_type"] for e in res["evidences"]}
    assert {"GEOGRAPHIC", "TEMPORAL", "SYMPTOM", "TELEMETRY", "VOLUME"}.issubset(signal_types)


def test_sensors_live_endpoint_after_seed(client, test_db, authority_headers):
    TelemetrySimulator.seed_initial_data(test_db)
    res = client.get("/api/v1/sensors/live", headers=authority_headers)
    assert res.status_code == 200
    sensors = res.json()
    assert len(sensors) >= 1
    for s in sensors:
        assert "data_trust" in s
        assert "score_pct" in s["data_trust"]


def test_trust_zero_availability():
    now = datetime.datetime.now(datetime.UTC).replace(tzinfo=None)
    res = calculate_sensor_data_trust(
        latest_reading_time=now,
        pressure_psi=55.0,
        flow_rate_lpm=100.0,
        recent_readings_count=0,
        expected_readings_count=10,
    )
    assert res["metrics"]["availability"] == 0.0
    assert res["score_pct"] == 80.0


def test_db_rollback_does_not_persist(test_db):
    test_db.add(Zone(id="ZONE_ROLLBACK", name="Rollback Zone", center_lat=12.0, center_lng=80.0))
    test_db.rollback()
    assert test_db.query(Zone).filter(Zone.id == "ZONE_ROLLBACK").first() is None
