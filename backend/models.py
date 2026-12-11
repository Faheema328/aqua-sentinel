import datetime
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from database import Base

class Zone(Base):
    __tablename__ = "zones"
    
    id = Column(String(50), primary_key=True)
    name = Column(String(100), nullable=False)
    center_lat = Column(Float, nullable=False)
    center_lng = Column(Float, nullable=False)
    
    sensors = relationship("Sensor", back_populates="zone")
    complaints = relationship("Complaint", back_populates="zone")
    incidents = relationship("Incident", back_populates="zone")


class Sensor(Base):
    __tablename__ = "sensors"
    
    id = Column(String(50), primary_key=True)
    zone_id = Column(String(50), ForeignKey("zones.id"), nullable=False)
    name = Column(String(100), nullable=False)
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    status = Column(String(20), default="ACTIVE") # ACTIVE, FAULTY, OFFLINE
    baseline_pressure = Column(Float, default=60.0) # Normal PSI
    baseline_flow = Column(Float, default=120.0)    # Normal LPM
    
    zone = relationship("Zone", back_populates="sensors")
    telemetry = relationship("TelemetryReading", back_populates="sensor", order_by="desc(TelemetryReading.recorded_at)")


class TelemetryReading(Base):
    __tablename__ = "telemetry_readings"
    
    id = Column(Integer, primary_key=True, index=True)
    sensor_id = Column(String(50), ForeignKey("sensors.id"), nullable=False)
    pressure_psi = Column(Float, nullable=False)
    flow_rate_lpm = Column(Float, nullable=False)
    data_trust_score = Column(Float, nullable=False, default=1.0) # 0.0 - 1.0
    is_anomaly = Column(Boolean, default=False)
    recorded_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.UTC).replace(tzinfo=None))
    
    sensor = relationship("Sensor", back_populates="telemetry")


class Complaint(Base):
    __tablename__ = "complaints"
    
    id = Column(Integer, primary_key=True, index=True)
    original_text = Column(Text, nullable=False)
    symptom = Column(String(50), nullable=False) # NO_WATER, LOW_PRESSURE, CONTAMINATION, LEAK, UNKNOWN
    scope = Column(String(50), nullable=False)   # SINGLE_HOUSE, STREET, ENTIRE_AREA, UNKNOWN
    time_clue = Column(String(50), default="RECENT")
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    zone_id = Column(String(50), ForeignKey("zones.id"), nullable=False)
    grid_id = Column(String(50), nullable=False)
    is_simulated = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.UTC).replace(tzinfo=None))
    
    zone = relationship("Zone", back_populates="complaints")


class Incident(Base):
    __tablename__ = "incidents"
    
    id = Column(String(50), primary_key=True)
    title = Column(String(150), nullable=False)
    zone_id = Column(String(50), ForeignKey("zones.id"), nullable=False)
    status = Column(String(30), nullable=False, default="AI_DETECTED") 
    # Statuses: AI_DETECTED, VERIFIED, ASSIGNED, INVESTIGATING, CONFIRMED, NO_ISSUE_FOUND, RESOLVED
    evidence_score = Column(Float, nullable=False)
    data_trust_score = Column(Float, nullable=False)
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.UTC).replace(tzinfo=None))
    updated_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.UTC).replace(tzinfo=None))
    
    zone = relationship("Zone", back_populates="incidents")
    evidences = relationship("IncidentEvidence", back_populates="incident", cascade="all, delete-orphan")
    assignments = relationship("Assignment", back_populates="incident", cascade="all, delete-orphan")


class IncidentEvidence(Base):
    __tablename__ = "incident_evidence"
    
    id = Column(Integer, primary_key=True, index=True)
    incident_id = Column(String(50), ForeignKey("incidents.id"), nullable=False)
    signal_type = Column(String(50), nullable=False) # GEOGRAPHIC, TEMPORAL, SYMPTOM, TELEMETRY, VOLUME
    contribution_points = Column(Float, nullable=False)
    description = Column(Text, nullable=False)
    
    incident = relationship("Incident", back_populates="evidences")


class Assignment(Base):
    __tablename__ = "assignments"
    
    id = Column(Integer, primary_key=True, index=True)
    incident_id = Column(String(50), ForeignKey("incidents.id"), nullable=False)
    team_name = Column(String(100), nullable=False)
    status = Column(String(30), default="ASSIGNED")
    assigned_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.UTC).replace(tzinfo=None))
    
    incident = relationship("Incident", back_populates="assignments")
    updates = relationship("FieldUpdate", back_populates="assignment", cascade="all, delete-orphan")


class FieldUpdate(Base):
    __tablename__ = "field_updates"
    
    id = Column(Integer, primary_key=True, index=True)
    assignment_id = Column(Integer, ForeignKey("assignments.id"), nullable=False)
    actor = Column(String(100), nullable=False)
    status_change = Column(String(30), nullable=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.UTC).replace(tzinfo=None))
    
    assignment = relationship("Assignment", back_populates="updates")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(String, nullable=False)  # CITIZEN, AUTHORITY, FIELD_TEAM
    team_name = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.UTC).replace(tzinfo=None))
