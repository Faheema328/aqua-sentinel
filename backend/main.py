import os
import datetime
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List, Optional

from database import engine, Base, get_db
from models import Zone, Sensor, TelemetryReading, Complaint, Incident, IncidentEvidence, Assignment, FieldUpdate, User
from schemas import (
    ComplaintCreate, ComplaintResponse, IncidentVerifyRequest, 
    IncidentAssignRequest, FieldUpdateRequest, ScenarioTriggerRequest,
    LoginRequest, TokenResponse, UserCreateRequest, UserResponse
)
from auth import (
    hash_password, verify_password, create_access_token,
    get_current_user, require_roles, bootstrap_initial_authority, bootstrap_dev_field_team,
    get_jwt_secret, VALID_ROLES
)
from rate_limit import rate_limiter, get_client_ip
from nlp_engine import NLPComplaintExtractor
from fusion_engine import IncidentFusionEngine
from trust_engine import calculate_sensor_data_trust
from simulator import TelemetrySimulator

# Create database tables
Base.metadata.create_all(bind=engine)

@asynccontextmanager
async def lifespan(_app: FastAPI):
    get_jwt_secret()  # Fail fast in production if AQUA_JWT_SECRET is missing/weak
    db = next(get_db())
    TelemetrySimulator.seed_initial_data(db)
    bootstrap_initial_authority(db)
    bootstrap_dev_field_team(db)
    yield

_IS_PROD = os.environ.get("AQUA_ENV", "development").lower() == "production"

app = FastAPI(
    title="Aqua-Sentinel API",
    description="Explainable Urban Water Early-Warning & Response Intelligence Engine",
    version="1.0.0",
    lifespan=lifespan,
    docs_url=None if _IS_PROD else "/docs",
    redoc_url=None if _IS_PROD else "/redoc",
    openapi_url=None if _IS_PROD else "/openapi.json",
)

def get_allowed_origins() -> List[str]:
    raw = os.environ.get("ALLOWED_ORIGINS", "")
    if raw.strip():
        return [o.strip() for o in raw.split(",") if o.strip()]
    if os.environ.get("AQUA_ENV", "development").lower() == "production":
        return []
    return ["http://localhost:5173", "http://127.0.0.1:5173"]

# Enable CORS for configured React Frontend origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_allowed_origins(),
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

@app.get("/api/v1/health")
def health_check():
    return {"status": "ONLINE", "system": "Aqua-Sentinel Intelligence Engine", "timestamp": datetime.datetime.now(datetime.UTC)}


# --------------------------------------------------------------------------
# 0. AUTHENTICATION & USER PROVISIONING
# --------------------------------------------------------------------------

