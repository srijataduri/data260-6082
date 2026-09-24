import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import Navigation from "../components/Navigation";

function UpdateRecord({
  user,
  incidents,
  refreshIncidents,
  onUpdate,
  onLogout,
}) {
  const navigate = useNavigate();

  const [selectedId, setSelectedId] = useState("");
  const [incidentTitle, setIncidentTitle] = useState(null);
  const [routeNumber, setRouteNumber] = useState(null);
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

const displayedTitle =
  incidentTitle ??
  selectedIncident?.incident_title ??
  "";

const displayedRoute =
  routeNumber ??
  selectedIncident?.route_number ??
  "";

  function handleIncidentSelection(event) {
    const newId = event.target.value;
    const selectedIncident = incidents.find(
      (incident) => String(incident.id) === newId,
    );

    setSelectedId(newId);

    if (selectedIncident) {
      setIncidentTitle(selectedIncident.incident_title);
      setRouteNumber(selectedIncident.route_number);
    }
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setSubmitting(true);

    try {
      await onUpdate(Number(effectiveSelectedId), {
        incident_title: displayedTitle,
        route_number: displayedRoute,
      });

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
        <section className="card form-card">
          <p className="eyebrow">Update operation</p>
          <h2>Update Incident</h2>

          <p className="muted">
            Select a record and update its primary and secondary
            fields.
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
              <label htmlFor="update-incident">
                Incident
              </label>
              <select
                id="update-incident"
                value={effectiveSelectedId}
                onChange={handleIncidentSelection}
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

              <label htmlFor="update-title">
                Incident title
              </label>
              <input
                id="update-title"
                value={displayedTitle}
                onChange={(event) => {
                  setIncidentTitle(event.target.value);
                }}
                maxLength="200"
                required
              />

              <label htmlFor="update-route">
                Route number
              </label>
              <input
                id="update-route"
                value={displayedRoute}
                onChange={(event) => {
                  setRouteNumber(event.target.value);
                }}
                maxLength="20"
                required
              />

              <button
                className="primary-button"
                type="submit"
                disabled={submitting}
              >
                {submitting ? "Updating..." : "Update incident"}
              </button>
            </form>
          )}
        </section>
      </main>
    </>
  );
}

export default UpdateRecord;