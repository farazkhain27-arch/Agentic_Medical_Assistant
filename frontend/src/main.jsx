import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import "./index.css";
import PatientIntakePage from "./pages/PatientIntakePage.jsx";
import TriageResultPage from "./pages/TriageResultPage.jsx";
import DoctorDashboardPage from "./pages/DoctorDashboardPage.jsx";
import DoctorCaseSummaryPage from "./pages/DoctorCaseSummaryPage.jsx";

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<PatientIntakePage />} />
        <Route path="/triage/:triageId" element={<TriageResultPage />} />
        <Route path="/doctor" element={<DoctorDashboardPage />} />
        <Route path="/doctor/case/:appointmentId" element={<DoctorCaseSummaryPage />} />
      </Routes>
    </BrowserRouter>
  </React.StrictMode>
);
