import React, { useEffect } from "react";
import { useVoiceInput } from "../hooks/useVoiceInput.js";

const COMMON_SYMPTOMS = [
  "chest pain", "shortness of breath", "high fever", "moderate fever",
  "persistent cough", "severe abdominal pain", "mild abdominal pain",
  "severe headache", "skin rash", "joint pain", "back pain",
  "ear pain", "sore throat", "persistent vomiting", "dehydration",
];

/**
 * Step 2: "what's wrong" — free-text/voice description plus quick symptom chips
 * and a self-rated severity slider. Both the free text and the selected chips
 * are sent to the backend; the chips give the rules engine reliable structured
 * signal even if the LLM extraction agent (or its fallback) misses something
 * in the free text.
 */
export default function Step2Symptoms({ data, onChange }) {
  const { isSupported, isListening, transcript, error, start, stop } = useVoiceInput();

  useEffect(() => {
    if (transcript) {
      onChange({ ...data, voiceTranscript: transcript });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [transcript]);

  const toggleSymptom = (symptom) => {
    const has = data.selectedSymptoms.includes(symptom);
    onChange({
      ...data,
      selectedSymptoms: has
        ? data.selectedSymptoms.filter((s) => s !== symptom)
        : [...data.selectedSymptoms, symptom],
    });
  };

  return (
    <div>
      <h2 style={{ fontSize: 16, marginBottom: 16 }}>Tell us what's going on</h2>

      <div className="field">
        <label>Describe your symptoms (type or use voice)</label>
        <textarea
          value={data.freeText}
          onChange={(e) => onChange({ ...data, freeText: e.target.value })}
          placeholder="e.g. I've had chest pain and shortness of breath since this morning..."
        />
        <div style={{ marginTop: 8, display: "flex", alignItems: "center", gap: 8 }}>
          {isSupported && (
            <button
              type="button"
              className={`mic-btn ${isListening ? "listening" : ""}`}
              onClick={isListening ? stop : start}
            >
              {isListening ? "● Stop recording" : "🎤 Use voice input"}
            </button>
          )}
          {!isSupported && (
            <span className="muted">Voice input isn't supported in this browser — please type instead.</span>
          )}
        </div>
        {error && <div className="error-text">{error}</div>}
        {data.voiceTranscript && (
          <div className="muted" style={{ marginTop: 8 }}>
            Voice transcript: "{data.voiceTranscript}"
          </div>
        )}
      </div>

      <div className="field">
        <label>Or quickly select what applies</label>
        <div className="symptom-grid">
          {COMMON_SYMPTOMS.map((symptom) => (
            <button
              type="button"
              key={symptom}
              className={`symptom-chip ${data.selectedSymptoms.includes(symptom) ? "selected" : ""}`}
              onClick={() => toggleSymptom(symptom)}
            >
              {symptom}
            </button>
          ))}
        </div>
      </div>

      <div className="field">
        <label>How long has this been going on?</label>
        <input
          type="text"
          value={data.duration}
          onChange={(e) => onChange({ ...data, duration: e.target.value })}
          placeholder="e.g. started suddenly this morning / 3 weeks on and off"
        />
      </div>

      <div className="field">
        <label>On a scale of 1-10, how severe does this feel to you?</label>
        <input
          type="range"
          min="1"
          max="10"
          value={data.severity}
          onChange={(e) => onChange({ ...data, severity: Number(e.target.value) })}
          style={{ width: "100%" }}
        />
        <div className="muted">Selected: {data.severity}/10</div>
      </div>
    </div>
  );
}
