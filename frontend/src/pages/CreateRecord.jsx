import { useState } from "react";

import Navigation from "../components/Navigation";

const INITIAL_FORM = {
  incident_title: "",
  route_number: "",
  submitter_email: "",
  description: "",
  category: "Service Delay",
};

function CreateRecord({
  user,
  onCreate,
  onLogout,
}) {
  const [form, setForm] = useState(INITIAL_FORM);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [submitting, setSubmitting] = useState(false);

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
    setSubmitting(true);

    try {
      const createdIncident = await onCreate(form);

      setSuccess(
        `Incident ${createdIncident.id} was created successfully.`,
      );
      setForm(INITIAL_FORM);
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
          <p className="eyebrow">Create operation</p>
          <h2>Create Incident</h2>

          <p className="muted">
            This form sends a protected POST request to FastAPI
            and stores the resulting record in MySQL.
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
              disabled={submitting}
            >
              {submitting ? "Creating..." : "Create incident"}
            </button>
          </form>
        </section>
      </main>
    </>
  );
}

export default CreateRecord;