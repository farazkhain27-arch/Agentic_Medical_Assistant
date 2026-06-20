from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.database import IntakeSubmission, Patient
from app.models.schemas import IntakeSubmissionIn, IntakeSubmissionOut

router = APIRouter(prefix="/intake", tags=["intake"])


@router.post("", response_model=IntakeSubmissionOut, status_code=201)
def submit_intake(payload: IntakeSubmissionIn, db: Session = Depends(get_db)):
    """
    Patient submits their current-visit symptom description (text and/or voice
    transcript) plus structured fields. This is stored as-is; structuring and
    triage happen in separate steps (see /triage router) so each stage is
    independently inspectable and testable.
    """
    patient = db.query(Patient).filter(Patient.id == payload.patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found. Register the patient first.")

    if not payload.raw_text_input and not payload.raw_voice_transcript and not payload.reported_symptoms:
        raise HTTPException(
            status_code=400,
            detail="Provide at least one of: text description, voice transcript, or selected symptoms.",
        )

    submission = IntakeSubmission(
        patient_id=payload.patient_id,
        raw_text_input=payload.raw_text_input,
        raw_voice_transcript=payload.raw_voice_transcript,
        input_mode=payload.input_mode,
        reported_symptoms=payload.reported_symptoms,
        symptom_duration=payload.symptom_duration,
        symptom_severity_self_rated=payload.symptom_severity_self_rated,
    )
    db.add(submission)
    db.commit()
    db.refresh(submission)
    return submission


@router.get("/{submission_id}", response_model=IntakeSubmissionOut)
def get_intake(submission_id: int, db: Session = Depends(get_db)):
    submission = db.query(IntakeSubmission).filter(IntakeSubmission.id == submission_id).first()
    if not submission:
        raise HTTPException(status_code=404, detail="Intake submission not found")
    return submission
