import math
import datetime
from typing import List

def calculate_sensor_data_trust(
    latest_reading_time: datetime.datetime,
    pressure_psi: float,
    flow_rate_lpm: float,
    baseline_pressure: float = 60.0,
    recent_readings_count: int = 10,
    expected_readings_count: int = 10,
    adjacent_pressures: List[float] = None
) -> dict:
    """
    Data Trust Engine calculating composite score (0.0 to 1.0) and status classification.
    Formula:
    Score = w_fresh * Freshness + w_avail * Availability + w_valid * Validity + w_cons * Consistency
    """
    now = datetime.datetime.now(datetime.UTC).replace(tzinfo=None)
    time_diff_mins = max(0.0, (now - latest_reading_time).total_seconds() / 60.0) if latest_reading_time else 999.0
    
    # 1. Freshness (decay constant tau = 15 mins)
    freshness = math.exp(-time_diff_mins / 15.0)
    if time_diff_mins > 30.0:
        freshness = 0.0

    # 2. Availability
    availability = min(1.0, max(0.0, recent_readings_count / float(max(1, expected_readings_count))))

    # 3. Validity (Hard bounds check: Pressure must be between 0 and 120 PSI, Flow between 0 and 500 LPM)
    validity = 1.0
    if pressure_psi < 0.0 or pressure_psi > 120.0 or flow_rate_lpm < 0.0 or flow_rate_lpm > 500.0:
        validity = 0.0

    # 4. Consistency with adjacent sensors in same zone
    consistency = 1.0
    if adjacent_pressures and len(adjacent_pressures) > 0 and validity > 0.0:
        avg_adjacent = sum(adjacent_pressures) / len(adjacent_pressures)
        diff = abs(pressure_psi - avg_adjacent)
        # If deviation from neighbors is huge (> 40 PSI), downgrade consistency score
        if diff > 40.0:
            consistency = 0.3
        elif diff > 25.0:
            consistency = 0.6

    # Weighted Composite Calculation
    w_fresh, w_avail, w_valid, w_cons = 0.30, 0.20, 0.30, 0.20
    composite_trust = (w_fresh * freshness) + (w_avail * availability) + (w_valid * validity) + (w_cons * consistency)
    
    # Force 0 trust if invalid
    if validity == 0.0:
        composite_trust = 0.0

    score_pct = round(composite_trust * 100.0, 1)

    if score_pct >= 80.0:
        status = "HIGH"
    elif score_pct >= 50.0:
        status = "LIMITED"
    else:
        status = "LOW / FAULTY"

    return {
        "score_pct": score_pct,
        "trust_factor": round(composite_trust, 2),
        "status": status,
        "metrics": {
            "freshness": round(freshness, 2),
            "availability": round(availability, 2),
            "validity": round(validity, 2),
            "consistency": round(consistency, 2)
        }
    }
