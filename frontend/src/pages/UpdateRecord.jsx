import { useEffect, useState } from "react";
import { useDispatch, useSelector } from "react-redux";

import Navigation from "../components/Navigation";
import { fetchAgencies } from "../store/agenciesSlice";


const EMPTY_FORM = {
  incident_code: "",
  incident_title: "",
  route_number: "",
  submitter_email: "",
  description: "",
  category: "Service Delay",
  affected_vehicle_count: "1",
  agency_id: "",
};


function incidentToForm(incident) {
  if (!incident) {
    return EMPTY_FORM;
  }

  return {
    incident_code: incident.incident_code,
    incident_title: incident.incident_title,
    route_number: incident.route_number,
    submitter_email: incident.submitter_email,
    description: incident.description,
    category: incident.category,
    affected_vehicle_count: String(
      incident.affected_vehicle_count,
    ),
    agency_id: String(incident.agency_id),
  };
}


function UpdateRecord({
  user,
  incidents,
  refreshIncidents,
  onUpdate,
  onLogout,
}) {
  const dispatch = useDispatch();

  const agencies = useSelector(
    (state) => state.agencies.items,
  );

  const agencyStatus = useSelector(
    (state) => state.agencies.status,
  );

  const [selectedId, setSelectedId] = useState("");
  const [form, setForm] = useState(null);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    refreshIncidents().catch((requestError) => {
      setError(requestError.message);
    });

    if (agencyStatus === "idle") {
      dispatch(fetchAgencies(100));
    }
  }, [
    agencyStatus,
    dispatch,
    refreshIncidents,
  ]);

  const effectiveSelectedId =
    selectedId ||
    (incidents.length > 0
      ? String(incidents[0].id)
      : "");

  const selectedIncident = incidents.find(
    (incident) =>
      String(incident.id) === effectiveSelectedId,
  );

  const displayedForm =
    form || incidentToForm(selectedIncident);

  function updateField(event) {
    const { name, value } = event.target;

    setForm({
      ...displayedForm,
      [name]: value,
    });

    setSuccess("");
    setError("");
  }

  function handleIncidentSelection(event) {
    const newId = event.target.value;

    const newIncident = incidents.find(
      (incident) => String(incident.id) === newId,
    );

    setSelectedId(newId);
    setForm(incidentToForm(newIncident));
    setSuccess("");
    setError("");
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
          ...displayedForm,
          incident_code: displayedForm.incident_code
            .trim()
            .toUpperCase(),
          affected_vehicle_count: Number(
            displayedForm.affected_vehicle_count,
          ),
          agency_id: Number(
            displayedForm.agency_id,
          ),
        },
      );

      setForm(incidentToForm(updatedIncident));

      setSuccess(
        `Incident ${updatedIncident.incident_code} was updated successfully.`,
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
          <p className="eyebrow">
            HW5 update operation
          </p>

          <h2>Update Transit Incident</h2>

          <p className="muted">
            Select an incident and update its fields through
            the Redux Axios async thunk.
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
            <div
              className="message error-message"
              role="alert"
            >
              {error}
            </div>
          )}

          {incidents.length === 0 ? (
            <div className="empty-state">
              <h3>No incidents are available</h3>
              <p>
                Create an incident before using this page.
              </p>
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
                    {incident.incident_code}:{" "}
                    {incident.incident_title}
                  </option>
                ))}
              </select>

              <label htmlFor="update-incident-code">
                Incident code
              </label>

              <input
                id="update-incident-code"
                name="incident_code"
                value={displayedForm.incident_code}
                onChange={updateField}
                pattern="[A-Za-z0-9-]+"
                minLength="5"
                maxLength="20"
                required
              />

              <label htmlFor="update-title">
                Incident title
              </label>

              <input
                id="update-title"
                name="incident_title"
                value={displayedForm.incident_title}
                onChange={updateField}
                maxLength="200"
                required
              />

              <label htmlFor="update-route">
                Route number
              </label>

              <input
                id="update-route"
                name="route_number"
                value={displayedForm.route_number}
                onChange={updateField}
                maxLength="20"
                required
              />

              <label htmlFor="update-email">
                Submitter email
              </label>

              <input
                id="update-email"
                name="submitter_email"
                type="email"
                value={displayedForm.submitter_email}
                onChange={updateField}
                maxLength="255"
                required
              />

              <label htmlFor="update-category">
                Category
              </label>

              <select
                id="update-category"
                name="category"
                value={displayedForm.category}
                onChange={updateField}
              >
                <option>Service Delay</option>
                <option>Vehicle Breakdown</option>
                <option>Traffic Collision</option>
                <option>Safety Incident</option>
              </select>

              <label htmlFor="update-vehicle-count">
                Affected vehicle count
              </label>

              <input
                id="update-vehicle-count"
                name="affected_vehicle_count"
                type="number"
                min="0"
                max="1000"
                value={
                  displayedForm.affected_vehicle_count
                }
                onChange={updateField}
                required
              />

              <label htmlFor="update-agency">
                Responsible transit agency
              </label>

              <select
                id="update-agency"
                name="agency_id"
                value={displayedForm.agency_id}
                onChange={updateField}
                required
              >
                {agencies.length === 0 ? (
                  <option value="">
                    No transit agencies available
                  </option>
                ) : (
                  agencies.map((agency) => (
                    <option
                      key={agency.id}
                      value={agency.id}
                    >
                      {agency.agency_name} —{" "}
                      {agency.service_area}
                    </option>
                  ))
                )}
              </select>

              <label htmlFor="update-description">
                Description
              </label>

              <textarea
                id="update-description"
                name="description"
                value={displayedForm.description}
                onChange={updateField}
                minLength="26"
                maxLength="5000"
                rows="6"
                required
              />

              <button
                className="primary-button"
                type="submit"
                disabled={
                  submitting ||
                  !effectiveSelectedId ||
                  agencies.length === 0
                }
              >
                {submitting
                  ? "Updating..."
                  : "Update incident"}
              </button>
            </form>
          )}
        </section>
      </main>
    </>
  );
}


export default UpdateRecord;