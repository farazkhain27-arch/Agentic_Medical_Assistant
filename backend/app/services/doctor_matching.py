"""
Doctor matching + scheduling service.

Given a triage result (specialty + urgency), finds a suitable doctor and
suggests an appointment time. Slot-finding logic here is intentionally simple
(round-robin / first-available within daily cap) — swap in a real scheduling
system or calendar integration (e.g. Google Calendar API, hospital EHR) for
production use.
"""

from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.database import Doctor, Appointment, AppointmentStatus, UrgencyLevel


def _urgency_to_lead_time(urgency: UrgencyLevel) -> timedelta:
    """How soon the appointment should be, based on urgency tier."""
    return {
        UrgencyLevel.EMERGENCY: timedelta(minutes=0),     # immediate / walk-in
        UrgencyLevel.URGENT: timedelta(hours=24),
        UrgencyLevel.SEMI_URGENT: timedelta(days=5),
        UrgencyLevel.ROUTINE: timedelta(days=10),
    }[urgency]


def find_doctor_for_specialty(
    db: Session, specialty: str, urgency: UrgencyLevel
) -> Optional[Doctor]:
    query = db.query(Doctor).filter(Doctor.specialty == specialty)

    if urgency == UrgencyLevel.EMERGENCY:
        emergency_capable = query.filter(Doctor.accepts_emergency == True).first()  # noqa: E712
        if emergency_capable:
            return emergency_capable
        # fall through to any doctor in specialty if none explicitly marked emergency-capable

    # Pick the doctor in this specialty with the fewest currently scheduled
    # (non-cancelled) appointments today -- simple load balancing.
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start + timedelta(days=1)

    doctors = query.all()
    if not doctors:
        return None

    def load(doc: Doctor) -> int:
        return (
            db.query(func.count(Appointment.id))
            .filter(
                Appointment.doctor_id == doc.id,
                Appointment.scheduled_time >= today_start,
                Appointment.scheduled_time < today_end,
                Appointment.status != AppointmentStatus.CANCELLED,
            )
            .scalar()
            or 0
        )

    return min(doctors, key=load)


def suggest_appointment(
    db: Session, specialty: str, urgency: UrgencyLevel
) -> dict:
    doctor = find_doctor_for_specialty(db, specialty, urgency)
    if doctor is None:
        return {
            "doctor": None,
            "suggested_time": None,
            "reason": f"No doctor currently registered under specialty '{specialty}'. "
                      f"Escalate to General Medicine or on-call staff.",
        }

    lead_time = _urgency_to_lead_time(urgency)
    suggested_time = datetime.utcnow() + lead_time

    reason = (
        f"Matched to {doctor.full_name} ({doctor.specialty}) based on triage urgency "
        f"'{urgency.value}'. Suggested within {lead_time}."
    )
    return {"doctor": doctor, "suggested_time": suggested_time, "reason": reason}


def create_appointment(
    db: Session, patient_id: int, doctor_id: int, triage_record_id: int, scheduled_time: datetime
) -> Appointment:
    appt = Appointment(
        patient_id=patient_id,
        doctor_id=doctor_id,
        triage_record_id=triage_record_id,
        scheduled_time=scheduled_time,
        status=AppointmentStatus.SUGGESTED,
    )
    db.add(appt)
    db.commit()
    db.refresh(appt)
    return appt
