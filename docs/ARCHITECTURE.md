# Architecture

## Data flow, end to end

1. **Registration** (`POST /patients`) — patient submits demographics, insurance info,
   and structured medical history (chronic conditions as a Yes/No table, allergies,
   medications). Stored in `patients` and `medical_history` tables.

2. **Intake submission** (`POST /intake`) — patient describes their current visit's
   symptoms via free text and/or voice transcript, plus quick-select symptom chips,
   duration, and a self-rated severity (1-10). Stored as-is in `intake_submissions` —
   no interpretation happens at this stage, so the raw input is always available for
   audit or reprocessing.

3. **Triage run** (`POST /triage/run`) — orchestrates three steps:

   a. **Extraction agent** (`app/agents/extraction_agent.py`) — a single-node LangGraph
      graph. Takes the raw text/voice transcript and asks Claude to produce structured
      JSON: chief complaint, symptoms normalized against a controlled vocabulary,
      duration, possible red flags, and a note for the doctor. If no API key is
      configured, or the LLM call fails, falls back to simple keyword matching so the
      system stays runnable end-to-end without external dependencies.

   b. **Symptom merge** — the API layer merges the patient's explicitly selected
      symptom chips with the agent's normalized symptoms, so the rules engine sees
      the union of both signal sources.

   c. **Triage rules engine** (`app/services/triage_engine.py`) — pure, deterministic
      Python. Scores urgency 0-100 using rules modeled loosely on the Emergency
      Severity Index (ESI):
      - Emergency symptom *combinations* (e.g. chest pain + shortness of breath)
      - Hard single emergency symptoms (e.g. loss of consciousness)
      - Urgent / semi-urgent symptom lists
      - Chronic-condition escalation (e.g. diabetes + high fever scores higher than
        high fever alone)
      - Acute-onset language ("sudden", "today") nudges score up
      - Patient self-rated severity is a *capped, soft* signal — it cannot alone push
        a symptom-less case to emergency (this is deliberately tested, see
        `test_high_self_rated_severity_alone_does_not_cause_emergency`)

      The score maps to a tier (emergency/urgent/semi_urgent/routine), and a separate
      specialty-routing table maps symptom clusters to a specialty (e.g. chest pain +
      palpitations → Cardiology). Every rule that fires is recorded by ID in
      `triggered_rules`, and a human-readable `rationale` string is always generated.

      Cases are flagged `requires_human_review` when: the tier is emergency (always
      double-checked by a clinician), the score is borderline between tiers, or the
      LLM agent noticed a possible red flag that isn't in the rules engine's keyword
      vocabulary — in which case the rules engine's score is *not* silently overridden.

4. **Doctor matching** (`GET /triage/{id}/suggest-appointment`) — looks up doctors by
   the recommended specialty, prefers emergency-capable doctors for emergency-tier
   cases, and load-balances across doctors by today's appointment count. Suggests a
   time offset from now based on urgency (immediate for emergency, up to ~10 days for
   routine).

5. **Confirmation** (`POST /appointments/confirm`) — patient confirms the suggested
   slot, creating a row in `appointments` linked to the triage record.

6. **Doctor dashboard** (`GET /doctors/{id}/queue`, `GET /doctors/case-summary/{appointment_id}`) —
   the doctor sees their queue and, per case, a consolidated summary: patient
   demographics, medical history, the triage rationale and triggered rules, and the
   agent's structured chief complaint — not a raw transcript.

## Why this design is safe-ish by construction

The single most important property of this system is the **separation between the
LLM's role (structuring unstructured input) and the decision layer (deterministic
rules)**. This means:

- You can unit test the actual safety-critical logic without mocking an LLM.
- You can explain any triage outcome to a clinician or auditor without reference to
  model internals.
- A bad LLM day (hallucination, wrong extraction) degrades gracefully — it might
  cause the rules engine to be a little less informed (missing a symptom it didn't
  extract), but it can never invent an urgency level out of thin air.

## Where this would need to mature for a real pilot

- Replace the keyword-based specialty/urgency tables with clinician-reviewed and
  ideally clinically validated logic (or a licensed triage protocol implementation).
- Add authentication/authorization (patient portal login, doctor SSO) — this prototype
  has none.
- Add audit logging of every triage decision with immutable storage, for compliance.
- Replace browser Web Speech API with a server-side transcription pipeline with
  proper data handling guarantees.
- Add encryption at rest for PHI fields, and a formal data retention/deletion policy.
- Real calendar/EHR integration instead of the simple in-memory slot suggestion logic.
