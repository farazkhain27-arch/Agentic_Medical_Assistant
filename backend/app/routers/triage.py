from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.database import IntakeSubmission, TriageRecord, MedicalHistory
from app.models.schemas import TriageRequest, TriageResultOut, AppointmentSuggestionOut
from app.agents.extraction_agent import run_extraction_agent
from app.services.triage_engine import score_urgency
from app.services.doctor_matching import suggest_appointment

router = APIRouter(prefix="/triage", tags=["triage"])


@router.post("/run", response_model=TriageResultOut, status_code=201)
def run_triage(payload: TriageRequest, db: Session = Depends(get_db)):
    """
    Full triage pipeline for one intake submission:

      1. LLM extraction agent structures the patient's free text / voice transcript
         (chief complaint, normalized symptoms, possible red flags).
      2. Combine agent-normalized symptoms with patient's explicitly selected symptoms.
      3. Deterministic rules engine scores urgency + recommends specialty.
         This step, not the LLM, makes the actual decision.
      4. Result is persisted with full rationale + triggered rule IDs for auditability.
    """
    submission = db.query(IntakeSubmission).filter(IntakeSubmission.id == payload.intake_submission_id).first()
    if not submission:
        raise HTTPException(status_code=404, detail="Intake submission not found")

    # Step 1: LLM extraction (structuring only)
    agent_summary = run_extraction_agent(
        raw_text=submission.raw_text_input,
        raw_voice_transcript=submission.raw_voice_transcript,
    )

    # Step 2: merge symptom sources (explicit form selections + agent-normalized text symptoms)
    combined_symptoms = list({
        *(submission.reported_symptoms or []),
        *(agent_summary.get("normalized_symptoms") or []),
    })

    # Step 3: deterministic scoring (the authoritative decision)
    history = db.query(MedicalHistory).filter(
        MedicalHistory.patient_id == submission.patient_id
    ).first()
    chronic_conditions = history.chronic_conditions if history else []

    result = score_urgency(
        symptoms=combined_symptoms,
        chronic_conditions=chronic_conditions,
        self_rated_severity=submission.symptom_severity_self_rated,
        duration=submission.symptom_duration or agent_summary.get("duration_text"),
    )

    # If the agent noticed red flags that the keyword-based engine didn't already
    # account for, don't silently upgrade urgency -- flag for human review instead.
    requires_review = result.requires_human_review
    if agent_summary.get("possible_red_flags") and not requires_review:
        requires_review = True
        result.triggered_rules.append("R2_agent_noted_unmodeled_red_flag")

    record = TriageRecord(
        intake_submission_id=submission.id,
        agent_structured_summary=agent_summary,
        urgency_level=result.urgency_level,
        urgency_score=result.urgency_score,
        recommended_specialty=result.recommended_specialty,
        rationale=result.rationale,
        triggered_rules=result.triggered_rules,
        requires_human_review=requires_review,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@router.get("/{triage_record_id}", response_model=TriageResultOut)
def get_triage_record(triage_record_id: int, db: Session = Depends(get_db)):
    record = db.query(TriageRecord).filter(TriageRecord.id == triage_record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Triage record not found")
    return record


@router.get("/{triage_record_id}/suggest-appointment", response_model=AppointmentSuggestionOut)
def get_appointment_suggestion(triage_record_id: int, db: Session = Depends(get_db)):
    record = db.query(TriageRecord).filter(TriageRecord.id == triage_record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Triage record not found")

    suggestion = suggest_appointment(db, record.recommended_specialty, record.urgency_level)
    return suggestion
