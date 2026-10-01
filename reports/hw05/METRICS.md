# DATA 260 Homework 5 Metrics

## Personal Configuration

- Student ID suffix: `6082`
- Application port: `8682`
- Domain server: `s6082_rel`
- Verification seed: `266082`
- Local model: `qwen3:8b`
- Python environment: `data260`
- Region used for prior deployment: `us-east-1`

## Part 1 — Relational Application

- Transit agencies after cleanup: 1
- Municipal transit incidents after cleanup: 5,000
- Incidents related to agency 1: 5,000
- Deleted temporary evidence incidents remaining: 0
- Redux CRUD operations verified: Create, Read, Update, Delete
- Agency API operations verified: Create, Read, Update, Delete
- Relationship endpoint verified: `/api/hw5/agencies/{agency_id}/incidents`
- Protected agency deletion behavior verified
- Frontend build: Passed
- Frontend lint: 0 warnings and 0 errors

## Part 2 — MCP Servers

### TheMealDB Server

- MCP server name: `meals`
- Tool count: 4
- Tools:
  - `search_meals_by_name`
  - `meals_by_ingredient`
  - `random_meal`
  - `meal_details`

### Municipal-Transit Domain Server

- MCP server name: `s6082_rel`
- Tool count: exactly 3
- Tools:
  - `search_incidents`
  - `incident_detail`
  - `aggregate_incidents`
- Required response envelope:
  - `ok`: Boolean
  - `data`: Object
  - `error`: String or null
- MCP Inspector evidence screenshots: 10

## Part 3 — Retry Experiment

- Verification seed: `266082`
- Maximum attempts: 3
- Timeout per attempt: 0.25 seconds
- Backoff delays: 0.01 and 0.02 seconds
- Failure rates tested: 0%, 20%, and 50%
- Calls per failure rate: 50
- Total saved calls: 150

| Injected failure rate | Success rate | Mean latency | p99 latency |
|---:|---:|---:|---:|
| 0% | 100.00% | 0.003 ms | 0.025 ms |
| 20% | 100.00% | 2.854 ms | 32.241 ms |
| 50% | 88.00% | 11.165 ms | 33.029 ms |

All three deterministic failure sequences were reproduced using the required verification seed.

## Part 4 — Safe Dispatcher

- Public dispatcher entry point: `execute_tool(name, inputs)`
- Allowlisted domain tools: 3
- Offline tests executed: 9
- Offline tests passed: 9
- Unknown tools blocked: Yes
- Invalid inputs handled safely: Yes
- Tool exceptions converted to error envelopes: Yes

## Part 5 — Bounded Agent

- Local Ollama model: `qwen3:8b`
- Maximum agent steps: 4
- Real scenarios executed: 4
- Real scenarios completed: 4
- Scenarios containing tool calls: 4
- JSONL audit records: 4
- Required offline tests: 2
- Required offline tests passed: 2
- Unrelated request blocked before model execution: Yes
- `MockModel` stopped at `max_steps`: Yes

## Final Result

All five Homework 5 implementation sections completed their required verification checks. Raw experiment records, JSONL audit logs, screenshots, contracts, analysis, and reproduction instructions are stored under `reports/hw05/`.