import React from "react";

export default function Step3Review({ registration, symptoms }) {
  return (
    <div>
      <h2 style={{ fontSize: 16, marginBottom: 16 }}>Review before submitting</h2>

      <div className="card" style={{ padding: 16, marginBottom: 12 }}>
        <strong>Patient</strong>
        <p className="muted" style={{ margin: "4px 0 0" }}>
          {registration.fullName || "—"} · {registration.dateOfBirth || "—"} · {registration.gender || "—"}
        </p>
        <p className="muted" style={{ margin: "4px 0 0" }}>
          {registration.phone || "—"} {registration.email ? `· ${registration.email}` : ""}
        </p>
      </div>

      <div className="card" style={{ padding: 16, marginBottom: 12 }}>
        <strong>Medical history</strong>
        <ul style={{ margin: "8px 0 0", paddingLeft: 18, fontSize: 14 }}>
          {registration.chronicConditions.filter((c) => c.present).length === 0 && (
            <li className="muted">No chronic conditions reported</li>
          )}
          {registration.chronicConditions
            .filter((c) => c.present)
            .map((c) => (
              <li key={c.condition}>{c.condition}</li>
            ))}
        </ul>
        {registration.allergiesText && (
          <p style={{ fontSize: 14, marginTop: 8 }}>Allergies: {registration.allergiesText}</p>
        )}
      </div>

      <div className="card" style={{ padding: 16, marginBottom: 12 }}>
        <strong>Current symptoms</strong>
        <p style={{ fontSize: 14, marginTop: 8 }}>{symptoms.freeText || symptoms.voiceTranscript || "—"}</p>
        {symptoms.selectedSymptoms.length > 0 && (
          <p className="muted" style={{ marginTop: 4 }}>
            Selected: {symptoms.selectedSymptoms.join(", ")}
          </p>
        )}
        <p className="muted" style={{ marginTop: 4 }}>
          Duration: {symptoms.duration || "—"} · Self-rated severity: {symptoms.severity}/10
        </p>
      </div>

      <div className="card" style={{ padding: 16 }}>
        <strong>Insurance</strong>
        <p className="muted" style={{ margin: "4px 0 0" }}>
          {registration.insuranceProvider || "Not provided"}{" "}
          {registration.insurancePolicyNumber ? `· ${registration.insurancePolicyNumber}` : ""}
        </p>
      </div>
    </div>
  );
}
