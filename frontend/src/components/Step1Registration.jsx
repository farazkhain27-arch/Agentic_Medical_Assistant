import React from "react";

const COMMON_CONDITIONS = [
  "Diabetes",
  "Hypertension",
  "Heart disease",
  "Asthma",
  "COPD",
  "Kidney disease",
  "Thyroid disorder",
];

/**
 * Step 1: patient registration + "running medical history table" (Yes/No per condition).
 * This is the structured chronic-condition checklist the rules engine reads
 * (see HIGH_RISK_CHRONIC_CONDITIONS in the backend triage engine).
 */
export default function Step1Registration({ data, onChange }) {
  const updateField = (field, value) => onChange({ ...data, [field]: value });

  const updateCondition = (condition, present) => {
    const existing = data.chronicConditions.filter((c) => c.condition !== condition);
    onChange({
      ...data,
      chronicConditions: [...existing, { condition, present }],
    });
  };

  const getConditionValue = (condition) =>
    data.chronicConditions.find((c) => c.condition === condition)?.present;

  return (
    <div>
      <h2 style={{ fontSize: 16, marginBottom: 16 }}>Patient registration</h2>

      <div className="field">
        <label>Full name</label>
        <input
          type="text"
          value={data.fullName}
          onChange={(e) => updateField("fullName", e.target.value)}
          placeholder="e.g. Faraz Khan"
        />
      </div>

      <div style={{ display: "flex", gap: 12 }}>
        <div className="field" style={{ flex: 1 }}>
          <label>Date of birth</label>
          <input
            type="date"
            value={data.dateOfBirth}
            onChange={(e) => updateField("dateOfBirth", e.target.value)}
          />
        </div>
        <div className="field" style={{ flex: 1 }}>
          <label>Gender</label>
          <select value={data.gender} onChange={(e) => updateField("gender", e.target.value)}>
            <option value="">Select</option>
            <option value="male">Male</option>
            <option value="female">Female</option>
            <option value="other">Other</option>
          </select>
        </div>
      </div>

      <div style={{ display: "flex", gap: 12 }}>
        <div className="field" style={{ flex: 1 }}>
          <label>Phone</label>
          <input
            type="tel"
            value={data.phone}
            onChange={(e) => updateField("phone", e.target.value)}
            placeholder="+966 5XX XXX XXX"
          />
        </div>
        <div className="field" style={{ flex: 1 }}>
          <label>Email (optional)</label>
          <input
            type="email"
            value={data.email}
            onChange={(e) => updateField("email", e.target.value)}
          />
        </div>
      </div>

      <h2 style={{ fontSize: 16, margin: "24px 0 4px" }}>Medical history</h2>
      <p className="muted" style={{ marginTop: 0 }}>
        Do you currently have any of the following conditions?
      </p>

      <div className="card" style={{ padding: 16 }}>
        {COMMON_CONDITIONS.map((condition) => {
          const value = getConditionValue(condition);
          return (
            <div className="yes-no-row" key={condition}>
              <span>{condition}</span>
              <div className="toggle-group">
                <button
                  type="button"
                  className={`toggle-btn ${value === true ? "active-yes" : ""}`}
                  onClick={() => updateCondition(condition, true)}
                >
                  Yes
                </button>
                <button
                  type="button"
                  className={`toggle-btn ${value === false ? "active-no" : ""}`}
                  onClick={() => updateCondition(condition, false)}
                >
                  No
                </button>
              </div>
            </div>
          );
        })}
      </div>

      <div className="field" style={{ marginTop: 16 }}>
        <label>Known allergies (comma separated, optional)</label>
        <input
          type="text"
          value={data.allergiesText}
          onChange={(e) => updateField("allergiesText", e.target.value)}
          placeholder="e.g. Penicillin, Peanuts"
        />
      </div>

      <h2 style={{ fontSize: 16, margin: "24px 0 4px" }}>Insurance</h2>
      <div style={{ display: "flex", gap: 12 }}>
        <div className="field" style={{ flex: 1 }}>
          <label>Insurance provider</label>
          <input
            type="text"
            value={data.insuranceProvider}
            onChange={(e) => updateField("insuranceProvider", e.target.value)}
            placeholder="e.g. Bupa Arabia"
          />
        </div>
        <div className="field" style={{ flex: 1 }}>
          <label>Policy number</label>
          <input
            type="text"
            value={data.insurancePolicyNumber}
            onChange={(e) => updateField("insurancePolicyNumber", e.target.value)}
          />
        </div>
      </div>
    </div>
  );
}
