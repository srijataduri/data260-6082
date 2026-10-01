import { useEffect, useState } from "react";
import { useDispatch, useSelector } from "react-redux";

import Navigation from "../components/Navigation";
import {
  addAgency,
  editAgency,
  fetchAgencies,
  removeAgency,
} from "../store/agenciesSlice";


const EMPTY_FORM = {
  agency_name: "",
  service_area: "",
  contact_email: "",
};


function Agencies({ user, onLogout }) {
  const dispatch = useDispatch();

  const agencies = useSelector(
    (state) => state.agencies.items,
  );
  const status = useSelector(
    (state) => state.agencies.status,
  );

  const [selectedId, setSelectedId] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (status === "idle") {
      dispatch(fetchAgencies(100));
    }
  }, [dispatch, status]);

  function updateField(event) {
    const { name, value } = event.target;

    setForm((currentForm) => ({
      ...currentForm,
      [name]: value,
    }));

    setError("");
    setSuccess("");
  }

  function resetForm() {
    setSelectedId(null);
    setForm(EMPTY_FORM);
  }

  function beginUpdate(agency) {
    setSelectedId(agency.id);
    setForm({
      agency_name: agency.agency_name,
      service_area: agency.service_area,
      contact_email: agency.contact_email,
    });
    setError("");
    setSuccess("");
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setSuccess("");
    setSubmitting(true);

    try {
      if (selectedId === null) {
        const createdAgency = await dispatch(
          addAgency(form),
        ).unwrap();

        setSuccess(
          `Agency ${createdAgency.agency_name} was created successfully.`,
        );
      } else {
        const updatedAgency = await dispatch(
          editAgency({
            agencyId: selectedId,
            agency: form,
          }),
        ).unwrap();

        setSuccess(
          `Agency ${updatedAgency.agency_name} was updated successfully.`,
        );
      }

      resetForm();
    } catch (requestError) {
      setError(requestError);
    } finally {
      setSubmitting(false);
    }
  }

  async function handleDelete(agency) {
    const confirmed = window.confirm(
      `Delete ${agency.agency_name}?`,
    );

    if (!confirmed) {
      return;
    }

    setError("");
    setSuccess("");

    try {
      await dispatch(removeAgency(agency.id)).unwrap();

      if (selectedId === agency.id) {
        resetForm();
      }

      setSuccess(
        `Agency ${agency.agency_name} was deleted successfully.`,
      );
    } catch (requestError) {
      setError(requestError);
    }
  }

  return (
    <>
      <Navigation user={user} onLogout={onLogout} />

      <main className="page-shell">
        <section className="page-heading">
          <div>
            <p className="eyebrow">
              HW5 related entity CRUD
            </p>
            <h2>Transit Agencies</h2>
          </div>
        </section>

        <section className="card form-card">
          <h3>
            {selectedId === null
              ? "Create Transit Agency"
              : "Update Transit Agency"}
          </h3>

          <p className="muted">
            Agencies are related to incidents through the
            agency_id foreign key.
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

          <form onSubmit={handleSubmit}>
            <label htmlFor="agency_name">
              Agency name
            </label>

            <input
              id="agency_name"
              name="agency_name"
              value={form.agency_name}
              onChange={updateField}
              minLength="2"
              maxLength="150"
              required
            />

            <label htmlFor="service_area">
              Service area
            </label>

            <input
              id="service_area"
              name="service_area"
              value={form.service_area}
              onChange={updateField}
              minLength="2"
              maxLength="200"
              required
            />

            <label htmlFor="contact_email">
              Contact email
            </label>

            <input
              id="contact_email"
              name="contact_email"
              type="email"
              value={form.contact_email}
              onChange={updateField}
              maxLength="255"
              required
            />

            <button
              className="primary-button"
              type="submit"
              disabled={submitting}
            >
              {submitting
                ? "Saving..."
                : selectedId === null
                  ? "Create agency"
                  : "Update agency"}
            </button>

            {selectedId !== null && (
              <button
                className="secondary-button"
                type="button"
                onClick={resetForm}
              >
                Cancel update
              </button>
            )}
          </form>
        </section>

        {status === "loading" ? (
          <section className="card">
            <p>Loading transit agencies...</p>
          </section>
        ) : agencies.length === 0 ? (
          <section className="card empty-state">
            <h3>No transit agencies are stored</h3>
          </section>
        ) : (
          <section className="record-grid">
            {agencies.map((agency) => (
              <article
                className="card record-card"
                key={agency.id}
              >
                <div className="record-header">
                  <span className="record-id">
                    Agency ID {agency.id}
                  </span>
                </div>

                <h3>{agency.agency_name}</h3>

                <dl>
                  <div>
                    <dt>Service area</dt>
                    <dd>{agency.service_area}</dd>
                  </div>

                  <div>
                    <dt>Contact</dt>
                    <dd>{agency.contact_email}</dd>
                  </div>
                </dl>

                <button
                  className="secondary-button"
                  type="button"
                  onClick={() => beginUpdate(agency)}
                >
                  Edit agency
                </button>

                <button
                  className="danger-button"
                  type="button"
                  onClick={() => handleDelete(agency)}
                >
                  Delete agency
                </button>
              </article>
            ))}
          </section>
        )}
      </main>
    </>
  );
}


export default Agencies;