@app.post("/api/v1/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    rate_limiter.check(f"login:{get_client_ip(request)}", max_requests=10, window_seconds=60)
    user = db.query(User).filter(User.username == payload.username, User.is_active == True).first()  # noqa: E712
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    token = create_access_token(user)
    return {
        "access_token": token,
        "token_type": "bearer",
        "username": user.username,
        "role": user.role,
        "team_name": user.team_name,
    }


@app.get("/api/v1/auth/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@app.post("/api/v1/auth/users", response_model=UserResponse, status_code=201)
def create_user(
    payload: UserCreateRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("AUTHORITY")),
):
    rate_limiter.check(f"create_user:{admin.username}", max_requests=10, window_seconds=60)
    if payload.role not in VALID_ROLES:
        raise HTTPException(status_code=400, detail=f"Invalid role. Allowed: {sorted(VALID_ROLES)}")
    if payload.role == "FIELD_TEAM" and not payload.team_name:
        raise HTTPException(status_code=400, detail="FIELD_TEAM users must have a team_name")
    if db.query(User).filter(User.username == payload.username).first():
        raise HTTPException(status_code=409, detail="Username already exists")
    user = User(
        username=payload.username,
        password_hash=hash_password(payload.password),
        role=payload.role,
        team_name=payload.team_name,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

# --------------------------------------------------------------------------
# 1. CITIZEN COMPLAINT ENDPOINTS
# --------------------------------------------------------------------------

@app.post("/api/v1/complaints", response_model=ComplaintResponse)
def submit_complaint(payload: ComplaintCreate, request: Request, db: Session = Depends(get_db)):
    rate_limiter.check(f"complaints:{get_client_ip(request)}", max_requests=15, window_seconds=60)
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
def list_complaints(
    limit: int = 50,
    db: Session = Depends(get_db),
    _user: User = Depends(require_roles("AUTHORITY")),
):
    return db.query(Complaint).order_by(Complaint.created_at.desc()).limit(limit).all()

# --------------------------------------------------------------------------
# 2. AUTHORITY COMMAND CENTER ENDPOINTS (INCIDENTS)
# --------------------------------------------------------------------------

@app.get("/api/v1/incidents/active")
def get_active_incidents(
    db: Session = Depends(get_db),
    _user: User = Depends(require_roles("AUTHORITY", "FIELD_TEAM")),
):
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
def verify_incident(
    incident_id: str,
    payload: IncidentVerifyRequest,
    db: Session = Depends(get_db),
    _user: User = Depends(require_roles("AUTHORITY")),
):
    inc = db.query(Incident).filter(Incident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")
    
    inc.status = "VERIFIED"
    inc.updated_at = datetime.datetime.now(datetime.UTC).replace(tzinfo=None)
    db.commit()
    return {"status": "SUCCESS", "incident_id": inc.id, "new_status": inc.status, "verified_by": payload.operator_name}

@app.post("/api/v1/incidents/{incident_id}/assign")
def assign_incident(
    incident_id: str,
    payload: IncidentAssignRequest,
    db: Session = Depends(get_db),
    _user: User = Depends(require_roles("AUTHORITY")),
):
    inc = db.query(Incident).filter(Incident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")
    
    inc.status = "ASSIGNED"
    inc.updated_at = datetime.datetime.now(datetime.UTC).replace(tzinfo=None)
    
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
def get_field_assignments(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("AUTHORITY", "FIELD_TEAM")),
):
    query = db.query(Assignment)
    if current_user.role == "FIELD_TEAM":
        query = query.filter(Assignment.team_name == current_user.team_name)
    assignments = query.order_by(Assignment.assigned_at.desc()).all()
    if not assignments:
        return []

    incident_ids = {a.incident_id for a in assignments}
    incidents_by_id = {
        inc.id: inc
        for inc in db.query(Incident).filter(Incident.id.in_(incident_ids)).all()
    }

    assignment_ids = [a.id for a in assignments]
    updates_by_aid: dict[int, list] = {aid: [] for aid in assignment_ids}
    for u in (
        db.query(FieldUpdate)
        .filter(FieldUpdate.assignment_id.in_(assignment_ids))
        .order_by(FieldUpdate.created_at.desc())
        .all()
    ):
        updates_by_aid[u.assignment_id].append(u)

    res = []
    for a in assignments:
        inc = incidents_by_id.get(a.incident_id)
        updates = updates_by_aid.get(a.id, [])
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
def submit_field_update(
    payload: FieldUpdateRequest,
    assignment_id: int = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("AUTHORITY", "FIELD_TEAM")),
):
    assignment = db.query(Assignment).filter(Assignment.id == assignment_id).first()
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")
    if current_user.role == "FIELD_TEAM" and assignment.team_name != current_user.team_name:
        raise HTTPException(status_code=403, detail="Cannot update another team's assignment")

    valid_statuses = ["INVESTIGATING", "CONFIRMED", "NO_ISSUE_FOUND", "RESOLVED"]
    if payload.status_change not in valid_statuses:
        raise HTTPException(status_code=400, detail=f"Invalid status transition. Allowed: {valid_statuses}")

    assignment.status = payload.status_change
    inc = db.query(Incident).filter(Incident.id == assignment.incident_id).first()
    if inc:
        inc.status = payload.status_change
        inc.updated_at = datetime.datetime.now(datetime.UTC).replace(tzinfo=None)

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
def get_live_sensors(
    db: Session = Depends(get_db),
    _user: User = Depends(require_roles("AUTHORITY", "FIELD_TEAM")),
):
    # Trigger subtle background variation cycle
    TelemetrySimulator.run_normal_cycle(db)
    
    sensors = db.query(Sensor).all()
    sensor_ids = [s.id for s in sensors]
    latest_by_sensor: dict[str, TelemetryReading] = {}
    if sensor_ids:
        for reading in (
            db.query(TelemetryReading)
            .filter(TelemetryReading.sensor_id.in_(sensor_ids))
            .order_by(TelemetryReading.recorded_at.desc())
            .all()
        ):
            if reading.sensor_id not in latest_by_sensor:
                latest_by_sensor[reading.sensor_id] = reading

    results = []
    for s in sensors:
        latest = latest_by_sensor.get(s.id)
        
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
def trigger_scenario(
    payload: ScenarioTriggerRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("AUTHORITY")),
):
    rate_limiter.check(f"sim_trigger:{user.username}", max_requests=20, window_seconds=60)
    res = TelemetrySimulator.trigger_scenario_step(db, step=payload.step, zone_id=payload.zone_id or "ZONE_A")
    return res

@app.post("/api/v1/simulator/reset")
def reset_simulator(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("AUTHORITY")),
):
    rate_limiter.check(f"sim_reset:{user.username}", max_requests=10, window_seconds=60)
    res = TelemetrySimulator.reset_demo_state(db)
    return res
