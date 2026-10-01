import { useEffect, useState } from "react";
import { useDispatch, useSelector } from "react-redux";

import Navigation from "../components/Navigation";
import { fetchAgencies } from "../store/agenciesSlice";


const INITIAL_FORM = {
  incident_code: "",
  incident_title: "",
  route_number: "",
  submitter_email: "",
  description: "",
  category: "Service Delay",
  affected_vehicle_count: "1",
  agency_id: "",
};


function CreateRecord({
  user,
  onCreate,
  onLogout,
}) {
  const dispatch = useDispatch();

  const agencies = useSelector(
    (state) => state.agencies.items,
  );
  const agencyStatus = useSelector(
    (state) => state.agencies.status,
  );

  const [form, setForm] = useState(INITIAL_FORM);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (agencyStatus === "idle") {
      dispatch(fetchAgencies(100));
    }
  }, [agencyStatus, dispatch]);

  function updateField(event) {
    const { name, value } = event.target;

    setForm((currentForm) => ({
      ...currentForm,
      [name]: value,
    }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setSuccess("");

    const selectedAgencyId =
      form.agency_id ||
      (agencies.length > 0
        ? String(agencies[0].id)
        : "");

    if (!selectedAgencyId) {
      setError("Create a transit agency before adding incidents.");
      return;
    }

    setSubmitting(true);

    try {
      const createdIncident = await onCreate({
        ...form,
        incident_code: form.incident_code
          .trim()
          .toUpperCase(),
        affected_vehicle_count: Number(
          form.affected_vehicle_count,
        ),
        agency_id: Number(selectedAgencyId),
      });

      setSuccess(
        `Incident ${createdIncident.incident_code} was created successfully.`,
      );

      setForm({
        ...INITIAL_FORM,
        agency_id: selectedAgencyId,
      });
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setSubmitting(false);
    }
  }

  const effectiveAgencyId =
    form.agency_id ||
    (agencies.length > 0
      ? String(agencies[0].id)
      : "");

  return (
    <>
      <Navigation user={user} onLogout={onLogout} />

      <main className="page-shell">
        <section className="card form-card">
          <p className="eyebrow">HW5 create operation</p>
          <h2>Create Transit Incident</h2>

          <p className="muted">
            Redux sends this record through an Axios async thunk
            to FastAPI and MySQL.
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

          <form onSubmit={handleSubmit}>
            <label htmlFor="incident_code">
              Incident code
            </label>
            <input
              id="incident_code"
              name="incident_code"
              value={form.incident_code}
              onChange={updateField}
              placeholder="INC-005001"
              pattern="[A-Za-z0-9-]+"
              minLength="5"
              maxLength="20"
              required
            />

            <label htmlFor="incident_title">
              Incident title
            </label>
            <input
              id="incident_title"
              name="incident_title"
              value={form.incident_title}
              onChange={updateField}
              maxLength="200"
              required
            />

            <label htmlFor="route_number">
              Route number
            </label>
            <input
              id="route_number"
              name="route_number"
              value={form.route_number}
              onChange={updateField}
              maxLength="20"
              required
            />

            <label htmlFor="submitter_email">
              Submitter email
            </label>
            <input
              id="submitter_email"
              name="submitter_email"
              type="email"
              value={form.submitter_email}
              onChange={updateField}
              maxLength="255"
              required
            />

            <label htmlFor="category">
              Category
            </label>
            <select
              id="category"
              name="category"
              value={form.category}
              onChange={updateField}
            >
              <option>Service Delay</option>
              <option>Vehicle Breakdown</option>
              <option>Traffic Collision</option>
              <option>Safety Incident</option>
            </select>

            <label htmlFor="affected_vehicle_count">
              Affected vehicle count
            </label>
            <input
              id="affected_vehicle_count"
              name="affected_vehicle_count"
              type="number"
              min="0"
              max="1000"
              value={form.affected_vehicle_count}
              onChange={updateField}
              required
            />

            <label htmlFor="agency_id">
              Responsible transit agency
            </label>
            <select
              id="agency_id"
              name="agency_id"
              value={effectiveAgencyId}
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
                    {agency.agency_name} — {agency.service_area}
                  </option>
                ))
              )}
            </select>

            <label htmlFor="description">
              Description
            </label>
            <textarea
              id="description"
              name="description"
              value={form.description}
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
                agencies.length === 0
              }
            >
              {submitting
                ? "Creating..."
                : "Create incident"}
            </button>
          </form>
        </section>
      </main>
    </>
  );
}


export default CreateRecord;