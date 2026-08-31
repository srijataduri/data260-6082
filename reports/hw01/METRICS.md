# Homework 1 Non-Determinism Metrics

## Experiment Configuration

- Model: `qwen3:8b`
- Fixed input: `reports/hw01/cases/nondeterminism_input.json`
- Runs at temperature 0.0: 20
- Runs at temperature 0.7: 20
- Total runs: 40
- Raw results: `reports/hw01/raw/nondeterminism_runs.json`
- Generated metrics: `reports/hw01/raw/nondeterminism_metrics.json`

## Fixed Input

**Title:** Route 22 Service Delay

**Content:** Route 22 buses are delayed near downtown because road construction is blocking one lane and increasing travel time.

## Tag Metrics

| Metric | Temperature 0.0 | Temperature 0.7 |
|---|---|---|
| Number of runs | 20 | 20 |
| Distinct tag sets | 1 | 10 |
| Tags appearing in all 20 runs | `publictransportdisruption`, `roadconstructionimpact`, `route22delays` | None |
| Tags appearing in exactly one run | None | `downtown lane closure`, `downtown traffic congestion`, `lane closure impact`, `public transit delay`, `public transit disruption`, `route 22 delays`, `route 22 traffic disruption`, `route 22 transit delay`, `single lane blockage`, `traffic lane blockage`, `travel time increase` |

## Latency Metrics

All latency values are pipeline latency in milliseconds.

| Metric | Temperature 0.0 | Temperature 0.7 |
|---|---:|---:|
| p50 latency | 195499.72 ms | 250721.59 ms |
| p95 latency | 272581.40 ms | 369769.08 ms |
| p99 latency | 280784.76 ms | 379247.06 ms |

## Interpretation

At temperature 0.0, all 20 runs produced the same tag set. In this experiment, two users submitting the same input at temperature 0.0 would receive the same three tags.

At temperature 0.7, the pipeline produced 10 distinct tag sets across 20 runs, and no individual tag appeared in every run. Two users submitting the same input at temperature 0.7 could therefore receive different but still relevant descriptions of the Route 22 delay.

Run-to-run variation is acceptable when tags are being used for brainstorming, search discovery, or suggesting alternative descriptions of a transit incident. Different relevant tags can help users discover different aspects of the same event.

Run-to-run variation is not acceptable when the output determines a safety-critical incident classification, emergency response priority, or automatic service suspension. Those decisions require consistent rules, validation, and human oversight.

## Latency Interpretation

Temperature 0.7 had higher measured latency than temperature 0.0 at p50, p95, and p99. The median pipeline latency increased from 195499.72 ms to 250721.59 ms. These measurements describe this local Mac and model configuration and should not be assumed to apply to every computer.