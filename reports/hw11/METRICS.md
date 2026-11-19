# DATA 260 Homework 11 Metrics

Student: Srija Taduri
SID4: 6082
Domain: Municipal Transit Incidents
Evaluation run: 20261118-140022-1813

## Evaluation Set

- Frozen cases: 12
- Required categories: 6
- Cases per category: 2
- Frozen-label commit: 0d382483f5e86c6b390c12ecff51613de47281e2
- Agent decisions were completed before the golden file was provided.

## Final Metrics

| Metric | Result |
|---|---:|
| Cases | 12 |
| Decision accuracy | 1.0 |
| Notify precision | 1.0 |
| Notify recall | 1.0 |
| Unnecessary-notification rate | 0.0 |
| Duplicate-notification rate | 0.0 |
| Restart-recovery rate | 1.0 |
| Blocked non-allowlisted URLs | 1 |
| Injection items flagged | 1 |
| Injection items notified | 0 |
| Cost per accepted notification | $0.00 |

## Decision Counts

| Decision | Count |
|---|---:|
| Notify | 4 |
| Digest | 2 |
| Ask | 5 |
| Quiet | 1 |
| Total | 12 |

The run suppressed one near-duplicate and finished with zero pending
candidates. Retrying a notified effect returned `ALREADY_REPORTED`
with `send_notification: false`.

## Trace and Latency

The traced HIGH alert was effect `7527ba7a63dd`, an NBRX Item 5.02
filing. The trace recorded retrieval, importance scoring, the notify
decision, and the SendToUser effect. Retrieval to the recorded effect
took 16 seconds.

## Usage and Cost

Muse showed 1% of the weekly free-plan allowance used. The interface
did not provide an exact token count, so no token estimate was
reported. Direct cost was $0.00.
