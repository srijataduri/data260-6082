import { useEffect, useState } from "react";

import Navigation from "../components/Navigation";

function Home({
  user,
  incidents,
  refreshIncidents,
  onLogout,
}) {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    async function loadRecords() {
      setError("");
      setLoading(true);

      try {
        await refreshIncidents();
      } catch (requestError) {
        setError(requestError.message);
      } finally {
        setLoading(false);
      }
    }

    loadRecords();
  }, [refreshIncidents]);

  return (
    <>
      <Navigation user={user} onLogout={onLogout} />

      <main className="page-shell">
        <section className="page-heading">
          <div>
            <p className="eyebrow">Protected database records</p>
            <h2>Transit Incidents</h2>
          </div>

          <button
            className="secondary-button"
            type="button"
            onClick={() => {
              refreshIncidents().catch((requestError) => {
                setError(requestError.message);
              });
            }}
          >
            Refresh
          </button>
        </section>

        {error && (
          <div className="message error-message" role="alert">
            {error}
          </div>
        )}

        {loading ? (
          <section className="card">
            <p>Loading incidents...</p>
          </section>
        ) : incidents.length === 0 ? (
          <section className="card empty-state">
            <h3>No incidents are currently stored</h3>
            <p>
              Use the Create page to add the first MySQL record.
            </p>
          </section>
        ) : (
          <section className="record-grid">
            {incidents.map((incident) => (
              <article className="card record-card" key={incident.id}>
                <div className="record-header">
                  <span className="record-id">
                    ID {incident.id}
                  </span>
                  <span className="category-badge">
                    {incident.category}
                  </span>
                </div>

                <h3>{incident.incident_title}</h3>

                <dl>
                  <div>
                    <dt>Route</dt>
                    <dd>{incident.route_number}</dd>
                  </div>
                  <div>
                    <dt>Submitted by</dt>
                    <dd>{incident.submitter_email}</dd>
                  </div>
                  <div>
                    <dt>Related notes</dt>
                    <dd>{incident.notes.length}</dd>
                  </div>
                </dl>

                <p>{incident.description}</p>
              </article>
            ))}
          </section>
        )}
      </main>
    </>
  );
}

export default Home;