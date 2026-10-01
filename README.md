# DATA 260 Homework Repository

Repository: [data260-6082](https://github.com/srijataduri/data260-6082)

This repository contains shared application code and separate homework evidence for DATA 260. The same application is extended during each homework assignment.

## Personal Configuration

* SID4: 6082
* PORT_BASE: 8682
* PREFIX: s6082
* SEED: 6082
* VERIFY_SEED: 266082
* DOMAIN_ID: 2
* Assigned domain: Municipal transit incidents
* Local model: `qwen3:8b`
* Python: 3.12
* Hardware: Apple Silicon MacBook Air with 16 GB RAM

# Homework 1

## Homework 1 Components

* Domain-specific HTML form
* JavaScript validation and JSON processing
* Local Docker deployment using Nginx
* Planner and Reviewer agents using local Ollama
* Deterministic finalization step
* Forty-run non-determinism experiment
* Reusable model adapter at `src/model_client.py`
* Interactive client with token accounting and `/stats`
* AWS ECS deployment evidence

## Homework 1 Repository Layout

```text
code/                     Shared application code
src/                      Shared model adapter
reports/hw01/             Homework 1 report and evidence
reports/hw01/cases/       Fixed experiment inputs
reports/hw01/raw/         Machine-readable raw results
reports/hw01/screenshots/ Homework 1 screenshots
```

# Homework 2

Homework 2 extends the municipal transit incident application created in Homework 1.

## Homework 2 Components

* Responsive mobile layout at a 375-pixel viewport
* Loading, empty, error, and success interface states
* FastAPI create, update, delete, list, and search operations
* LangGraph Supervisor, Planner, and Reviewer nodes
* Shared `AgentState`
* Conditional routing between workflow nodes
* Planner-to-Reviewer correction loop
* Pydantic validation for summaries and tags
* Fixed-input classification experiment
* Retry-ceiling comparison
* Adversarial-input experiment
* Machine-readable JSON experiment results

## Homework 2 Repository Layout

```text
code/agent_graph/          LangGraph state, schemas, nodes, router, and workflow
code/hw2_graph.py          Command-line workflow demonstration
code/main.py               FastAPI application
code/run_hw2_experiments.py
                           Repeatable Homework 2 experiments
code/web_application/      HTML, CSS, and JavaScript application
reports/hw02/report.pdf    Homework 2 report
reports/hw02/raw/          Machine-readable experiment results
reports/hw02/screenshots/  Code and output screenshots
reports/hw02/METRICS.md    Experiment metrics
reports/hw02/RUN_LOG.txt   Commands and recorded results
reports/hw02/AI_USE.md     AI-use disclosure
reports/hw02/reproducible_run_instructions.md
                           Reproduction instructions
reports/hw02/verification.json
                           Homework 2 verification results
```

## Run the Homework 2 Web Application

Activate the Conda environment and install the dependencies:

```bash
conda activate data260
python -m pip install -r requirements.txt
```

Confirm that Ollama and the required model are available:

```bash
ollama list
```

Start the application:

```bash
python code/main.py
```

Open the application at:

```text
http://127.0.0.1:8682
```

## Run the LangGraph Workflow

Run the normal workflow:

```bash
python code/hw2_graph.py
```

Run the strict workflow to demonstrate the correction loop:

```bash
python code/hw2_graph.py --strict
```

## Run the Homework 2 Experiments

Run the fixed-input classification experiment:

```bash
caffeinate -i python code/run_hw2_experiments.py classification
```

Run the experiment with a retry ceiling of 2:

```bash
caffeinate -i python code/run_hw2_experiments.py ceiling2
```

Run the experiment with a retry ceiling of 10:

```bash
caffeinate -i python code/run_hw2_experiments.py ceiling10
```

Run the adversarial experiment:

```bash
caffeinate -i python code/run_hw2_experiments.py adversarial
```

Completed experiment records are saved in `reports/hw02/raw/`. If an experiment is interrupted, running the same command again resumes from the existing records instead of repeating completed runs.

## Homework 2 Results

| Experiment                 | Successful Runs | Completion Rate | Ceiling Hits |  Mean Latency |
| -------------------------- | --------------: | --------------: | -----------: | ------------: |
| Fixed-input classification |           30/30 |            100% |            0 |  77,973.52 ms |
| Retry ceiling 2            |            0/20 |              0% |           20 | 114,998.37 ms |
| Retry ceiling 10           |           20/20 |            100% |            0 | 182,663.77 ms |
| Adversarial input          |             1/5 |             20% |            2 | 263,936.25 ms |

Two adversarial runs timed out after exceeding the local model’s 300-second request limit. The observed results are reported without alteration.

# Homework 3

Homework 3 extends the municipal transit incident application with authentication, session management, and a retrieval-only RAG comparison.

## Homework 3 Components

* FastAPI login and logout routes
* Protected dashboard requiring an authenticated session
* Starlette session middleware
* Secure, HttpOnly, and SameSite session-cookie attributes
* Two-minute idle-session timeout
* Jinja2 templates for the home, login, and dashboard pages
* Municipal-transit PDF corpus exceeding 200 KB
* Token, semantic, and sentence-window chunking strategies
* LlamaIndex `VectorStoreIndex` and in-memory `SimpleVectorStore`
* Sentence-transformer embeddings with 384 dimensions
* Top-three retrieval comparison using five committed questions
* Source recall, evidence recall, cosine similarity, chunk-size, and latency measurements
* Confident false-positive analysis
* Retrieval-only evaluation with no answer-generation model

## Homework 3 Repository Layout

```text
code/main.py                         FastAPI application
code/routers/auth.py                 Authentication and session routes
code/templates/                      Home, login, and dashboard templates
code/hw3_retrieval/warmup.py         Tiny Shakespeare chunking warm-up
code/hw3_retrieval/build_manifest.py Corpus manifest generator
code/hw3_retrieval/run_comparison.py Retrieval comparison experiment
code/verify_hw03.py                  Homework 3 verification script
reports/hw03/corpus/                 Municipal-transit PDF corpus
reports/hw03/raw/                    Machine-readable retrieval results
reports/hw03/screenshots/            Authentication and retrieval screenshots
reports/hw03/report.pdf              Homework 3 final report
reports/hw03/METRICS.md              Retrieval metrics and analysis
reports/hw03/RUN_LOG.txt             Recorded experiment output
reports/hw03/AI_USE.md               AI-use disclosure
reports/hw03/questions.yaml          Committed evaluation questions
reports/hw03/SOURCES.md              Corpus source information
reports/hw03/reproducible_run_instructions.md
                                     Reproduction instructions
reports/hw03/verification.json       Homework 3 verification results

```

# Homework 4

Homework 4 extends the municipal transit incident application with protected relational CRUD operations, database performance experiments, and generated-answer RAG evaluation.

## Homework 4 Components

* React interface for authenticated incident management
* FastAPI and SQLAlchemy integration with MySQL
* Protected create, read, update, and delete operations
* Deterministic database containing 5,000 incidents and 200 incident notes
* N+1 query comparison at page sizes 10, 50, and 200
* Optimized loading using one SQL statement per request
* Category-index experiment using MySQL `EXPLAIN`
* Five-document municipal-transit RAG corpus
* No-RAG, basic-RAG, and engineered-RAG variants
* Six evaluation question types, including an unanswerable question
* Engineered-RAG `top_k` comparison using values 1, 3, and 5
* Answer accuracy, grounded rate, refusal accuracy, latency, token usage, and source-recall measurements
* Automated verification covering eight implementation areas

## Homework 4 Repository Layout

```text
code/hw4_backend/                    Authentication, CRUD, database, and benchmark code
code/verify_hw04.py                  Homework 4 verification script
frontend/                            React incident-management interface
reports/hw04/corpus/                 Municipal-transit RAG documents
reports/hw04/raw/                    Machine-readable experiment results
reports/hw04/screenshots/            Application and experiment evidence
reports/hw04/report.pdf              Homework 4 final report
reports/hw04/METRICS.md              Experiment metrics and analysis
reports/hw04/RUN_LOG.txt             Commands and recorded results
reports/hw04/AI_USE.md               AI-use disclosure
reports/hw04/questions.yaml          Committed evaluation questions
reports/hw04/reproducible_run_instructions.md
                                     Reproduction instructions
reports/hw04/verification.json       Homework 4 verification results
```

## Homework 4 Results

* Database seed: 5,000 incidents and 200 incident notes
* N+1 SQL statements: 11, 51, and 201 for page sizes 10, 50, and 200
* Optimized SQL statements: 1 for every tested page size
* Benchmark measurements: 180
* Index access type improved from `ALL` to `ref`
* Estimated examined rows decreased from 4,996 to 1,249
* RAG evaluation records: 30
* Engineered-RAG refusal accuracy at `top_k = 3`: 100%
* Automated verification: 8/8 checks passed

## Verify Homework 4

```bash
PYTHONPATH=.:code python code/verify_hw04.py
npm --prefix frontend run lint
npm --prefix frontend run build
git diff --check
```

The final Homework 4 report is available at [`reports/hw04/report.pdf`](reports/hw04/report.pdf).


# Homework 5

Homework 5 extends the Municipal Transit Incident Manager with related relational data, Redux Toolkit state management, MCP servers, reproducible retry experiments, a safe tool dispatcher, and a bounded local-model agent.

## Homework 5 Components

- Related `transit_agencies` table with incident foreign keys
- Unique incident codes and affected-vehicle counts
- Protected CRUD operations for agencies and incidents
- Agency-to-incident relationship endpoint
- Protected deletion when an agency still has incidents
- Redux Toolkit stores for incident and agency state
- Four-tool TheMealDB MCP server
- Three-tool `s6082_rel` municipal-transit MCP server
- Standard `ok`, `data`, and `error` response envelopes
- Timeout and bounded exponential-backoff retry policy
- Reproducible testing at 0%, 20%, and 50% failure rates
- Safe allowlisted `execute_tool(name, inputs)` dispatcher
- Offline dispatcher tests for valid and invalid inputs
- Domain safety rule for municipal-transit analysis
- Bounded Ollama `qwen3:8b` agent with `max_steps`
- JSONL audit logging for agent activity
- Real and offline agent scenarios
- Automated final verification

## Homework 5 Repository Layout

~~~text
code/hw5_backend/                    Database migration and agency API
code/hw5_mcp/meals_server.py         Four-tool TheMealDB MCP server
code/hw5_mcp/s6082_rel_server.py     Three-tool domain MCP server
code/hw5_mcp/retry_policy.py         Timeout and retry implementation
code/hw5_mcp/run_retry_experiment.py Reproducible 150-call experiment
code/hw5_mcp/safe_dispatcher.py      Allowlisted tool entry point
code/hw5_mcp/bounded_agent.py        Safe bounded Ollama agent
code/hw5_mcp/test_safe_dispatcher.py Offline dispatcher tests
code/hw5_mcp/test_bounded_agent.py   Offline safety and max-step tests
code/hw5_mcp/run_agent_scenarios.py  Four real Ollama scenarios
code/verify_hw05.py                  Automated final verification
frontend/src/store/                  Redux Toolkit store and slices
reports/hw05/raw/                    Machine-readable results
reports/hw05/screenshots/            Application and tool evidence
reports/hw05/report.pdf              Homework 5 final report
reports/hw05/METRICS.md              Final metrics
reports/hw05/TOOL_CONTRACTS.md       Domain tool contracts
reports/hw05/PART3_ANALYSIS.md       Retry analysis
reports/hw05/REFLECTION.md           200–300-word reflection
reports/hw05/AI_USE.md               AI-use disclosure
reports/hw05/RUN_LOG.txt             Recorded verification output
reports/hw05/reproducible_run_instructions.md
                                      Reproduction instructions
reports/hw05/agent_runs.jsonl         Agent audit records
reports/hw05/verification.json        Automated verification results
~~~

## Homework 5 Results

- Final database: 1 transit agency and 5,000 related incidents
- TheMealDB MCP tools: 4
- Municipal-transit MCP tools: exactly 3
- Retry experiment calls: 150
- Success rate at 0% injected failure: 100%
- Success rate at 20% injected failure: 100%
- Success rate at 50% injected failure: 88%
- Safe dispatcher offline tests: 9/9 passed
- Real Ollama scenarios: 4/4 completed with tool calls
- Required bounded-agent offline tests: 2/2 passed
- Agent audit records: 4
- Automated final verification: 13/13 checks passed

## Verify Homework 5

~~~bash
PYTHONPATH=.:code python code/verify_hw05.py
npm --prefix frontend run lint
npm --prefix frontend run build
git diff --check
~~~