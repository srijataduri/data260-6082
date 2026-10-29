import { useState } from "react";

import {
  runBikeCostAgent,
} from "../api";
import Navigation from "../components/Navigation";


const OFFICIAL_PRICING_URL =
  "https://lyftbikes.com/pricing";


function readableObservation(value) {
  if (!value) {
    return "";
  }

  if (value.length <= 320) {
    return value;
  }

  return `${value.slice(0, 320)}...`;
}


function BikeCostAgent({ user, onLogout }) {
  const [csvFile, setCsvFile] = useState(null);
  const [pricingUrl, setPricingUrl] = useState(
    OFFICIAL_PRICING_URL,
  );
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [running, setRunning] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setResult(null);

    if (!csvFile) {
      setError("Select one scenario CSV file.");
      return;
    }

    setRunning(true);

    try {
      const response = await runBikeCostAgent(
        csvFile,
        pricingUrl,
      );

      setResult(response);
    } catch (requestError) {
      setError(
        requestError.message
        || "The agent could not complete the request.",
      );
    } finally {
      setRunning(false);
    }
  }

  return (
    <>
      <Navigation
        user={user}
        onLogout={onLogout}
      />

      <main className="page-shell bike-agent-page">
        <section className="page-heading">
          <div>
            <p className="eyebrow">
              HW7 framework-based ReAct exercise
            </p>
            <h2>Bike Cost Recommendation Agent</h2>
            <p className="muted">
              Upload a 500-row Bay Wheels scenario and
              compare monthly membership with
              pay-per-use pricing.
            </p>
          </div>
        </section>

        <section className="card bike-agent-form">
          <h3>Run Cost Analysis</h3>

          <form onSubmit={handleSubmit}>
            <label htmlFor="scenario_csv">
              Scenario CSV
            </label>

            <input
              id="scenario_csv"
              type="file"
              accept=".csv,text/csv"
              onChange={(event) => {
                setCsvFile(
                  event.target.files?.[0] || null,
                );
                setError("");
              }}
              required
            />

            <label htmlFor="pricing_url">
              Official pricing URL
            </label>

            <input
              id="pricing_url"
              type="url"
              value={pricingUrl}
              onChange={(event) => {
                setPricingUrl(event.target.value);
                setError("");
              }}
              required
            />

            <button
              className="primary-button"
              type="submit"
              disabled={running}
            >
              {running
                ? "Running five-step agent..."
                : "Run Recommendation"}
            </button>
          </form>

          {error && (
            <div
              className="message error-message"
              role="alert"
            >
              {error}
            </div>
          )}
        </section>

        {running && (
          <section className="card agent-loading">
            <h3>Agent is running</h3>
            <p>
              Reading the CSV, retrieving official
              policy passages, calculating costs, and
              preparing the recommendation.
            </p>
          </section>
        )}

        {result && (
          <>
            <section className="card recommendation-card">
              <p className="eyebrow">
                Final recommendation
              </p>
              <h3>{result.decision}</h3>
              <p>{result.final_answer}</p>

              <div className="cost-grid">
                <article>
                  <span>Pay per use</span>
                  <strong>
                    $
                    {result.cost_summary
                      .pay_per_use_total
                      .toFixed(2)}
                  </strong>
                </article>

                <article>
                  <span>Membership</span>
                  <strong>
                    $
                    {result.cost_summary
                      .membership_total
                      .toFixed(2)}
                  </strong>
                </article>

                <article>
                  <span>Break-even</span>
                  <strong>
                    {result.cost_summary
                      .break_even_rides}
                    {" "}rides
                  </strong>
                </article>

                <article>
                  <span>Source rows</span>
                  <strong>
                    {result.cost_summary.source_rows}
                  </strong>
                </article>
              </div>
            </section>

            <section className="agent-detail-grid">
              <article className="card">
                <h3>Execution Summary</h3>

                <dl className="agent-metrics">
                  <div>
                    <dt>Framework</dt>
                    <dd>{result.framework}</dd>
                  </div>
                  <div>
                    <dt>Model</dt>
                    <dd>{result.model}</dd>
                  </div>
                  <div>
                    <dt>Steps</dt>
                    <dd>{result.step_count}</dd>
                  </div>
                  <div>
                    <dt>Total time</dt>
                    <dd>
                      {result.total_time_ms.toFixed(2)}
                      {" "}ms
                    </dd>
                  </div>
                  <div>
                    <dt>Stop reason</dt>
                    <dd>{result.stop_reason}</dd>
                  </div>
                </dl>
              </article>

              <article className="card">
                <h3>Pricing Citation</h3>
                <p>
                  <a
                    href={result.pricing_url}
                    target="_blank"
                    rel="noreferrer"
                  >
                    {result.pricing_url}
                  </a>
                </p>
                <p className="muted">
                  Captured:{" "}
                  {result.pricing_captured_utc}
                </p>
                <p className="hash-text">
                  SHA-256: {result.pricing_sha256}
                </p>
              </article>
            </section>

            <section className="card">
              <h3>Weekly Cost Breakdown</h3>

              <div className="table-scroll">
                <table className="weekly-table">
                  <thead>
                    <tr>
                      <th>Week</th>
                      <th>Projected rides</th>
                      <th>Average minutes</th>
                      <th>Pay-per-use spend</th>
                    </tr>
                  </thead>
                  <tbody>
                    {result.weekly_breakdown.map(
                      (week) => (
                        <tr key={week.week}>
                          <td>{week.week}</td>
                          <td>{week.ride_count}</td>
                          <td>
                            {
                              week
                                .average_duration_minutes
                            }
                          </td>
                          <td>
                            ${week.spend.toFixed(2)}
                          </td>
                        </tr>
                      ),
                    )}
                  </tbody>
                </table>
              </div>
            </section>

            <section className="card">
              <h3>Tool Timeline</h3>

              <ol className="tool-timeline">
                {result.timeline.map(
                  (item, index) => (
                    <li
                      key={`${item.type}-${index}`}
                      className={item.type}
                    >
                      <strong>
                        {item.type === "tool_call"
                          ? "CALL"
                          : "OBSERVE"}
                        : {item.tool}
                      </strong>

                      <pre>
                        {item.type === "tool_call"
                          ? JSON.stringify(
                              item.input,
                              null,
                              2,
                            )
                          : readableObservation(
                              item.output,
                            )}
                      </pre>
                    </li>
                  ),
                )}
              </ol>
            </section>
          </>
        )}
      </main>
    </>
  );
}


export default BikeCostAgent;
