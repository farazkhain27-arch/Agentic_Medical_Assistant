import React, { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { api, suggestAppointment, confirmAppointment } from "../api/client.js";

const URGENCY_LABELS = {
  emergency: "Emergency — seek care immediately",
  urgent: "Urgent — within 24-48 hours",
  semi_urgent: "Semi-urgent — within the week",
  routine: "Routine — standard scheduling",
};

export default function TriageResultPage() {
  const { triageId } = useParams();
  const [triage, setTriage] = useState(null);
  const [suggestion, setSuggestion] = useState(null);
  const [confirmed, setConfirmed] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const load = async () => {
      try {
        const triageRes = await api.get(`/triage/${triageId}`);
        setTriage(triageRes.data);
        const suggestionRes = await suggestAppointment(triageId);
        setSuggestion(suggestionRes.data);
      } catch (err) {
        setError(err?.response?.data?.detail || "Could not load triage result.");
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [triageId]);

  const handleConfirm = async () => {
    if (!suggestion?.doctor) return;
    const res = await confirmAppointment({
      triage_record_id: Number(triageId),
      doctor_id: suggestion.doctor.id,
      scheduled_time: suggestion.suggested_time,
    });
    setConfirmed(res.data);
  };

  if (loading) return <div className="app-shell">Loading triage result...</div>;
  if (error) return <div className="app-shell error-text">{error}</div>;
  if (!triage) return null;

  return (
    <div className="app-shell">
      <div className="app-header">
        <h1>Your triage result</h1>
      </div>

      <div className="card">
        <span className={`urgency-badge urgency-${triage.urgency_level}`}>
          {URGENCY_LABELS[triage.urgency_level]}
        </span>

        <div className="rationale-box">
          <strong>Recommended specialty: {triage.recommended_specialty}</strong>
          <p style={{ marginTop: 8 }}>{triage.rationale}</p>
        </div>

        {triage.requires_human_review && (
          <p className="muted">
            This case has been flagged for a clinician to double-check before your visit.
          </p>
        )}

        <div style={{ marginTop: 12 }}>
          {triage.triggered_rules.map((rule) => (
            <span className="rule-tag" key={rule}>
              {rule}
            </span>
          ))}
        </div>
      </div>

      <div className="card">
        <strong>Suggested appointment</strong>
        {suggestion?.doctor ? (
          <>
            <p style={{ marginTop: 8 }}>
              {suggestion.doctor.full_name} — {suggestion.doctor.specialty}
            </p>
            <p className="muted">{suggestion.reason}</p>
            {!confirmed ? (
              <button className="btn" onClick={handleConfirm} style={{ marginTop: 12 }}>
                Confirm appointment
              </button>
            ) : (
              <p style={{ marginTop: 12, color: "var(--primary)", fontWeight: 600 }}>
                Appointment confirmed — see you soon.
              </p>
            )}
          </>
        ) : (
          <p className="muted">{suggestion?.reason}</p>
        )}
      </div>

      <Link to="/" className="muted">
        ← Back to start
      </Link>
    </div>
  );
}
