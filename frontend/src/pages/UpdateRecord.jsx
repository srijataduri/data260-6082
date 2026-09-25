import { useEffect, useState } from "react";

import Navigation from "../components/Navigation";

function UpdateRecord({
  user,
  incidents,
  refreshIncidents,
  onUpdate,
  onLogout,
}) {
  const [selectedId, setSelectedId] = useState("");
  const [incidentTitle, setIncidentTitle] = useState(null);
  const [routeNumber, setRouteNumber] = useState(null);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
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
    const newIncident = incidents.find(
      (incident) => String(incident.id) === newId,
    );

    setSelectedId(newId);
    setSuccess("");
    setError("");

    if (newIncident) {
      setIncidentTitle(newIncident.incident_title);
      setRouteNumber(newIncident.route_number);
    }
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setSuccess("");
    setSubmitting(true);

    try {
      const updatedIncident = await onUpdate(
        Number(effectiveSelectedId),
        {
          incident_title: displayedTitle,
          route_number: displayedRoute,
        },
      );

      setIncidentTitle(updatedIncident.incident_title);
      setRouteNumber(updatedIncident.route_number);
      setSuccess(
        `Incident ${updatedIncident.id} was updated successfully.`,
      );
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

          {success && (
            <div
              className="message success-message"
              role="status"
            >
              {success}
            </div>
          )}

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
                  setSuccess("");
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
                  setSuccess("");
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