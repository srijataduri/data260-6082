# Homework 9 Metrics

**Student:** Srija Taduri
**SID4:** 6082
**Domain:** Municipal Transit Incidents
**Redis prefix:** `s6082`

## Part 1: Redis View Counter

| Metric | Result |
|---|---:|
| Incident accesses | 25 |
| Synchronization interval | 10 |
| Synchronization points | 10, 20 |
| Final Redis count | 25 |
| Final SQLite count | 20 |
| Prefixed Redis keys | Passed |

Redis records every access immediately. SQLite is synchronized every
ten accesses, so Redis ended at 25 while SQLite ended at 20.

## Part 2: Semantic Response Cache

| Metric | Result |
|---|---:|
| Similarity threshold | 0.85 |
| Queries | 10 |
| Cache hits | 6 |
| Cache misses | 4 |
| Paraphrase hits | 2 |
| Hit rate | 60.00% |
| Average cache-hit latency | 19.929 ms |
| Average pipeline latency | 19732.048 ms |
| Cached documents | 4 |

A cache hit uses local embedding and Redis lookup. A miss also runs the
Kafka Planner, Writer, Reviewer, and local Ollama pipeline.

## Part 3: Threshold Sweep

| Threshold | Hit rate | False-hit rate | Mean latency | Cost |
|---:|---:|---:|---:|---:|
| 0.75 | 50.00% | 5.00% | 9875.988 ms | 30 |
| 0.80 | 47.50% | 5.00% | 10368.791 ms | 31 |
| 0.85 | 35.00% | 0.00% | 12832.806 ms | 26 |
| 0.90 | 25.00% | 0.00% | 14804.018 ms | 30 |
| 0.95 | 25.00% | 0.00% | 14804.018 ms | 30 |

The cost model used one unit per miss and ten units per false hit.
Threshold 0.85 was selected because it had the lowest cost and no false
hits in the labeled evaluation.

## Part 3: Stale-Cache Invalidation

| Metric | Result |
|---|---:|
| Cached version | 1 |
| Updated database version | 2 |
| Stale hit demonstrated | Passed |
| Version mismatch detected | Passed |
| Documents invalidated | 1 |
| Miss after invalidation | Passed |
| Current answer recached | Passed |

Version checking prevents stale answers but adds version-lookup and
cache-management overhead.

## Part 4: Agent Variants

| Variant | Correct | Incorrect | Avg attempts | Avg latency |
|---|---:|---:|---:|---:|
| Baseline | 4 | 2 | 1.000 | 5006.256 ms |
| Evaluator Repair | 6 | 0 | 1.333 | 6492.279 ms |
| Lesson Memory | 3 | 3 | 1.000 | 6165.402 ms |
| Validated Improvement | 6 | 0 | 1.500 | 13843.488 ms |

| Additional check | Result |
|---|---|
| Controlled revision | Passed |
| Maximum two attempts | Passed |
| Lesson saved and reused | Passed |
| Previously correct validation retained | Passed |
| Held-out test unchanged | Passed |
| Reused lesson finished with PASS | Passed |

The limitation is that lesson memory did not improve every test case.
Evaluator Repair and Validated Improvement achieved the highest
accuracy with additional attempts and latency.
