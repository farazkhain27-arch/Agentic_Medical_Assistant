"""
Deterministic triage rules engine.

DESIGN PRINCIPLE (important — read before modifying):
The LLM agent (see app/agents/extraction_agent.py) is ONLY used to turn messy
patient input (free text / voice transcript) into a structured summary. It never
makes the urgency or specialty decision directly. This module — plain, auditable
Python — makes the actual decision, loosely modeled on the Emergency Severity
Index (ESI) used in real triage protocols.

This separation matters for two reasons:
1. Safety: a hallucinated or miscalibrated LLM judgment must never silently
   determine how urgently a patient is seen.
2. Auditability: every decision here can be traced to a specific rule ID,
   which can be reviewed, tested, and explained to a doctor or regulator.

If the LLM agent flags something the rules engine's keyword set missed, that
disagreement is captured via `requires_human_review`, not silently overridden.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any
from app.models.database import UrgencyLevel


# ---------- Red-flag symptom sets (loosely modeled on ESI/Manchester Triage logic) ----------
# These are intentionally simple keyword/structured-flag checks, NOT medical advice or
# a diagnostic system. A real deployment must have this table reviewed and signed off
# by a licensed clinician before use with real patients.

EMERGENCY_SYMPTOM_COMBOS = [
    {"chest pain", "shortness of breath"},
    {"chest pain", "sweating"},
    {"facial drooping"},
    {"slurred speech"},
    {"sudden weakness one side"},
    {"severe bleeding"},
    {"loss of consciousness"},
    {"difficulty breathing"},
    {"severe allergic reaction"},
]

URGENT_SYMPTOMS = {
    "high fever", "persistent vomiting", "severe abdominal pain",
    "moderate bleeding", "broken bone suspected", "severe headache",
    "dehydration", "chest pain",
}

SEMI_URGENT_SYMPTOMS = {
    "moderate fever", "persistent cough", "mild abdominal pain",
    "skin rash", "ear pain", "sore throat", "back pain",
}

# Specialty routing table — symptom cluster -> specialty.
# Order matters: more specific clusters should be checked before general ones.
SPECIALTY_ROUTING: List[tuple] = [
    ({"chest pain", "shortness of breath", "palpitations"}, "Cardiology"),
    ({"facial drooping", "slurred speech", "sudden weakness one side"}, "Neurology / Emergency"),
    ({"severe abdominal pain", "mild abdominal pain", "persistent vomiting"}, "Gastroenterology"),
    ({"skin rash", "itching", "hives"}, "Dermatology"),
    ({"joint pain", "back pain", "broken bone suspected"}, "Orthopedics"),
    ({"ear pain", "sore throat", "sinus pain"}, "ENT"),
    ({"high fever", "moderate fever", "persistent cough"}, "General Medicine"),
    ({"anxiety", "low mood", "panic attacks"}, "Psychiatry"),
]

DEFAULT_SPECIALTY = "General Medicine"

# Chronic conditions that escalate urgency when combined with relevant symptoms
HIGH_RISK_CHRONIC_CONDITIONS = {"diabetes", "hypertension", "heart disease", "asthma", "copd"}


@dataclass
class TriageResult:
    urgency_level: UrgencyLevel
    urgency_score: int
    recommended_specialty: str
    rationale: str
    triggered_rules: List[str] = field(default_factory=list)
    requires_human_review: bool = False


def _normalize(symptoms: List[str]) -> set:
    return {s.strip().lower() for s in symptoms if s and s.strip()}


def _has_any_combo(symptom_set: set, combos: List[set]) -> List[set]:
    """Returns the combos that are fully satisfied by symptom_set."""
    return [combo for combo in combos if combo.issubset(symptom_set)]


def score_urgency(
    symptoms: List[str],
    chronic_conditions: List[Dict[str, Any]],
    self_rated_severity: int | None,
    duration: str | None,
) -> TriageResult:
    """
    Core scoring function. Pure, deterministic, no LLM calls.

    Score bands (0-100):
      80-100 -> EMERGENCY
      55-79  -> URGENT
      30-54  -> SEMI_URGENT
      0-29   -> ROUTINE
    """
    symptom_set = _normalize(symptoms)
    triggered: List[str] = []
    score = 0
    rationale_parts: List[str] = []

    # Rule E1: emergency symptom combinations
    matched_combos = _has_any_combo(symptom_set, EMERGENCY_SYMPTOM_COMBOS)
    if matched_combos:
        score += 70
        triggered.append("E1_emergency_combo")
        rationale_parts.append(
            f"Emergency-pattern symptom combination detected: {', '.join('+'.join(c) for c in matched_combos)}."
        )

    # Rule E2: single hard emergency symptom (e.g. loss of consciousness alone)
    hard_emergency_singles = {"loss of consciousness", "severe bleeding", "difficulty breathing",
                              "severe allergic reaction", "facial drooping", "slurred speech"}
    single_hits = symptom_set & hard_emergency_singles
    if single_hits:
        score += 60
        triggered.append("E2_hard_emergency_symptom")
        rationale_parts.append(f"Critical symptom present: {', '.join(single_hits)}.")

    # Rule U1: urgent symptom list
    urgent_hits = symptom_set & URGENT_SYMPTOMS
    if urgent_hits:
        score += 30
        triggered.append("U1_urgent_symptom")
        rationale_parts.append(f"Urgent-tier symptom(s) present: {', '.join(urgent_hits)}.")

    # Rule S1: semi-urgent symptom list
    semi_hits = symptom_set & SEMI_URGENT_SYMPTOMS
    if semi_hits and not urgent_hits and not matched_combos and not single_hits:
        score += 15
        triggered.append("S1_semi_urgent_symptom")
        rationale_parts.append(f"Semi-urgent symptom(s) present: {', '.join(semi_hits)}.")

    # Rule C1: chronic condition escalation — risk multiplier when patient has
    # a relevant high-risk chronic condition AND a related acute symptom
    present_conditions = {
        c.get("condition", "").strip().lower()
        for c in chronic_conditions
        if c.get("present")
    }
    risky_conditions = present_conditions & HIGH_RISK_CHRONIC_CONDITIONS
    if risky_conditions and (urgent_hits or matched_combos or single_hits):
        score += 15
        triggered.append("C1_chronic_condition_escalation")
        rationale_parts.append(
            f"Pre-existing condition(s) {', '.join(risky_conditions)} increase risk given current symptoms."
        )

    # Rule D1: duration escalation — symptoms framed as "sudden" or very recent onset of
    # something serious-sounding nudge the score up; long-standing mild symptoms nudge down.
    if duration:
        d = duration.strip().lower()
        if any(word in d for word in ["sudden", "just now", "minutes ago", "today"]):
            if matched_combos or single_hits or urgent_hits:
                score += 10
                triggered.append("D1_acute_onset")
                rationale_parts.append("Acute/sudden onset reported, increasing urgency.")

    # Rule P1: patient self-rated severity (sanity check / soft signal only — capped contribution)
    if self_rated_severity is not None:
        if self_rated_severity >= 9:
            score += 10
            triggered.append("P1_high_self_rated_severity")
            rationale_parts.append(f"Patient self-rated severity high ({self_rated_severity}/10).")
        elif self_rated_severity <= 2 and score < 30:
            score = max(0, score - 5)
            triggered.append("P1_low_self_rated_severity")

    score = min(score, 100)

    # Map score to urgency tier
    if score >= 80:
        level = UrgencyLevel.EMERGENCY
    elif score >= 55:
        level = UrgencyLevel.URGENT
    elif score >= 30:
        level = UrgencyLevel.SEMI_URGENT
    else:
        level = UrgencyLevel.ROUTINE
        if not rationale_parts:
            rationale_parts.append("No high-risk symptom patterns detected; routine scheduling appropriate.")

    # Specialty routing — find first matching cluster with overlap
    specialty = DEFAULT_SPECIALTY
    for cluster, spec in SPECIALTY_ROUTING:
        if symptom_set & cluster:
            specialty = spec
            break

    # Human review flag: emergency-tier cases always get flagged for a clinician's
    # quick confirmation, plus any case where score is borderline between tiers.
    requires_review = level == UrgencyLevel.EMERGENCY or (50 <= score <= 60)
    if requires_review:
        triggered.append("R1_human_review_flag")

    return TriageResult(
        urgency_level=level,
        urgency_score=score,
        recommended_specialty=specialty,
        rationale=" ".join(rationale_parts) if rationale_parts else "Standard intake, no escalation triggers.",
        triggered_rules=triggered,
        requires_human_review=requires_review,
    )
