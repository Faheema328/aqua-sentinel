import random
import datetime
from sqlalchemy.orm import Session
from models import Zone, Sensor, TelemetryReading, Complaint, Incident, IncidentEvidence, Assignment, FieldUpdate
from fusion_engine import IncidentFusionEngine
from trust_engine import calculate_sensor_data_trust

class TelemetrySimulator:
    """
    State-driven Telemetry Simulator Engine.
    Coordinates live pressure/flow updates with scenario triggers.
    Geographic Context: Dhaanish Chennai College of Engineering Corridor (Padappai / Vanchuvancherry / Tambaram, Chennai, Tamil Nadu).
    """

    @classmethod
    def seed_initial_data(cls, db: Session):
        """Seed municipal zones and telemetry sensors (Prototype Simulation Data) if empty."""
        if db.query(Zone).count() == 0:
            zones_data = [
                {"id": "ZONE_A", "name": "Padappai - Vanchuvancherry Corridor (Zone A)", "lat": 12.8794, "lng": 80.0526},
                {"id": "ZONE_B", "name": "Tambaram West Sector (Zone B)", "lat": 12.9229, "lng": 80.1174},
                {"id": "ZONE_C", "name": "Oragadam Industrial Water Belt (Zone C)", "lat": 12.8342, "lng": 79.9482}
            ]
            for z in zones_data:
                db.add(Zone(id=z["id"], name=z["name"], center_lat=z["lat"], center_lng=z["lng"]))
            db.commit()

        if db.query(Sensor).count() == 0:
            sensors_data = [
                {"id": "SEN-101", "zone_id": "ZONE_A", "name": "Main Feeder Sensor 101 (Padappai Grid - Prototype Simulation)", "lat": 12.8805, "lng": 80.0535, "baseline_p": 62.0},
                {"id": "SEN-102", "zone_id": "ZONE_A", "name": "Vanchuvancherry Junction Sensor 102 (Prototype Simulation)", "lat": 12.8780, "lng": 80.0510, "baseline_p": 60.0},
                {"id": "SEN-201", "zone_id": "ZONE_B", "name": "Tambaram Reservoir Feed Sensor 201 (Prototype Simulation)", "lat": 12.9240, "lng": 80.1185, "baseline_p": 65.0},
                {"id": "SEN-301", "zone_id": "ZONE_C", "name": "Oragadam Distribution Sensor 301 (Prototype Simulation)", "lat": 12.8350, "lng": 79.9490, "baseline_p": 58.0}
            ]
            for s in sensors_data:
                db.add(Sensor(
                    id=s["id"],
                    zone_id=s["zone_id"],
                    name=s["name"],
                    lat=s["lat"],
                    lng=s["lng"],
                    baseline_pressure=s["baseline_p"],
                    status="ACTIVE"
                ))
            db.commit()

            # Initial readings
            for s in db.query(Sensor).all():
                reading = TelemetryReading(
                    sensor_id=s.id,
                    pressure_psi=s.baseline_pressure,
                    flow_rate_lpm=120.0,
                    data_trust_score=0.98,
                    is_anomaly=False
                )
                db.add(reading)
            db.commit()

    @classmethod
    def run_normal_cycle(cls, db: Session):
        """Generates realistic normal variations for active sensors."""
        sensors = db.query(Sensor).all()
        for sensor in sensors:
            latest = db.query(TelemetryReading).filter(
                TelemetryReading.sensor_id == sensor.id
            ).order_by(TelemetryReading.recorded_at.desc()).first()
            
            if latest and latest.is_anomaly and (datetime.datetime.now(datetime.UTC).replace(tzinfo=None) - latest.recorded_at).total_seconds() < 600:
                target_p = latest.pressure_psi + random.uniform(-0.5, 0.5)
                is_anom = True
            else:
                target_p = sensor.baseline_pressure + random.uniform(-1.5, 1.5)
                is_anom = False
                
            flow = 120.0 + random.uniform(-5.0, 5.0)
            
            trust_info = calculate_sensor_data_trust(
                latest_reading_time=datetime.datetime.now(datetime.UTC).replace(tzinfo=None),
                pressure_psi=target_p,
                flow_rate_lpm=flow,
                baseline_pressure=sensor.baseline_pressure
            )

            reading = TelemetryReading(
                sensor_id=sensor.id,
                pressure_psi=round(target_p, 1),
                flow_rate_lpm=round(flow, 1),
                data_trust_score=trust_info["trust_factor"],
                is_anomaly=is_anom,
                recorded_at=datetime.datetime.now(datetime.UTC).replace(tzinfo=None)
            )
            db.add(reading)
        db.commit()

    @classmethod
    def trigger_scenario_step(cls, db: Session, step: int, zone_id: str = "ZONE_A") -> dict:
        """
        Executes a step in the PROTOTYPE DEMO SCENARIO.
        Step 1: Low pressure complaint near Dhaanish Engineering Road
        Step 2: Slow-flow complaint near Vanchuvancherry Junction
        Step 3: Complete water outage complaint + Sensor Anomaly (18 PSI) -> Trigger Incident Fusion Engine
        """
        zone = db.query(Zone).filter(Zone.id == zone_id).first()
        if not zone:
            return {"error": "Zone not found"}

        now = datetime.datetime.now(datetime.UTC).replace(tzinfo=None)

        if step == 1:
            complaint = Complaint(
                original_text="Water pressure is very low near Dhaanish College Road since this morning. Taps are barely trickling.",
                symptom="LOW_PRESSURE",
                scope="STREET",
                time_clue="SINCE_MORNING",
                lat=zone.center_lat + 0.0010,
                lng=zone.center_lng + 0.0010,
                zone_id=zone_id,
                grid_id=f"GRID_{zone_id}_1",
                is_simulated=True,
                created_at=now - datetime.timedelta(minutes=4)
            )
            db.add(complaint)
            
            sensor = db.query(Sensor).filter(Sensor.zone_id == zone_id).first()
            if sensor:
                db.add(TelemetryReading(
                    sensor_id=sensor.id,
                    pressure_psi=52.0,
                    flow_rate_lpm=105.0,
                    data_trust_score=0.95,
                    is_anomaly=False,
                    recorded_at=now - datetime.timedelta(minutes=4)
                ))
            db.commit()

        elif step == 2:
            complaint = Complaint(
                original_text="Slow water flow in taps near Vanchuvancherry junction. It takes 15 minutes to fill a bucket.",
                symptom="LOW_PRESSURE",
                scope="STREET",
                time_clue="RECENT",
                lat=zone.center_lat + 0.0002,
                lng=zone.center_lng + 0.0001,
                zone_id=zone_id,
                grid_id=f"GRID_{zone_id}_1",
                is_simulated=True,
                created_at=now - datetime.timedelta(minutes=2)
            )
            db.add(complaint)
            
            sensor = db.query(Sensor).filter(Sensor.zone_id == zone_id).first()
            if sensor:
                db.add(TelemetryReading(
                    sensor_id=sensor.id,
                    pressure_psi=38.0,
                    flow_rate_lpm=80.0,
                    data_trust_score=0.92,
                    is_anomaly=True,
                    recorded_at=now - datetime.timedelta(minutes=2)
                ))
            db.commit()

        elif step == 3:
            # Re-anchor timestamps of previous simulated complaints in zone to preserve deterministic 4-minute span
            sim_complaints = db.query(Complaint).filter(
                Complaint.zone_id == zone_id,
                Complaint.is_simulated == True
            ).order_by(Complaint.id.asc()).all()

            if len(sim_complaints) >= 1:
                sim_complaints[0].created_at = now - datetime.timedelta(minutes=4)
            if len(sim_complaints) >= 2:
                sim_complaints[1].created_at = now - datetime.timedelta(minutes=2)

            complaint = Complaint(
                original_text="Severe water pressure collapse across Padappai main street! Taps are completely dry!",
                symptom="LOW_PRESSURE",
                scope="ENTIRE_STREET",
                time_clue="SINCE_AFTERNOON",
                lat=zone.center_lat - 0.0008,
                lng=zone.center_lng - 0.0007,
                zone_id=zone_id,
                grid_id=f"GRID_{zone_id}_1",
                is_simulated=True,
                created_at=now
            )
            db.add(complaint)
            
            sensor = db.query(Sensor).filter(Sensor.zone_id == zone_id).first()
            if sensor:
                db.add(TelemetryReading(
                    sensor_id=sensor.id,
                    pressure_psi=18.0,
                    flow_rate_lpm=35.0,
                    data_trust_score=0.96,
                    is_anomaly=True,
                    recorded_at=now
                ))
            db.commit()

        # Run Incident Fusion Evaluation
        fusion_result = IncidentFusionEngine.evaluate_zone_fusion(db, zone_id)
        return {
            "step": step,
            "message": f"Scenario step {step} executed successfully for zone {zone_id}.",
            "fusion_result": fusion_result
        }

    @classmethod
    def reset_demo_state(cls, db: Session):
        """Flushes simulated complaints and incidents, returning the demo to T=0 clean state."""
        db.query(FieldUpdate).delete()
        db.query(Assignment).delete()
        db.query(IncidentEvidence).delete()
        db.query(Incident).delete()
        db.query(Complaint).delete()
        db.query(TelemetryReading).delete()
        db.commit()

        # Re-seed baseline sensors
        sensors = db.query(Sensor).all()
        for s in sensors:
            db.add(TelemetryReading(
                sensor_id=s.id,
                pressure_psi=s.baseline_pressure,
                flow_rate_lpm=120.0,
                data_trust_score=0.98,
                is_anomaly=False
            ))
        db.commit()
        return {"status": "SUCCESS", "message": "Demo state reset to clean baseline T=0."}
