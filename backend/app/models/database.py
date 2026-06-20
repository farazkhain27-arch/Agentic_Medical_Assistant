"""
SQLAlchemy ORM models for the Agentic Medical Intake & Triage system.

Tables:
- patients            : demographic + insurance info
- medical_history      : structured history per patient (conditions, surgeries, allergies)
- intake_submissions   : raw patient-submitted intake (symptom text/voice transcript + structured form answers)
- triage_records       : output of the triage engine (urgency tier, recommended specialty, rationale)
- doctors              : doctor directory with specialty + availability
- appointments         : booked or suggested appointment slots linking patient -> doctor
"""

from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Boolean, Text, DateTime, ForeignKey, Float, JSON, Enum
)
from sqlalchemy.orm import relationship, declarative_base
import enum

Base = declarative_base()


class UrgencyLevel(str, enum.Enum):
    EMERGENCY = "emergency"       # ESI 1-2 equivalent — same day / immediate
    URGENT = "urgent"             # ESI 3 equivalent — within 24-48h
    SEMI_URGENT = "semi_urgent"   # ESI 4 equivalent — within a week
    ROUTINE = "routine"           # ESI 5 equivalent — standard scheduling


class AppointmentStatus(str, enum.Enum):
    SUGGESTED = "suggested"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    COMPLETED = "completed"


class Patient(Base):
    __tablename__ = "patients"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(200), nullable=False)
    date_of_birth = Column(String(10), nullable=True)  # YYYY-MM-DD
    gender = Column(String(20), nullable=True)
    phone = Column(String(30), nullable=True)
    email = Column(String(200), nullable=True)

    # Insurance
    insurance_provider = Column(String(200), nullable=True)
    insurance_policy_number = Column(String(100), nullable=True)
    insurance_verified = Column(Boolean, default=False)

    created_at = Column(DateTime, default=datetime.utcnow)

    medical_history = relationship("MedicalHistory", back_populates="patient", uselist=False)
    intake_submissions = relationship("IntakeSubmission", back_populates="patient")
    appointments = relationship("Appointment", back_populates="patient")


class MedicalHistory(Base):
    __tablename__ = "medical_history"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)

    # Running/chronic conditions table — stored as JSON list of {condition, status: yes/no, since}
    chronic_conditions = Column(JSON, default=list)
    # e.g. [{"condition": "Diabetes", "present": true, "since": "2019"}, {"condition": "Hypertension", "present": false}]

    past_surgeries = Column(JSON, default=list)
    allergies = Column(JSON, default=list)
    current_medications = Column(JSON, default=list)
    family_history_notes = Column(Text, nullable=True)

    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    patient = relationship("Patient", back_populates="medical_history")


class IntakeSubmission(Base):
    """One patient visit's worth of self-reported intake data, pre-triage."""
    __tablename__ = "intake_submissions"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)

    raw_text_input = Column(Text, nullable=True)        # typed symptom description
    raw_voice_transcript = Column(Text, nullable=True)  # transcribed voice input (if used)
    input_mode = Column(String(20), default="text")     # "text" | "voice" | "mixed"

    # Structured fields the patient explicitly filled in the form
    reported_symptoms = Column(JSON, default=list)      # ["chest pain", "shortness of breath"]
    symptom_duration = Column(String(100), nullable=True)
    symptom_severity_self_rated = Column(Integer, nullable=True)  # 1-10 scale, patient's own rating

    created_at = Column(DateTime, default=datetime.utcnow)

    patient = relationship("Patient", back_populates="intake_submissions")
    triage_record = relationship("TriageRecord", back_populates="intake_submission", uselist=False)


class TriageRecord(Base):
    """Output of the extraction agent + deterministic triage engine for one intake submission."""
    __tablename__ = "triage_records"

    id = Column(Integer, primary_key=True, index=True)
    intake_submission_id = Column(Integer, ForeignKey("intake_submissions.id"), nullable=False)

    # Agent output (LLM extraction — informational, not the final decision)
    agent_structured_summary = Column(JSON, nullable=True)
    # e.g. {"chief_complaint": "...", "duration": "...", "red_flags_noticed": [...], "history_flags": [...]}

    # Deterministic rules-engine output (THIS is the authoritative decision)
    urgency_level = Column(Enum(UrgencyLevel), nullable=False)
    urgency_score = Column(Integer, nullable=False)  # numeric score that produced the tier
    recommended_specialty = Column(String(100), nullable=False)
    rationale = Column(Text, nullable=False)          # human-readable explanation of why this tier/specialty
    triggered_rules = Column(JSON, default=list)      # list of rule IDs that fired, for auditability

    requires_human_review = Column(Boolean, default=False)  # flagged when agent and rules engine disagree significantly

    created_at = Column(DateTime, default=datetime.utcnow)

    intake_submission = relationship("IntakeSubmission", back_populates="triage_record")


class Doctor(Base):
    __tablename__ = "doctors"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(200), nullable=False)
    specialty = Column(String(100), nullable=False, index=True)
    accepts_emergency = Column(Boolean, default=False)
    max_daily_appointments = Column(Integer, default=20)

    appointments = relationship("Appointment", back_populates="doctor")


class Appointment(Base):
    __tablename__ = "appointments"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    doctor_id = Column(Integer, ForeignKey("doctors.id"), nullable=False)
    triage_record_id = Column(Integer, ForeignKey("triage_records.id"), nullable=True)

    scheduled_time = Column(DateTime, nullable=True)
    status = Column(Enum(AppointmentStatus), default=AppointmentStatus.SUGGESTED)

    created_at = Column(DateTime, default=datetime.utcnow)

    patient = relationship("Patient", back_populates="appointments")
    doctor = relationship("Doctor", back_populates="appointments")
