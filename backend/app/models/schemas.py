"""
Pydantic schemas — request/response contracts for the API layer.
Kept separate from SQLAlchemy models so the API shape can evolve independently of storage.
"""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field
from app.models.database import UrgencyLevel, AppointmentStatus


# ---------- Medical history ----------

class ChronicCondition(BaseModel):
    condition: str
    present: bool
    since: Optional[str] = None
    notes: Optional[str] = None


class MedicalHistoryIn(BaseModel):
    chronic_conditions: List[ChronicCondition] = Field(default_factory=list)
    past_surgeries: List[str] = Field(default_factory=list)
    allergies: List[str] = Field(default_factory=list)
    current_medications: List[str] = Field(default_factory=list)
    family_history_notes: Optional[str] = None


class MedicalHistoryOut(MedicalHistoryIn):
    id: int
    patient_id: int

    class Config:
        from_attributes = True


# ---------- Patient registration ----------

class InsuranceInfo(BaseModel):
    provider: Optional[str] = None
    policy_number: Optional[str] = None


class PatientRegisterIn(BaseModel):
    full_name: str
    date_of_birth: Optional[str] = None
    gender: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    insurance: Optional[InsuranceInfo] = None
    medical_history: Optional[MedicalHistoryIn] = None


class PatientOut(BaseModel):
    id: int
    full_name: str
    date_of_birth: Optional[str]
    gender: Optional[str]
    phone: Optional[str]
    email: Optional[str]
    insurance_provider: Optional[str]
    insurance_verified: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ---------- Intake submission ----------

class IntakeSubmissionIn(BaseModel):
    patient_id: int
    raw_text_input: Optional[str] = None
    raw_voice_transcript: Optional[str] = None
    input_mode: str = "text"  # text | voice | mixed
    reported_symptoms: List[str] = Field(default_factory=list)
    symptom_duration: Optional[str] = None
    symptom_severity_self_rated: Optional[int] = Field(default=None, ge=1, le=10)


class IntakeSubmissionOut(BaseModel):
    id: int
    patient_id: int
    raw_text_input: Optional[str]
    raw_voice_transcript: Optional[str]
    input_mode: str
    reported_symptoms: List[str]
    symptom_duration: Optional[str]
    symptom_severity_self_rated: Optional[int]
    created_at: datetime

    class Config:
        from_attributes = True


# ---------- Triage ----------

class TriageRequest(BaseModel):
    intake_submission_id: int


class TriageResultOut(BaseModel):
    id: int
    intake_submission_id: int
    agent_structured_summary: Optional[dict]
    urgency_level: UrgencyLevel
    urgency_score: int
    recommended_specialty: str
    rationale: str
    triggered_rules: List[str]
    requires_human_review: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ---------- Doctor / Appointment ----------

class DoctorOut(BaseModel):
    id: int
    full_name: str
    specialty: str
    accepts_emergency: bool

    class Config:
        from_attributes = True


class AppointmentSuggestionOut(BaseModel):
    doctor: DoctorOut
    suggested_time: Optional[datetime]
    reason: str


class AppointmentOut(BaseModel):
    id: int
    patient_id: int
    doctor_id: int
    scheduled_time: Optional[datetime]
    status: AppointmentStatus

    class Config:
        from_attributes = True


class DoctorCaseSummaryOut(BaseModel):
    """What the doctor actually sees — consolidated patient picture, not raw chat logs."""
    patient: PatientOut
    medical_history: Optional[MedicalHistoryOut]
    latest_intake: IntakeSubmissionOut
    triage: TriageResultOut
