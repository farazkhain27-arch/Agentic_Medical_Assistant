"""
Tests for the deterministic triage engine.

These tests matter more than typical unit tests because this module makes
the system's safety-critical decision. Any change to scoring logic should
keep these passing, and new rules should add new test cases.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.services.triage_engine import score_urgency
from app.models.database import UrgencyLevel


def test_emergency_combo_chest_pain_breathlessness():
    result = score_urgency(
        symptoms=["chest pain", "shortness of breath"],
        chronic_conditions=[],
        self_rated_severity=8,
        duration="sudden, started 10 minutes ago",
    )
    assert result.urgency_level == UrgencyLevel.EMERGENCY
    assert result.requires_human_review is True
    assert "E1_emergency_combo" in result.triggered_rules


def test_hard_emergency_single_symptom():
    result = score_urgency(
        symptoms=["loss of consciousness"],
        chronic_conditions=[],
        self_rated_severity=None,
        duration=None,
    )
    assert result.urgency_level == UrgencyLevel.EMERGENCY
    assert "E2_hard_emergency_symptom" in result.triggered_rules


def test_routine_mild_symptom():
    result = score_urgency(
        symptoms=["ear pain"],
        chronic_conditions=[],
        self_rated_severity=2,
        duration="3 weeks, comes and goes",
    )
    assert result.urgency_level in (UrgencyLevel.ROUTINE, UrgencyLevel.SEMI_URGENT)
    assert result.recommended_specialty == "ENT"


def test_chronic_condition_escalates_urgent_case():
    base = score_urgency(
        symptoms=["high fever"],
        chronic_conditions=[],
        self_rated_severity=5,
        duration="today",
    )
    escalated = score_urgency(
        symptoms=["high fever"],
        chronic_conditions=[{"condition": "Diabetes", "present": True}],
        self_rated_severity=5,
        duration="today",
    )
    assert escalated.urgency_score > base.urgency_score
    assert "C1_chronic_condition_escalation" in escalated.triggered_rules


def test_specialty_routing_cardiology():
    result = score_urgency(
        symptoms=["chest pain", "palpitations"],
        chronic_conditions=[],
        self_rated_severity=6,
        duration=None,
    )
    assert result.recommended_specialty == "Cardiology"


def test_specialty_routing_default_fallback():
    result = score_urgency(
        symptoms=["fatigue", "general malaise"],  # not in any vocab
        chronic_conditions=[],
        self_rated_severity=3,
        duration=None,
    )
    assert result.recommended_specialty == "General Medicine"


def test_no_symptoms_is_routine_and_explainable():
    result = score_urgency(
        symptoms=[],
        chronic_conditions=[],
        self_rated_severity=None,
        duration=None,
    )
    assert result.urgency_level == UrgencyLevel.ROUTINE
    assert result.rationale  # must always have a human-readable explanation
    assert result.urgency_score == 0


def test_high_self_rated_severity_alone_does_not_cause_emergency():
    """Patient self-report is a soft signal only — should not unilaterally
    push a symptom-less case to emergency. This guards against patients
    gaming urgency by self-rating 10/10 with no actual red-flag symptoms."""
    result = score_urgency(
        symptoms=[],
        chronic_conditions=[],
        self_rated_severity=10,
        duration=None,
    )
    assert result.urgency_level != UrgencyLevel.EMERGENCY


if __name__ == "__main__":
    import pytest
    raise SystemExit(pytest.main([__file__, "-v"]))
