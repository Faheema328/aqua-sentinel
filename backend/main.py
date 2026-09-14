import datetime
from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List, Optional

from database import engine, Base, get_db
from models import Zone, Sensor, TelemetryReading, Complaint, Incident, IncidentEvidence, Assignment, FieldUpdate
from schemas import (
    ComplaintCreate, ComplaintResponse, IncidentVerifyRequest, 
    IncidentAssignRequest, FieldUpdateRequest, ScenarioTriggerRequest
)
from nlp_engine import NLPComplaintExtractor
from fusion_engine import IncidentFusionEngine
from trust_engine import calculate_sensor_data_trust
from simulator import TelemetrySimulator

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Aqua-Sentinel API",
    description="Explainable Urban Water Early-Warning & Response Intelligence Engine",
    version="1.0.0"
)

# Enable CORS for React Frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup_event():
    db = next(get_db())
    TelemetrySimulator.seed_initial_data(db)

@app.get("/api/v1/health")
def health_check():
    return {"status": "ONLINE", "system": "Aqua-Sentinel Intelligence Engine", "timestamp": datetime.datetime.utcnow()}

# --------------------------------------------------------------------------
# 1. CITIZEN COMPLAINT ENDPOINTS
# --------------------------------------------------------------------------

@app.post("/api/v1/complaints", response_model=ComplaintResponse)
def submit_complaint(payload: ComplaintCreate, db: Session = Depends(get_db)):
    """
    Submits citizen complaint.
    Runs NLP extraction for symptom, scope, and time clues.
    Stores original text and metadata. Triggers Incident Fusion evaluation.
    """
    nlp_result = NLPComplaintExtractor.extract(payload.text)
    
    zone_id = payload.zone_id or "ZONE_A"
    grid_id = f"GRID_{zone_id}_{round(payload.lat, 3)}_{round(payload.lng, 3)}"
    
    complaint = Complaint(
        original_text=payload.text,
        symptom=nlp_result["symptom"],
        scope=nlp_result["scope"],
        time_clue=nlp_result["time_clue"],
        lat=payload.lat,
        lng=payload.lng,
        zone_id=zone_id,
        grid_id=grid_id,
        is_simulated=False
    )
    db.add(complaint)
    db.commit()
    db.refresh(complaint)

    # Re-evaluate Incident Fusion for the zone
    IncidentFusionEngine.evaluate_zone_fusion(db, zone_id)
    
    return complaint

@app.get("/api/v1/complaints", response_model=List[ComplaintResponse])
def list_complaints(limit: int = 50, db: Session = Depends(get_db)):
    return db.query(Complaint).order_by(Complaint.created_at.desc()).limit(limit).all()

# --------------------------------------------------------------------------
# 2. AUTHORITY COMMAND CENTER ENDPOINTS (INCIDENTS)
# --------------------------------------------------------------------------

@app.get("/api/v1/incidents/active")
def get_active_incidents(db: Session = Depends(get_db)):
    incidents = db.query(Incident).filter(Incident.status != "RESOLVED").order_by(Incident.evidence_score.desc()).all()
    results = []
    for inc in incidents:
        evidences = db.query(IncidentEvidence).filter(IncidentEvidence.incident_id == inc.id).all()
        assignments = db.query(Assignment).filter(Assignment.incident_id == inc.id).order_by(Assignment.assigned_at.desc()).all()
        results.append({
            "id": inc.id,
            "title": inc.title,
            "zone_id": inc.zone_id,
            "status": inc.status,
            "evidence_score": inc.evidence_score,
            "data_trust_score": inc.data_trust_score,
            "lat": inc.lat,
            "lng": inc.lng,
            "created_at": inc.created_at,
            "updated_at": inc.updated_at,
            "evidences": [{"signal_type": e.signal_type, "contribution_points": e.contribution_points, "description": e.description} for e in evidences],
            "assignments": [{"id": a.id, "team_name": a.team_name, "status": a.status, "assigned_at": a.assigned_at} for a in assignments]
        })
    return results

