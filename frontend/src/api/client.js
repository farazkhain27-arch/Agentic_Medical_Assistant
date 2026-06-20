import axios from "axios";

const baseURL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

export const api = axios.create({ baseURL });

// --- Patients ---
export const registerPatient = (payload) => api.post("/patients", payload);
export const getPatient = (id) => api.get(`/patients/${id}`);
export const getMedicalHistory = (id) => api.get(`/patients/${id}/history`);

// --- Intake ---
export const submitIntake = (payload) => api.post("/intake", payload);

// --- Triage ---
export const runTriage = (intakeSubmissionId) =>
  api.post("/triage/run", { intake_submission_id: intakeSubmissionId });
export const suggestAppointment = (triageRecordId) =>
  api.get(`/triage/${triageRecordId}/suggest-appointment`);

// --- Appointments ---
export const confirmAppointment = (payload) => api.post("/appointments/confirm", payload);

// --- Doctors ---
export const listDoctors = (specialty) =>
  api.get("/doctors", { params: specialty ? { specialty } : {} });
export const getDoctorQueue = (doctorId) => api.get(`/doctors/${doctorId}/queue`);
export const getCaseSummary = (appointmentId) =>
  api.get(`/doctors/case-summary/${appointmentId}`);
