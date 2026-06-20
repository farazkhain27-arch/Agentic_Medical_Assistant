# Agentic Medical Intake & Triage System

A portfolio-grade, end-to-end prototype that lets patients self-register and describe
their symptoms before arriving at a clinic, then routes them to the correct doctor with
the correct urgency — saving time for both patient and doctor.

> **Status: demo / portfolio prototype.** Not certified for use with real patient data.
> See [Safety & compliance notes](#safety--compliance-notes) before using with real PHI.

## What it does

1. **Patient self-registration** — name, demographics, insurance, and a structured
   "running medical history" table (chronic conditions, Yes/No per condition).
2. **Symptom intake** — free text and/or voice input (Web Speech API) describing what's
   wrong, plus quick-select common symptoms and a self-rated severity slider.
3. **AI extraction agent** (LangGraph, single node) — turns messy patient language into
   a structured summary: chief complaint, normalized symptoms, possible red flags.
   **This agent never decides urgency or specialty** — see design note below.
4. **Deterministic triage engine** — plain, auditable Python rules (loosely modeled on
   the Emergency Severity Index used in real hospital triage) scores urgency and picks
   a specialty. Every decision traces back to specific rule IDs.
5. **Doctor matching + scheduling** — finds an available doctor in the right specialty,
   suggests an appointment time based on urgency, and lets the patient confirm it.
6. **Doctor dashboard** — a consolidated case summary (history, intake, triage rationale)
   so the doctor opens a pre-digested picture instead of a raw chat transcript.

## Why the AI agent doesn't make the triage decision

This is the most important design choice in the project, and worth understanding before
you read the code.

The LLM agent (`backend/app/agents/extraction_agent.py`) is scoped narrowly: it converts
unstructured patient input into structured fields. The actual urgency/specialty decision
is made by `backend/app/services/triage_engine.py` — plain Python, no LLM calls, fully
unit-tested, every rule traceable by ID.

This matters for two reasons:

- **Safety**: a hallucinated or miscalibrated LLM judgment must never silently determine
  how urgently a patient is seen.
- **Auditability**: a doctor, regulator, or hiring panel can ask "why was this case
  flagged urgent?" and get a specific, reproducible answer — not "the model said so."

If the LLM agent notices something the rules engine's symptom vocabulary didn't catch,
that disagreement is captured as `requires_human_review = true`, not silently used to
override the deterministic score.

## Architecture

```
Patient (browser)
   │
   ▼
React frontend  ──────────────►  FastAPI backend
 (intake form,                    │
  voice input,                    ├─ LangGraph extraction agent (LLM, structuring only)
  doctor dashboard)               ├─ Triage rules engine (deterministic, authoritative)
                                  ├─ Doctor matching / scheduling service
                                  └─ Postgres (patients, history, intake, triage, appointments)
```

See `docs/ARCHITECTURE.md` for the detailed data flow and `docs/Medical_Triage_System_Overview.docx`
for the full written architecture document (suitable for sharing with non-technical
stakeholders or including in a portfolio).

## Repository layout

```
medical-ai-triage/
├── backend/                 FastAPI + LangGraph + triage engine
│   ├── app/
│   │   ├── agents/          LangGraph extraction agent
│   │   ├── models/          SQLAlchemy models + Pydantic schemas
│   │   ├── routers/         API endpoints (patients, intake, triage, doctors, appointments)
│   │   ├── services/        Triage engine, doctor matching
│   │   ├── database.py
│   │   └── main.py
│   ├── tests/                Unit tests for the triage engine
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── frontend/                 React + Vite
│   ├── src/
│   │   ├── pages/             Intake flow, triage result, doctor dashboard, case summary
│   │   ├── components/        Step1/2/3 of the intake wizard
│   │   ├── hooks/              Voice input (Web Speech API)
│   │   └── api/                 API client
│   ├── Dockerfile
│   └── .env.example
├── deployment/
│   ├── ecs/                    ECS Fargate task + service definitions
│   ├── build_and_push.sh       Build images, push to ECR
│   └── create_rds.sh           Provision Postgres on RDS
├── docker-compose.yml         Local full-stack dev (backend + frontend + Postgres)
└── docs/
    ├── ARCHITECTURE.md
    ├── DEPLOYMENT.md
    └── Medical_Triage_System_Overview.docx
```

## Running locally

### Option A: Docker Compose (recommended, full stack)

```bash
cd medical-ai-triage
docker compose up --build
```

- Frontend: http://localhost:3000
- Backend API docs: http://localhost:8000/docs
- Postgres: localhost:5432

Set `ANTHROPIC_API_KEY` in your shell environment before running if you want the real
LLM extraction agent; otherwise the system automatically falls back to keyword-based
extraction so it remains fully runnable without an API key.

```bash
export ANTHROPIC_API_KEY=sk-ant-...
docker compose up --build
```

### Option B: Run backend and frontend separately (local dev, no Docker)

**Backend:**
```bash
cd backend
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env   # edit as needed; SQLite is used by default if DATABASE_URL is unset
uvicorn app.main:app --reload --port 8000
```

**Frontend:**
```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Visit http://localhost:5173 for the patient flow, and http://localhost:5173/doctor for
the doctor dashboard.

## Running tests

```bash
cd backend
pip install -r requirements.txt
pytest tests/ -v
```

The test suite focuses on `triage_engine.py` since it's the safety-critical decision
point. Any change to scoring logic should keep these passing, and new rules should add
new test cases.

## Deployment (AWS ECS Fargate)

See `docs/DEPLOYMENT.md` for the full step-by-step guide. Summary:

1. Provision RDS Postgres (`deployment/create_rds.sh`)
2. Store secrets (DB URL, Anthropic API key) in AWS Secrets Manager
3. Build and push Docker images to ECR (`deployment/build_and_push.sh`)
4. Register ECS task definitions (`deployment/ecs/*-task-definition.json`)
5. Create/update ECS services behind an Application Load Balancer
   (`deployment/ecs/service-definitions.json`)

## Safety & compliance notes

This is a portfolio/demo prototype, not a certified medical device or compliant
healthcare system. Before any real-world pilot:

- The symptom-to-urgency and symptom-to-specialty rule tables in `triage_engine.py`
  must be reviewed and signed off by a licensed clinician. They are illustrative,
  not validated medical logic.
- Real patient data is sensitive under HIPAA (US), PDPL (Saudi Arabia), and similar
  regimes elsewhere. This prototype has no encryption-at-rest, access-control, or
  audit-logging hardening beyond what's noted in `docs/DEPLOYMENT.md` — do not point
  it at real patient data without a proper compliance review.
- The voice input feature uses the browser's native Web Speech API; for production,
  consider a server-side transcription service with stronger privacy guarantees.

## Tech stack

- **Frontend**: React 18, Vite, React Router, Axios, Web Speech API
- **Backend**: FastAPI, SQLAlchemy, Pydantic
- **Agent**: LangGraph (single extraction node), Anthropic Claude API (with rule-based fallback)
- **Database**: PostgreSQL (RDS in production, SQLite for local dev)
- **Deployment**: Docker, AWS ECS Fargate, ECR, ALB, Secrets Manager