@app.post("/api/v1/incidents/{incident_id}/verify")
def verify_incident(incident_id: str, payload: IncidentVerifyRequest, db: Session = Depends(get_db)):
    inc = db.query(Incident).filter(Incident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")
    
    inc.status = "VERIFIED"
    inc.updated_at = datetime.datetime.utcnow()
    db.commit()
    return {"status": "SUCCESS", "incident_id": inc.id, "new_status": inc.status, "verified_by": payload.operator_name}

@app.post("/api/v1/incidents/{incident_id}/assign")
def assign_incident(incident_id: str, payload: IncidentAssignRequest, db: Session = Depends(get_db)):
    inc = db.query(Incident).filter(Incident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")
    
    inc.status = "ASSIGNED"
    inc.updated_at = datetime.datetime.utcnow()
    
    assignment = Assignment(
        incident_id=inc.id,
        team_name=payload.team_name,
        status="ASSIGNED"
    )
    db.add(assignment)
    db.commit()
    db.refresh(assignment)

    # Initial update log
    update = FieldUpdate(
        assignment_id=assignment.id,
        actor="System Dispatcher",
        status_change="ASSIGNED",
        notes=f"Dispatched team {payload.team_name} to location ({inc.lat}, {inc.lng})."
    )
    db.add(update)
    db.commit()

    return {"status": "SUCCESS", "assignment_id": assignment.id, "incident_status": inc.status}

# --------------------------------------------------------------------------
# 3. FIELD RESPONDER ENDPOINTS
# --------------------------------------------------------------------------

@app.get("/api/v1/field/assignments")
def get_field_assignments(db: Session = Depends(get_db)):
    assignments = db.query(Assignment).order_by(Assignment.assigned_at.desc()).all()
    res = []
    for a in assignments:
        inc = db.query(Incident).filter(Incident.id == a.incident_id).first()
        updates = db.query(FieldUpdate).filter(FieldUpdate.assignment_id == a.id).order_by(FieldUpdate.created_at.desc()).all()
        res.append({
            "assignment_id": a.id,
            "incident_id": a.incident_id,
            "team_name": a.team_name,
            "status": a.status,
            "incident_title": inc.title if inc else "Unknown",
            "lat": inc.lat if inc else 0.0,
            "lng": inc.lng if inc else 0.0,
            "evidence_score": inc.evidence_score if inc else 0.0,
            "data_trust_score": inc.data_trust_score if inc else 0.0,
            "assigned_at": a.assigned_at,
            "updates": [{"actor": u.actor, "status_change": u.status_change, "notes": u.notes, "created_at": u.created_at} for u in updates]
        })
    return res

@app.post("/api/v1/field/updates")
def submit_field_update(payload: FieldUpdateRequest, assignment_id: int = Query(...), db: Session = Depends(get_db)):
    assignment = db.query(Assignment).filter(Assignment.id == assignment_id).first()
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")

    valid_statuses = ["INVESTIGATING", "CONFIRMED", "NO_ISSUE_FOUND", "RESOLVED"]
    if payload.status_change not in valid_statuses:
        raise HTTPException(status_code=400, detail=f"Invalid status transition. Allowed: {valid_statuses}")

    assignment.status = payload.status_change
    inc = db.query(Incident).filter(Incident.id == assignment.incident_id).first()
    if inc:
        inc.status = payload.status_change
        inc.updated_at = datetime.datetime.utcnow()

    update = FieldUpdate(
        assignment_id=assignment.id,
        actor=payload.actor,
        status_change=payload.status_change,
        notes=payload.notes
    )
    db.add(update)
    db.commit()

    return {"status": "SUCCESS", "assignment_id": assignment.id, "new_status": payload.status_change}

# --------------------------------------------------------------------------
# 4. TELEMETRY & DATA TRUST ENDPOINTS
# --------------------------------------------------------------------------

@app.get("/api/v1/sensors/live")
def get_live_sensors(db: Session = Depends(get_db)):
    # Trigger subtle background variation cycle
    TelemetrySimulator.run_normal_cycle(db)
    
    sensors = db.query(Sensor).all()
    results = []
    for s in sensors:
        latest = db.query(TelemetryReading).filter(
            TelemetryReading.sensor_id == s.id
        ).order_by(TelemetryReading.recorded_at.desc()).first()
        
        trust_info = calculate_sensor_data_trust(
            latest_reading_time=latest.recorded_at if latest else None,
            pressure_psi=latest.pressure_psi if latest else 0.0,
            flow_rate_lpm=latest.flow_rate_lpm if latest else 0.0,
            baseline_pressure=s.baseline_pressure
        ) if latest else {"score_pct": 0.0, "status": "OFFLINE"}

        results.append({
            "id": s.id,
            "name": s.name,
            "zone_id": s.zone_id,
            "lat": s.lat,
            "lng": s.lng,
            "baseline_pressure": s.baseline_pressure,
            "current_pressure": latest.pressure_psi if latest else None,
            "current_flow": latest.flow_rate_lpm if latest else None,
            "is_anomaly": latest.is_anomaly if latest else False,
            "recorded_at": latest.recorded_at if latest else None,
            "data_trust": trust_info
        })
    return results

# --------------------------------------------------------------------------
# 5. SCENARIO SIMULATOR & RESET ENDPOINTS
# --------------------------------------------------------------------------

@app.post("/api/v1/simulator/scenario/trigger")
def trigger_scenario(payload: ScenarioTriggerRequest, db: Session = Depends(get_db)):
    res = TelemetrySimulator.trigger_scenario_step(db, step=payload.step, zone_id=payload.zone_id or "ZONE_A")
    return res

@app.post("/api/v1/simulator/reset")
def reset_simulator(db: Session = Depends(get_db)):
    res = TelemetrySimulator.reset_demo_state(db)
    return res
