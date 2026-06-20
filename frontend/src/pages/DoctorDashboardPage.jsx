import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { listDoctors, getDoctorQueue } from "../api/client.js";

export default function DoctorDashboardPage() {
  const [doctors, setDoctors] = useState([]);
  const [selectedDoctorId, setSelectedDoctorId] = useState(null);
  const [queue, setQueue] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    listDoctors().then((res) => {
      setDoctors(res.data);
      if (res.data.length > 0) setSelectedDoctorId(res.data[0].id);
      setLoading(false);
    });
  }, []);

  useEffect(() => {
    if (selectedDoctorId) {
      getDoctorQueue(selectedDoctorId).then((res) => setQueue(res.data));
    }
  }, [selectedDoctorId]);

  if (loading) return <div className="app-shell">Loading...</div>;

  return (
    <div className="app-shell">
      <div className="app-header">
        <h1>Doctor dashboard</h1>
      </div>

      <div className="card">
        <label style={{ fontSize: 13, fontWeight: 600, color: "var(--text-muted)" }}>
          Select doctor
        </label>
        <select
          value={selectedDoctorId || ""}
          onChange={(e) => setSelectedDoctorId(Number(e.target.value))}
          style={{ width: "100%", padding: 10, marginTop: 6, borderRadius: 8, border: "1px solid var(--border)" }}
        >
          {doctors.map((d) => (
            <option key={d.id} value={d.id}>
              {d.full_name} — {d.specialty}
            </option>
          ))}
        </select>
      </div>

      <div className="card">
        <strong>Upcoming queue</strong>
        {queue.length === 0 ? (
          <p className="muted">No appointments scheduled.</p>
        ) : (
          <table className="queue-table" style={{ marginTop: 12 }}>
            <thead>
              <tr>
                <th>Appointment</th>
                <th>Scheduled time</th>
                <th>Status</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {queue.map((appt) => (
                <tr key={appt.id}>
                  <td>#{appt.id}</td>
                  <td>{appt.scheduled_time ? new Date(appt.scheduled_time).toLocaleString() : "—"}</td>
                  <td>{appt.status}</td>
                  <td>
                    <Link to={`/doctor/case/${appt.id}`} className="btn secondary" style={{ padding: "6px 12px", fontSize: 12 }}>
                      View case
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
