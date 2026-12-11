import datetime
from trust_engine import calculate_sensor_data_trust


def test_trust_high_for_fresh_valid_consistent_reading():
    now = datetime.datetime.now(datetime.UTC).replace(tzinfo=None)
    res = calculate_sensor_data_trust(
        latest_reading_time=now,
        pressure_psi=55.0,
        flow_rate_lpm=120.0,
        recent_readings_count=10,
        expected_readings_count=10,
        adjacent_pressures=[54.0, 56.0],
    )
    assert res["score_pct"] >= 95.0
    assert res["status"] == "HIGH"
    assert res["metrics"]["validity"] == 1.0
    assert res["metrics"]["consistency"] == 1.0


def test_trust_stale_reading_over_30_mins():
    stale_time = datetime.datetime.now(datetime.UTC).replace(tzinfo=None) - datetime.timedelta(minutes=35)
    res = calculate_sensor_data_trust(
        latest_reading_time=stale_time,
        pressure_psi=55.0,
        flow_rate_lpm=120.0,
    )
    assert res["metrics"]["freshness"] == 0.0
    assert res["status"] == "LIMITED"


def test_trust_missing_timestamp():
    res = calculate_sensor_data_trust(
        latest_reading_time=None,
        pressure_psi=55.0,
        flow_rate_lpm=120.0,
    )
    assert res["metrics"]["freshness"] == 0.0


def test_trust_invalid_out_of_bounds_pressure_and_flow():
    now = datetime.datetime.now(datetime.UTC).replace(tzinfo=None)
    res_neg = calculate_sensor_data_trust(now, pressure_psi=-5.0, flow_rate_lpm=100.0)
    assert res_neg["score_pct"] == 0.0
    assert res_neg["status"] == "LOW / FAULTY"
    assert res_neg["metrics"]["validity"] == 0.0

    res_high = calculate_sensor_data_trust(now, pressure_psi=150.0, flow_rate_lpm=600.0)
    assert res_high["score_pct"] == 0.0
    assert res_high["metrics"]["validity"] == 0.0


def test_trust_conflicting_adjacent_sensors():
    now = datetime.datetime.now(datetime.UTC).replace(tzinfo=None)
    res_moderate = calculate_sensor_data_trust(
        now, pressure_psi=30.0, flow_rate_lpm=100.0, adjacent_pressures=[60.0]
    )
    assert res_moderate["metrics"]["consistency"] == 0.6

    res_severe = calculate_sensor_data_trust(
        now, pressure_psi=10.0, flow_rate_lpm=100.0, adjacent_pressures=[60.0]
    )
    assert res_severe["metrics"]["consistency"] == 0.3
