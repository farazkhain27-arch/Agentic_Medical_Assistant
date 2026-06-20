from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from datetime import datetime

from app.database import get_db
from app.models.database import TriageRecord, Doctor, IntakeSubmission
from app.models.schemas import AppointmentOut
from app.services.doctor_matching import create_appointment

router = APIRouter(prefix="/appointments", tags=["appointments"])


class ConfirmAppointmentIn(BaseModel):
    triage_record_id: int
    doctor_id: int
    scheduled_time: datetime


@router.post("/confirm", response_model=AppointmentOut, status_code=201)
def confirm_appointment(payload: ConfirmAppointmentIn, db: Session = Depends(get_db)):
    triage_record = db.query(TriageRecord).filter(TriageRecord.id == payload.triage_record_id).first()
    if not triage_record:
        raise HTTPException(status_code=404, detail="Triage record not found")

    doctor = db.query(Doctor).filter(Doctor.id == payload.doctor_id).first()
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found")

    intake = db.query(IntakeSubmission).filter(
        IntakeSubmission.id == triage_record.intake_submission_id
    ).first()

    appointment = create_appointment(
        db,
        patient_id=intake.patient_id,
        doctor_id=doctor.id,
        triage_record_id=triage_record.id,
        scheduled_time=payload.scheduled_time,
    )
    return appointment
