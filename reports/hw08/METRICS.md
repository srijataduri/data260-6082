# Homework 8 Metrics

## Part 1: Kafka Request/Response

### Configuration

| Item | Value |
|---|---|
| Domain | Municipal Transit Incidents |
| Primary entity | Incident |
| Prefix | `s6082` |
| API port | `8682` |
| Request topic | `s6082_entity_requests` |
| Response topic | `s6082_entity_responses` |
| Worker storage | In-memory Python dictionary |
| Entity ID | UUID |

### Results

| Check | Result |
|---|---|
| Kafka container healthy | Passed |
| Worker consumer ready | Passed |
| FastAPI service started | Passed |
| `CREATE_INCIDENT` | Passed |
| `GET_INCIDENT` | Passed |
| UUID generated | Passed |
| Entity retrieved | Passed |
| Correlation ID preserved | Passed |
| Missing entity rejected | Passed |
| Unknown operation rejected | Passed |
| Invalid data rejected | Passed |
| Offset committed after response | Passed |
| Complete message flow saved | Passed |

The same correlation ID was preserved for the complete
`CREATE_INCIDENT` and `GET_INCIDENT` demonstration. The worker
published its response before committing the consumed request offset.

## Part 2: Multi-Agent Kafka Pipeline

### Topic Configuration

| Topic | Partitions | Purpose |
|---|---:|---|
| `s6082_inbox` | 1 | Incoming questions |
| `s6082_tasks` | 2 | Planner output |
| `s6082_drafts` | 1 | Writer output |
| `s6082_final` | 1 | Reviewer output |

### Agent Results

| Agent | Input | Output | Messages processed |
|---|---|---|---:|
| Planner | `s6082_inbox` | `s6082_tasks` | 1 |
| Writer | `s6082_tasks` | `s6082_drafts` | 1 |
| Reviewer | `s6082_drafts` | `s6082_final` | 1 |

| Metric | Result |
|---|---|
| Separate agent processes | 3/3 |
| Local model | `qwen3:8b` |
| Final status | `approved` |
| Final answer returned | Passed |
| Correlation ID preserved | Passed |
| Heartbeat errors after correction | 0 |
| Duplicate processing after correction | 0 |

## Part 3: Reliability and Ordering

### Failure and Recovery Results

| Experiment | Metric | Result |
|---|---|---|
| Duplicate delivery | Messages delivered | 2 |
| Duplicate delivery | Business actions | 1 |
| Duplicate delivery | Duplicates suppressed | 1 |
| Worker death | Same offset redelivered | Passed |
| Worker death | Correlation ID preserved | Passed |
| Worker death | Manual commit after recovery | Passed |
| Poison message | Retry attempts | 3/3 |
| Poison message | Dead-letter publication | Passed |
| Poison message | Dead-letter correlation preserved | Passed |

### Ordering Results

| Metric | Unkeyed | Keyed |
|---|---:|---:|
| Messages | 20 | 20 |
| Writer processes configured | 2 | 2 |
| Partitions used | 2 | 1 |
| Order preserved | No | Yes |
| Ordered positions | Not 20/20 | 20/20 |

The ordering workload used `VERIFY_SEED=266082`. The unkeyed run used
both partitions and produced cross-partition reordering. The keyed run
placed all messages with the same key into one partition and preserved
all sequence positions from 0 through 19.
