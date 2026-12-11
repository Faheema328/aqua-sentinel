import math
import datetime
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from models import Complaint, Sensor, TelemetryReading, Incident, IncidentEvidence, Zone
from trust_engine import calculate_sensor_data_trust

def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate Haversine distance in meters between two lat/lng points."""
    R = 6371000.0 # Earth radius in meters
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    
    a = math.sin(dphi / 2.0)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0)**2
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return R * c

class IncidentFusionEngine:
    """
    Deterministic & Explainable Incident Fusion Engine.
    Fuses complaints, spatial proximity, time window, symptom correlation, and telemetry deviations
    into a mathematically transparent Evidence Score (/100).
    """

    @classmethod
    def evaluate_zone_fusion(cls, db: Session, zone_id: str) -> Dict[str, Any]:
        zone = db.query(Zone).filter(Zone.id == zone_id).first()
        if not zone:
            return None

        # Fetch recent complaints in zone (last 4 hours)
        cutoff_time = datetime.datetime.now(datetime.UTC).replace(tzinfo=None) - datetime.timedelta(hours=4)
        complaints = db.query(Complaint).filter(
            Complaint.zone_id == zone_id,
            Complaint.created_at >= cutoff_time
        ).all()

        # Fetch zone sensors & latest telemetry
        sensors = db.query(Sensor).filter(Sensor.zone_id == zone_id).all()
        telemetry_anomalies = []
        data_trust_scores = []
        
        for sensor in sensors:
            latest_tr = db.query(TelemetryReading).filter(
                TelemetryReading.sensor_id == sensor.id
            ).order_by(TelemetryReading.recorded_at.desc()).first()
            
            if latest_tr:
                trust_info = calculate_sensor_data_trust(
                    latest_reading_time=latest_tr.recorded_at,
                    pressure_psi=latest_tr.pressure_psi,
                    flow_rate_lpm=latest_tr.flow_rate_lpm,
                    baseline_pressure=sensor.baseline_pressure
                )
                data_trust_scores.append(trust_info["trust_factor"])
                
                pressure_drop = sensor.baseline_pressure - latest_tr.pressure_psi
                if pressure_drop > 10.0:
                    telemetry_anomalies.append({
                        "sensor_id": sensor.id,
                        "sensor_name": sensor.name,
                        "pressure_drop": pressure_drop,
                        "current_psi": latest_tr.pressure_psi,
                        "trust_factor": trust_info["trust_factor"],
                        "trust_status": trust_info["status"]
                    })

        # Calculate Sub-scores (Deterministic Exact Math)
        
        # 1. Geographic Correlation (/25 max)
        geo_score = 0.0
        if len(complaints) > 1:
            distances = []
            for i in range(len(complaints)):
                for j in range(i + 1, len(complaints)):
                    d = haversine_distance(complaints[i].lat, complaints[i].lng, complaints[j].lat, complaints[j].lng)
                    distances.append(d)
            avg_dist = sum(distances) / len(distances)
            geo_score = round(max(0.0, min(25.0, 25.0 * math.exp(-avg_dist / 600.0))), 1)
        elif len(complaints) == 1:
            geo_score = 10.0 # Baseline single complaint spatial weight

        # 2. Temporal Correlation (/20 max)
        temp_score = 0.0
        if len(complaints) > 1:
            timestamps = [c.created_at for c in complaints]
            span_minutes = (max(timestamps) - min(timestamps)).total_seconds() / 60.0
            temp_score = round(max(0.0, min(20.0, 20.0 * math.exp(-span_minutes / 90.0))), 1)
        elif len(complaints) == 1:
            temp_score = 8.0

        # 3. Symptom Correlation (/20 max)
        symptom_score = 0.0
        if len(complaints) > 0:
            symptoms = [c.symptom for c in complaints]
            most_common = max(set(symptoms), key=symptoms.count)
            matching_ratio = symptoms.count(most_common) / float(len(symptoms))
            symptom_score = round(20.0 * matching_ratio, 1)

        # 4. Telemetry Support (/20 max) with Data Trust Adjustment
        tel_score = 0.0
        telemetry_description = "No telemetry anomalies detected."
        if telemetry_anomalies:
            max_anomaly = max(telemetry_anomalies, key=lambda x: x["pressure_drop"])
            raw_tel_contrib = min(20.0, (max_anomaly["pressure_drop"] / 30.0) * 20.0)
            # Modulate telemetry by Data Trust Factor
            adjusted_tel_contrib = raw_tel_contrib * max_anomaly["trust_factor"]
            tel_score = round(adjusted_tel_contrib, 1)
            telemetry_description = f"Sensor {max_anomaly['sensor_name']} pressure drop {round(max_anomaly['pressure_drop'],1)} PSI (Data Trust: {max_anomaly['trust_status']}). Contributed {tel_score}/20 pts."

        # 5. Signal Volume (/15 max)
        vol_score = round(min(15.0, len(complaints) * 5.0), 1)

        # Calculate Exact Summed Total Evidence Score
        evidence_score = round(geo_score + temp_score + symptom_score + tel_score + vol_score, 1)

        # Overall Data Trust Score for Zone Sensors
        overall_trust_pct = round((sum(data_trust_scores) / len(data_trust_scores) * 100.0), 1) if data_trust_scores else 95.0

        evidences = [
            {"signal_type": "GEOGRAPHIC", "contribution_points": geo_score, "description": f"Spatial clustering of {len(complaints)} citizen reports within target radius."},
            {"signal_type": "TEMPORAL", "contribution_points": temp_score, "description": f"Complaints logged within tight temporal window."},
            {"signal_type": "SYMPTOM", "contribution_points": symptom_score, "description": f"Symptom alignment across citizen reports."},
            {"signal_type": "TELEMETRY", "contribution_points": tel_score, "description": telemetry_description},
            {"signal_type": "VOLUME", "contribution_points": vol_score, "description": f"Signal volume contribution ({len(complaints)} citizen reports)."}
        ]

        incident = None
        if evidence_score >= 40.0:
            incident_id = f"INC-{zone_id}"
            incident = db.query(Incident).filter(Incident.id == incident_id).first()
            
            if not incident:
                incident = Incident(
                    id=incident_id,
                    title=f"Suspected Water Anomaly - {zone.name}",
                    zone_id=zone_id,
                    status="AI_DETECTED",
                    evidence_score=evidence_score,
                    data_trust_score=overall_trust_pct,
                    lat=zone.center_lat,
                    lng=zone.center_lng
                )
                db.add(incident)
                db.commit()
                db.refresh(incident)
            else:
                incident.evidence_score = evidence_score
                incident.data_trust_score = overall_trust_pct
                incident.updated_at = datetime.datetime.now(datetime.UTC).replace(tzinfo=None)
                db.commit()

            # Replace Evidences in DB
            db.query(IncidentEvidence).filter(IncidentEvidence.incident_id == incident.id).delete()
            for ev in evidences:
                db_ev = IncidentEvidence(
                    incident_id=incident.id,
                    signal_type=ev["signal_type"],
                    contribution_points=ev["contribution_points"],
                    description=ev["description"]
                )
                db.add(db_ev)
            db.commit()

        return {
            "evidence_score": evidence_score,
            "data_trust_score": overall_trust_pct,
            "complaint_count": len(complaints),
            "evidences": evidences,
            "incident": incident
        }
