from pydantic import BaseModel, Field, ConfigDict, field_validator
from typing import List, Optional
import datetime

class ComplaintCreate(BaseModel):
    text: str = Field(..., min_length=1, max_length=500)
    lat: float
    lng: float
    zone_id: Optional[str] = "ZONE_A"

    @field_validator("text")
    @classmethod
    def text_must_not_be_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Complaint text cannot be empty or whitespace-only")
        return v.strip()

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

    model_config = ConfigDict(from_attributes=True)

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


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=100)
    password: str = Field(..., min_length=1, max_length=200)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    username: str
    role: str
    team_name: Optional[str] = None


class UserCreateRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=100)
    password: str = Field(..., min_length=8, max_length=200)
    role: str
    team_name: Optional[str] = None


class UserResponse(BaseModel):
    id: int
    username: str
    role: str
    team_name: Optional[str] = None
    is_active: bool

    model_config = ConfigDict(from_attributes=True)
