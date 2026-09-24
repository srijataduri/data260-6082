import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import Navigation from "../components/Navigation";

function DeleteRecord({
  user,
  incidents,
  refreshIncidents,
  onDelete,
  onLogout,
}) {
  const navigate = useNavigate();

  const [selectedId, setSelectedId] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    refreshIncidents().catch((requestError) => {
      setError(requestError.message);
    });
  }, [refreshIncidents]);

  const effectiveSelectedId =
    selectedId ||
    (incidents.length > 0
        ? String(incidents[0].id)
        : "");

  const selectedIncident = incidents.find(
    (incident) =>
       String(incident.id) === effectiveSelectedId,
    );

  async function handleSubmit(event) {
    event.preventDefault();

    if (!selectedIncident) {
      return;
    }

    const confirmed = window.confirm(
      `Delete incident ID ${selectedIncident.id}: ` +
        `${selectedIncident.incident_title}?`,
    );

    if (!confirmed) {
      return;
    }

    setError("");
    setSubmitting(true);

    try {
      await onDelete(selectedIncident.id);
      navigate("/");
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <>
      <Navigation user={user} onLogout={onLogout} />

      <main className="page-shell">
        <section className="card form-card danger-card">
          <p className="eyebrow">Delete operation</p>
          <h2>Delete Incident</h2>

          <p className="muted">
            Deleting an incident also deletes its related notes.
          </p>

          {error && (
            <div className="message error-message" role="alert">
              {error}
            </div>
          )}

          {incidents.length === 0 ? (
            <div className="empty-state">
              <h3>No incidents are available</h3>
              <p>Create an incident before using this page.</p>
            </div>
          ) : (
            <form onSubmit={handleSubmit}>
              <label htmlFor="delete-incident">
                Incident
              </label>
              <select
                id="delete-incident"
                value={effectiveSelectedId}
                onChange={(event) => {
                  setSelectedId(event.target.value);
                }}
                required
              >
                {incidents.map((incident) => (
                  <option
                    key={incident.id}
                    value={incident.id}
                  >
                    ID {incident.id}: {incident.incident_title}
                  </option>
                ))}
              </select>

              {selectedIncident && (
                <div className="delete-preview">
                  <strong>
                    {selectedIncident.incident_title}
                  </strong>
                  <span>
                    Route {selectedIncident.route_number}
                  </span>
                  <span>
                    {selectedIncident.category}
                  </span>
                </div>
              )}

              <button
                className="danger-button"
                type="submit"
                disabled={submitting}
              >
                {submitting ? "Deleting..." : "Delete incident"}
              </button>
            </form>
          )}
        </section>
      </main>
    </>
  );
}

export default DeleteRecord;