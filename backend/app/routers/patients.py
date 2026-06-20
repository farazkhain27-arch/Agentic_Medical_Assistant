from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.database import Patient, MedicalHistory
from app.models.schemas import PatientRegisterIn, PatientOut, MedicalHistoryOut

router = APIRouter(prefix="/patients", tags=["patients"])


@router.post("", response_model=PatientOut, status_code=201)
def register_patient(payload: PatientRegisterIn, db: Session = Depends(get_db)):
    """Patient self-registration before arriving at the hospital/clinic."""
    patient = Patient(
        full_name=payload.full_name,
        date_of_birth=payload.date_of_birth,
        gender=payload.gender,
        phone=payload.phone,
        email=payload.email,
        insurance_provider=payload.insurance.provider if payload.insurance else None,
        insurance_policy_number=payload.insurance.policy_number if payload.insurance else None,
        insurance_verified=False,
    )
    db.add(patient)
    db.commit()
    db.refresh(patient)

    if payload.medical_history:
        history = MedicalHistory(
            patient_id=patient.id,
            chronic_conditions=[c.model_dump() for c in payload.medical_history.chronic_conditions],
            past_surgeries=payload.medical_history.past_surgeries,
            allergies=payload.medical_history.allergies,
            current_medications=payload.medical_history.current_medications,
            family_history_notes=payload.medical_history.family_history_notes,
        )
        db.add(history)
        db.commit()

    return patient


@router.get("/{patient_id}", response_model=PatientOut)
def get_patient(patient_id: int, db: Session = Depends(get_db)):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    return patient


@router.get("/{patient_id}/history", response_model=MedicalHistoryOut)
def get_medical_history(patient_id: int, db: Session = Depends(get_db)):
    history = db.query(MedicalHistory).filter(MedicalHistory.patient_id == patient_id).first()
    if not history:
        raise HTTPException(status_code=404, detail="No medical history on file for this patient")
    return history


@router.put("/{patient_id}/insurance/verify", response_model=PatientOut)
def verify_insurance(patient_id: int, db: Session = Depends(get_db)):
    """Stub endpoint — in production this would call a real insurance verification API."""
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    patient.insurance_verified = True
    db.commit()
    db.refresh(patient)
    return patient
