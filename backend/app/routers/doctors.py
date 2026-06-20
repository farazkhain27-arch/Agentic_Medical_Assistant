from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.database import get_db
from app.models.database import Doctor, Appointment, IntakeSubmission, TriageRecord, Patient, MedicalHistory
from app.models.schemas import (
    DoctorOut, AppointmentOut, DoctorCaseSummaryOut,
)

router = APIRouter(prefix="/doctors", tags=["doctors"])


@router.get("", response_model=list[DoctorOut])
def list_doctors(specialty: str | None = None, db: Session = Depends(get_db)):
    query = db.query(Doctor)
    if specialty:
        query = query.filter(Doctor.specialty == specialty)
    return query.all()


@router.get("/{doctor_id}/queue", response_model=list[AppointmentOut])
def get_doctor_queue(doctor_id: int, db: Session = Depends(get_db)):
    """All upcoming (non-cancelled) appointments for a doctor, ordered by urgency-implied scheduled time."""
    doctor = db.query(Doctor).filter(Doctor.id == doctor_id).first()
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found")

    appointments = (
        db.query(Appointment)
        .filter(Appointment.doctor_id == doctor_id, Appointment.status != "cancelled")
        .order_by(Appointment.scheduled_time.asc())
        .all()
    )
    return appointments


@router.get("/case-summary/{appointment_id}", response_model=DoctorCaseSummaryOut)
def get_case_summary(appointment_id: int, db: Session = Depends(get_db)):
    """
    The consolidated view a doctor actually opens before seeing a patient:
    patient demographics, structured medical history, the latest intake
    submission, and the triage record with full rationale -- everything
    pre-digested so the doctor isn't reading a raw chat transcript.
    """
    appointment = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appointment:
        raise HTTPException(status_code=404, detail="Appointment not found")

    patient = db.query(Patient).filter(Patient.id == appointment.patient_id).first()
    history = db.query(MedicalHistory).filter(MedicalHistory.patient_id == appointment.patient_id).first()

    triage_record = None
    intake_submission = None
    if appointment.triage_record_id:
        triage_record = db.query(TriageRecord).filter(TriageRecord.id == appointment.triage_record_id).first()
        if triage_record:
            intake_submission = (
                db.query(IntakeSubmission)
                .filter(IntakeSubmission.id == triage_record.intake_submission_id)
                .first()
            )

    if not triage_record or not intake_submission:
        raise HTTPException(status_code=404, detail="No triage record linked to this appointment yet")

    return DoctorCaseSummaryOut(
        patient=patient,
        medical_history=history,
        latest_intake=intake_submission,
        triage=triage_record,
    )
