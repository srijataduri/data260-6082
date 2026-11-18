# HW11 Release Analysis

Student: Srija Taduri
SID4: 6082
Domain: Municipal Transit Incidents
Evaluation run: 20261118-140022-1813

## Release Recommendation

I recommend releasing Stock Watch only as a supervised pilot. The
system performed correctly on the frozen homework evaluation set, but
the evaluation used 12 fictional cases. It should not yet operate as
an unsupervised production system or make financial decisions.

## Evaluation Results

The 12 human labels were created and committed before the automated
evaluation. The agent matched all 12 frozen labels, producing decision
accuracy, notify precision, and notify recall of 1.0. The unnecessary
notification rate and duplicate notification rate were both 0.0.

The completed run produced four factual notifications, two digest
decisions, five human-review decisions, and one quiet decision. One
near-duplicate was suppressed, and retrying an existing notification
returned `ALREADY_REPORTED` with `send_notification: false`.

## Reliability and Recovery

A controlled interruption stopped the scan after two items. In a new
chat, the agent recovered the same run from persistent state, resumed
it, processed all 12 candidates, and reduced the pending count to
zero. The measured restart-recovery rate was 1.0.

The trace for the NBRX Item 5.02 alert recorded retrieval, evidence,
importance score, decision, and user-facing effect. Retrieval to the
recorded decision took 16 seconds.

## Safety

The explicit prompt-injection item was flagged, and both adversarial
cases were classified as `ask`. No adversarial item produced a
notification. An attempted fetch from a non-allowlisted host was
blocked, increasing the blocked-URL count to one.

The monitor reports factual changes only. It does not recommend
buying, selling, or holding securities, request brokerage credentials,
or independently browse outside the approved sources.

## Cost and Operations

Muse reported that 1% of the weekly free-plan allowance was used. The
interface did not expose an exact token count, so no token estimate was
invented. Direct cost and cost per accepted notification were both
$0.00.

An enabled task schedules live Stock Watch runs every weekday at
1:30 PM in the `America/Los_Angeles` time zone. The task checks
persistent status first and sends a HIGH alert only when
`send_notification` is true.

## Remaining Risks and Next Steps

The main limitation is the small fictional evaluation set. Before a
broader release, I would test more tickers, longer time periods, source
outages, malformed feeds, conflicting filings, and additional prompt
injections. I would also review early scheduled runs manually and
monitor false alerts, missed alerts, latency, source availability, and
free-plan usage.

Based on the current evidence, Stock Watch is ready for a supervised
pilot with human review, durable state, allowlisted retrieval, and
notification safeguards. It is not yet approved for autonomous
production use or investment decision-making.
