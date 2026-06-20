import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import Step1Registration from "../components/Step1Registration.jsx";
import Step2Symptoms from "../components/Step2Symptoms.jsx";
import Step3Review from "../components/Step3Review.jsx";
import { registerPatient, submitIntake, runTriage } from "../api/client.js";

const STEPS = ["Registration", "Symptoms", "Review"];

export default function PatientIntakePage() {
  const navigate = useNavigate();
  const [step, setStep] = useState(0);
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState(null);

  const [registration, setRegistration] = useState({
    fullName: "",
    dateOfBirth: "",
    gender: "",
    phone: "",
    email: "",
    chronicConditions: [],
    allergiesText: "",
    insuranceProvider: "",
    insurancePolicyNumber: "",
  });

  const [symptoms, setSymptoms] = useState({
    freeText: "",
    voiceTranscript: "",
    selectedSymptoms: [],
    duration: "",
    severity: 5,
  });

  const canGoNext = () => {
    if (step === 0) return registration.fullName.trim().length > 0;
    if (step === 1) {
      return (
        symptoms.freeText.trim().length > 0 ||
        symptoms.voiceTranscript.trim().length > 0 ||
        symptoms.selectedSymptoms.length > 0
      );
    }
    return true;
  };

  const handleNext = () => setStep((s) => Math.min(s + 1, STEPS.length - 1));
  const handleBack = () => setStep((s) => Math.max(s - 1, 0));

  const handleSubmit = async () => {
    setSubmitting(true);
    setSubmitError(null);
    try {
      const allergies = registration.allergiesText
        .split(",")
        .map((a) => a.trim())
        .filter(Boolean);

      const patientRes = await registerPatient({
        full_name: registration.fullName,
        date_of_birth: registration.dateOfBirth || null,
        gender: registration.gender || null,
        phone: registration.phone || null,
        email: registration.email || null,
        insurance: {
          provider: registration.insuranceProvider || null,
          policy_number: registration.insurancePolicyNumber || null,
        },
        medical_history: {
          chronic_conditions: registration.chronicConditions,
          allergies,
          past_surgeries: [],
          current_medications: [],
        },
      });
      const patientId = patientRes.data.id;

      const intakeRes = await submitIntake({
        patient_id: patientId,
        raw_text_input: symptoms.freeText || null,
        raw_voice_transcript: symptoms.voiceTranscript || null,
        input_mode: symptoms.voiceTranscript ? "voice" : "text",
        reported_symptoms: symptoms.selectedSymptoms,
        symptom_duration: symptoms.duration || null,
        symptom_severity_self_rated: symptoms.severity,
      });
      const intakeId = intakeRes.data.id;

      const triageRes = await runTriage(intakeId);
      navigate(`/triage/${triageRes.data.id}`);
    } catch (err) {
      setSubmitError(
        err?.response?.data?.detail || "Something went wrong submitting your intake. Please try again."
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="app-shell">
      <div className="app-header">
        <h1>Patient self check-in</h1>
      </div>

      <div className="step-indicator">
        {STEPS.map((label, i) => (
          <div key={label} className={`step-dot ${i <= step ? "done" : ""}`} title={label} />
        ))}
      </div>

      <div className="card">
        {step === 0 && <Step1Registration data={registration} onChange={setRegistration} />}
        {step === 1 && <Step2Symptoms data={symptoms} onChange={setSymptoms} />}
        {step === 2 && <Step3Review registration={registration} symptoms={symptoms} />}

        {submitError && <div className="error-text">{submitError}</div>}

        <div className="btn-row">
          <button className="btn secondary" onClick={handleBack} disabled={step === 0 || submitting}>
            Back
          </button>
          {step < STEPS.length - 1 ? (
            <button className="btn" onClick={handleNext} disabled={!canGoNext()}>
              Continue
            </button>
          ) : (
            <button className="btn" onClick={handleSubmit} disabled={submitting}>
              {submitting ? "Submitting..." : "Submit & get routed to a doctor"}
            </button>
          )}
        </div>
      </div>

      <p className="muted" style={{ textAlign: "center" }}>
        Demo prototype — do not enter real patient information.
      </p>
    </div>
  );
}
