"""
Agentic Medical Intake & Triage System — FastAPI entrypoint.

Run locally:
    uvicorn app.main:app --reload --port 8000

API docs available at /docs once running.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import os

from app.database import init_db, SessionLocal
from app.models.database import Doctor
from app.routers import patients, intake, triage, doctors, appointments


def seed_doctors_if_empty():
    """Seed a small demo doctor directory so the system is usable out of the box."""
    db = SessionLocal()
    try:
        if db.query(Doctor).count() > 0:
            return
        demo_doctors = [
            Doctor(full_name="Dr. Amal Al-Harbi", specialty="Cardiology", accepts_emergency=True),
            Doctor(full_name="Dr. Yousef Qasimi", specialty="Neurology / Emergency", accepts_emergency=True),
            Doctor(full_name="Dr. Sara Mansour", specialty="General Medicine", accepts_emergency=True),
            Doctor(full_name="Dr. Lina Fathi", specialty="Gastroenterology", accepts_emergency=False),
            Doctor(full_name="Dr. Omar Naqvi", specialty="Orthopedics", accepts_emergency=False),
            Doctor(full_name="Dr. Huda Zaman", specialty="ENT", accepts_emergency=False),
            Doctor(full_name="Dr. Imran Sheikh", specialty="Dermatology", accepts_emergency=False),
            Doctor(full_name="Dr. Noor Rahimi", specialty="Psychiatry", accepts_emergency=False),
        ]
        db.add_all(demo_doctors)
        db.commit()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    seed_doctors_if_empty()
    yield


app = FastAPI(
    title="Agentic Medical Intake & Triage System",
    description=(
        "Patient self-registration, AI-assisted symptom structuring, and "
        "deterministic, auditable triage routing to the correct doctor."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

allowed_origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:5173").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(patients.router)
app.include_router(intake.router)
app.include_router(triage.router)
app.include_router(doctors.router)
app.include_router(appointments.router)


@app.get("/health", tags=["meta"])
def health_check():
    return {"status": "ok"}


@app.get("/", tags=["meta"])
def root():
    return {
        "service": "Agentic Medical Intake & Triage System",
        "docs": "/docs",
        "health": "/health",
    }
