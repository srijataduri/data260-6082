# DATA 260 Homework 10 Metrics

Student: Srija Taduri
SID4: 6082
Domain: Municipal Transit Incidents

## Part 1: Dashboard Summary

| Metric | Result | Data source |
|---|---:|---|
| Recent requests | 53 | `data/hw10/request_metrics.jsonl` |
| Cache hits | 1 | `data/hw10/request_metrics.jsonl` |
| Cache misses | 52 | `data/hw10/request_metrics.jsonl` |
| Semantic-cache hit rate | 1.89% | `data/hw10/request_metrics.jsonl` |
| Errors | 1 | `data/hw10/request_metrics.jsonl` |
| Error rate | 1.89% | `data/hw10/request_metrics.jsonl` |
| End-to-end p50 | 28.852 s | `data/hw10/request_metrics.jsonl` |
| End-to-end p95 | 40.785 s | `data/hw10/request_metrics.jsonl` |

The dashboard summary uses the last 24 hours of recorded request
metrics. The fixed latency experiment below uses a separate set of
50 confirmed cache misses.

## Part 2: Agent Evaluation

| Pipeline stage | Criterion | Score |
|---|---|---:|
| Planner | Plan quality | 5/5 |
| Writer | Writer helpfulness | 5/5 |
| Reviewer | Final-answer helpfulness | 5/5 |

| Comparison | Result |
|---|---:|
| Writer draft | 5/5 |
| Reviewer final answer | 5/5 |
| Final minus draft | 0 |

The final answer did not improve the Writer draft on the selected
1-5 scale, although the overall pipeline coordination was strong.

## Part 3: Human-versus-Judge Validation

| Metric | Result |
|---|---:|
| Evaluation cases | 20 |
| Judge runs | 3 |
| Total judge evaluations | 60 |
| Spearman correlation | 0.089856 |
| Mean absolute difference | 1.55 |
| Repeated comparisons | 40 |
| Changed repeated scores | 0 |
| Change rate | 0.000% |
| Cases with any score change | 0/20 |
| Trusted for independent deployment gating | No |

The judge was repeatable but had weak agreement with the frozen
human labels. Human review remains required.

## Part 4: Trace Examples

| Trace type | trace_id | Result |
|---|---|---|
| Cache hit | `e09c6ae3-b38f-474f-91a9-cdda0f017969` | Cache lookup only |
| Successful cache miss | `b7155380-4ba3-4d92-9db9-bcd2e2c6df6a` | Full agent pipeline |
| Controlled failure | `65c21809-6d75-4906-bb7e-c64efb7c7eaf` | Planner error recorded |

## Part 4: 50-Miss Latency Experiment

| Stage | p50 (ms) | p95 (ms) | Mean (ms) | % of miss E2E |
|---|---:|---:|---:|---:|
| Cache lookup | 405.932 | 621.929 | 447.771 | 0.760% |
| Planner | 7266.498 | 13585.625 | 7969.495 | 13.523% |
| Writer | 8340.627 | 12373.331 | 8389.253 | 14.235% |
| Reviewer | 8221.056 | 13944.996 | 8327.076 | 14.129% |
| Queue wait total | 44.005 | 75.301 | 52.916 | 0.090% |
| Evaluation | 34783.463 | 50430.105 | 33748.333 | 57.264% |

| End-to-end metric | Result |
|---|---:|
| Confirmed cache misses | 50/50 |
| Cache hits in experiment | 0 |
| Miss p50 | 61058.505 ms |
| Miss p95 | 88132.189 ms |
| Separate cache-hit latency | 10.501 ms |

Evaluation was the dominant latency contributor. The first
optimization target is to reduce synchronous judge work through
combined rubrics, a smaller validated judge, or asynchronous
evaluation.
