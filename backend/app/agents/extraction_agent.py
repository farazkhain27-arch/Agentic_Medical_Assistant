"""
LangGraph extraction agent.

SCOPE (deliberately narrow): this agent's only job is to turn a patient's
free-text description and/or voice transcript into a structured summary:
  - chief_complaint (short string)
  - normalized_symptoms (list of strings, matched against our known symptom vocabulary
    where possible so the rules engine can use them)
  - duration_text (string, patient's own words on how long)
  - possible_red_flags (list of strings) -- THINGS THE AGENT NOTICED, not a diagnosis
  - notes_for_doctor (short free text -- context that doesn't fit elsewhere)

It explicitly does NOT output an urgency level or a specialty. That decision
is made by app/services/triage_engine.py, a deterministic, auditable module.
This keeps the system's safety-critical decision point free of LLM hallucination
risk while still getting the benefit of LLMs for messy unstructured input.

If ANTHROPIC_API_KEY is not set, this module falls back to a simple rule-based
extraction (keyword matching) so the rest of the system remains runnable/demoable
without an API key.
"""

import os
import json
import re
from typing import TypedDict, List, Optional

from langgraph.graph import StateGraph, END

try:
    from anthropic import Anthropic
    _client = Anthropic() if os.getenv("ANTHROPIC_API_KEY") else None
except ImportError:
    _client = None

MODEL_NAME = os.getenv("EXTRACTION_AGENT_MODEL", "claude-sonnet-4-6")

# Known symptom vocabulary the rules engine understands. The agent is prompted
# to map patient language onto these terms where it reasonably can, so downstream
# keyword matching in the triage engine actually fires.
KNOWN_SYMPTOM_VOCAB = [
    "chest pain", "shortness of breath", "sweating", "palpitations",
    "facial drooping", "slurred speech", "sudden weakness one side",
    "severe bleeding", "moderate bleeding", "loss of consciousness",
    "difficulty breathing", "severe allergic reaction",
    "high fever", "moderate fever", "persistent vomiting",
    "severe abdominal pain", "mild abdominal pain", "broken bone suspected",
    "severe headache", "dehydration", "persistent cough", "skin rash",
    "itching", "hives", "ear pain", "sore throat", "sinus pain",
    "joint pain", "back pain", "anxiety", "low mood", "panic attacks",
]


class ExtractionState(TypedDict):
    raw_text: str
    raw_voice_transcript: Optional[str]
    chief_complaint: str
    normalized_symptoms: List[str]
    duration_text: Optional[str]
    possible_red_flags: List[str]
    notes_for_doctor: str


SYSTEM_PROMPT = f"""You are a medical intake structuring assistant. You do NOT diagnose \
and you do NOT decide urgency. Your only job is to convert a patient's free-text and/or \
voice-transcribed description of their symptoms into structured JSON.

Map symptom language onto this controlled vocabulary wherever it reasonably applies \
(use exact strings from this list when they match): {json.dumps(KNOWN_SYMPTOM_VOCAB)}

If something doesn't match the vocabulary, you may still include the patient's own phrase \
in possible_red_flags if it sounds clinically significant, but do not invent symptoms \
that weren't described or implied.

Respond ONLY with valid JSON, no preamble, in this exact shape:
{{
  "chief_complaint": "<short phrase, patient's main concern>",
  "normalized_symptoms": ["<symptom from vocab or close patient phrase>", ...],
  "duration_text": "<patient's own description of how long, or null>",
  "possible_red_flags": ["<anything that sounds clinically significant>", ...],
  "notes_for_doctor": "<1-2 sentences of context that don't fit other fields>"
}}
"""


def _llm_extract(combined_text: str) -> dict:
    response = _client.messages.create(
        model=MODEL_NAME,
        max_tokens=600,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": combined_text}],
    )
    text_block = next((b.text for b in response.content if b.type == "text"), "{}")
    # Defensive parsing in case the model wraps JSON in fences despite instructions
    cleaned = re.sub(r"^```json|```$", "", text_block.strip(), flags=re.MULTILINE).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        return _fallback_extract(combined_text)


def _fallback_extract(combined_text: str) -> dict:
    """Simple keyword-matching fallback used when no API key is configured,
    or if the LLM response fails to parse. Keeps the system runnable end-to-end
    for local demos without API credentials."""
    lower = combined_text.lower()
    matched = [s for s in KNOWN_SYMPTOM_VOCAB if s in lower]
    duration_match = re.search(
        r"(\d+\s*(day|days|hour|hours|week|weeks|month|months)|today|yesterday|sudden(ly)?)",
        lower,
    )
    return {
        "chief_complaint": combined_text.strip()[:120] or "Not specified",
        "normalized_symptoms": matched,
        "duration_text": duration_match.group(0) if duration_match else None,
        "possible_red_flags": [],
        "notes_for_doctor": "Extracted via fallback keyword matcher (no LLM API key configured).",
    }


def extract_node(state: ExtractionState) -> ExtractionState:
    combined_text = " ".join(
        filter(None, [state.get("raw_text"), state.get("raw_voice_transcript")])
    ).strip()

    if not combined_text:
        result = {
            "chief_complaint": "Not specified",
            "normalized_symptoms": [],
            "duration_text": None,
            "possible_red_flags": [],
            "notes_for_doctor": "No free-text input provided by patient.",
        }
    elif _client is not None:
        try:
            result = _llm_extract(combined_text)
        except Exception as exc:  # noqa: BLE001 — defensive: never let agent crash the request
            result = _fallback_extract(combined_text)
            result["notes_for_doctor"] += f" (LLM extraction failed, used fallback: {exc})"
    else:
        result = _fallback_extract(combined_text)

    state["chief_complaint"] = result.get("chief_complaint", "Not specified")
    state["normalized_symptoms"] = result.get("normalized_symptoms", [])
    state["duration_text"] = result.get("duration_text")
    state["possible_red_flags"] = result.get("possible_red_flags", [])
    state["notes_for_doctor"] = result.get("notes_for_doctor", "")
    return state


def build_graph():
    graph = StateGraph(ExtractionState)
    graph.add_node("extract", extract_node)
    graph.set_entry_point("extract")
    graph.add_edge("extract", END)
    return graph.compile()


_compiled_graph = build_graph()


def run_extraction_agent(
    raw_text: Optional[str], raw_voice_transcript: Optional[str]
) -> dict:
    """Public entrypoint used by the API layer."""
    initial_state: ExtractionState = {
        "raw_text": raw_text or "",
        "raw_voice_transcript": raw_voice_transcript or "",
        "chief_complaint": "",
        "normalized_symptoms": [],
        "duration_text": None,
        "possible_red_flags": [],
        "notes_for_doctor": "",
    }
    final_state = _compiled_graph.invoke(initial_state)
    return {
        "chief_complaint": final_state["chief_complaint"],
        "normalized_symptoms": final_state["normalized_symptoms"],
        "duration_text": final_state["duration_text"],
        "possible_red_flags": final_state["possible_red_flags"],
        "notes_for_doctor": final_state["notes_for_doctor"],
    }
