from pydantic import BaseModel, Field
from typing import List, Optional
import datetime

class ComplaintCreate(BaseModel):
    text: str = Field(..., max_length=500)
    lat: float
    lng: float
    zone_id: Optional[str] = "ZONE_A"

class ComplaintResponse(BaseModel):
    id: int
    original_text: str
    symptom: str
    scope: str
    time_clue: str
    lat: float
    lng: float
    zone_id: str
    is_simulated: bool
    created_at: datetime.datetime

    class Config:
        from_attributes = True

class IncidentVerifyRequest(BaseModel):
    operator_name: str = "Chief Operator"
    notes: Optional[str] = "Verified via signal fusion breakdown."

class IncidentAssignRequest(BaseModel):
    team_name: str = "Rapid Response Team Alpha"

class FieldUpdateRequest(BaseModel):
    actor: str = "Technician Dave"
    status_change: str # INVESTIGATING, CONFIRMED, NO_ISSUE_FOUND, RESOLVED
    notes: str

class ScenarioTriggerRequest(BaseModel):
    step: int # 1: Low pressure, 2: Slow flow, 3: Outage + Anomaly
    zone_id: Optional[str] = "ZONE_A"
