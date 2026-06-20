import React, { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { getCaseSummary } from "../api/client.js";

export default function DoctorCaseSummaryPage() {
  const { appointmentId } = useParams();
  const [summary, setSummary] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    getCaseSummary(appointmentId)
      .then((res) => setSummary(res.data))
      .catch((err) => setError(err?.response?.data?.detail || "Could not load case summary."));
  }, [appointmentId]);

  if (error) return <div className="app-shell error-text">{error}</div>;
  if (!summary) return <div className="app-shell">Loading case summary...</div>;

  const { patient, medical_history, latest_intake, triage } = summary;

  return (
    <div className="app-shell">
      <div className="app-header">
        <h1>Case summary</h1>
      </div>

      <div className="card">
        <strong>{patient.full_name}</strong>
        <p className="muted" style={{ margin: "4px 0 0" }}>
          {patient.date_of_birth || "DOB unknown"} · {patient.gender || "—"} · {patient.phone || "—"}
        </p>
        <p className="muted" style={{ margin: "4px 0 0" }}>
          Insurance: {patient.insurance_provider || "Not provided"}{" "}
          {patient.insurance_verified ? "(verified)" : "(unverified)"}
        </p>
      </div>

      <div className="card">
        <span className={`urgency-badge urgency-${triage.urgency_level}`}>
          {triage.urgency_level.replace("_", " ").toUpperCase()}
        </span>
        <div className="rationale-box">
          <strong>{triage.recommended_specialty}</strong>
          <p style={{ marginTop: 8 }}>{triage.rationale}</p>
        </div>
        {triage.requires_human_review && (
          <p style={{ color: "var(--danger)", fontWeight: 600 }}>⚠ Flagged for clinician review</p>
        )}
        <div style={{ marginTop: 8 }}>
          {triage.triggered_rules.map((rule) => (
            <span className="rule-tag" key={rule}>
              {rule}
            </span>
          ))}
        </div>
      </div>

      <div className="card">
        <strong>Chief complaint</strong>
        <p style={{ marginTop: 8 }}>{triage.agent_structured_summary?.chief_complaint || latest_intake.raw_text_input}</p>
        <p className="muted">
          Reported duration: {latest_intake.symptom_duration || "—"} · Self-rated severity:{" "}
          {latest_intake.symptom_severity_self_rated ?? "—"}/10
        </p>
        {triage.agent_structured_summary?.possible_red_flags?.length > 0 && (
          <p style={{ color: "var(--warning)" }}>
            Agent-noted red flags: {triage.agent_structured_summary.possible_red_flags.join(", ")}
          </p>
        )}
      </div>

      <div className="card">
        <strong>Medical history</strong>
        {medical_history ? (
          <>
            <ul style={{ margin: "8px 0 0", paddingLeft: 18 }}>
              {medical_history.chronic_conditions
                .filter((c) => c.present)
                .map((c) => (
                  <li key={c.condition}>{c.condition}</li>
                ))}
            </ul>
            {medical_history.allergies?.length > 0 && (
              <p className="muted" style={{ marginTop: 8 }}>
                Allergies: {medical_history.allergies.join(", ")}
              </p>
            )}
          </>
        ) : (
          <p className="muted">No history on file.</p>
        )}
      </div>

      <Link to="/doctor" className="muted">
        ← Back to dashboard
      </Link>
    </div>
  );
}
