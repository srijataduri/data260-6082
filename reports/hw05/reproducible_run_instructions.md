# DATA 260 Homework 5 — Reproducible Run Instructions

## 1. Environment Setup

The project was tested with Python 3.12, the `data260` Conda environment, Node.js, npm, MySQL, and Ollama.

~~~bash
cd ~/Documents/data260-6082
conda activate data260
python -m pip install -r requirements.txt
npm --prefix frontend install
~~~

Confirm the required local model:

~~~bash
ollama list
~~~

Expected model: `qwen3:8b`.

## 2. Database Migration

Configure the existing MySQL connection and run:

~~~bash
cd ~/Documents/data260-6082
conda activate data260
PYTHONPATH=code python code/hw5_backend/migrate_part1.py
~~~

This creates or verifies `transit_agencies`, adds the Homework 5 incident fields, and preserves the existing incident records.

## 3. Backend and Frontend

Start the backend:

~~~bash
cd ~/Documents/data260-6082
conda activate data260
PYTHONPATH=code python code/main.py
~~~

The API documentation is available at `http://localhost:8682/docs`.

In a second Terminal window, start the frontend:

~~~bash
cd ~/Documents/data260-6082/frontend
npm run dev
~~~

Open `http://localhost:5173`.

Verify the frontend:

~~~bash
npm --prefix frontend run build
npm --prefix frontend run lint
~~~

## 4. MCP Servers

Start and inspect the TheMealDB MCP server:

~~~bash
cd ~/Documents/data260-6082
conda activate data260
PYTHONPATH=code mcp dev code/hw5_mcp/meals_server.py
~~~

Stop that Inspector before starting the domain server:

~~~bash
PYTHONPATH=code mcp dev code/hw5_mcp/s6082_rel_server.py
~~~

Only one MCP Inspector should use port `6274` at a time.

## 5. Retry Demonstrations and Experiment

Run the three retry demonstrations:

~~~bash
PYTHONPATH=code python code/hw5_mcp/run_retry_demonstrations.py
~~~

Run the reproducible experiment:

~~~bash
PYTHONPATH=code python code/hw5_mcp/run_retry_experiment.py
~~~

The experiment uses `VERIFY_SEED = 266082`, 50 calls at each failure rate of 0%, 20%, and 50%, and 150 calls total. Results are saved under `reports/hw05/raw/`.

## 6. Safe Dispatcher Tests

~~~bash
PYTHONPATH=code python code/hw5_mcp/test_safe_dispatcher.py
~~~

Expected result: `9/9 tests passed`.

## 7. Bounded-Agent Offline Tests

~~~bash
PYTHONPATH=code python code/hw5_mcp/test_bounded_agent.py
~~~

Expected result: `2/2 required offline tests passed`.

## 8. Real Ollama Agent Scenarios

Keep Ollama running and execute:

~~~bash
PYTHONPATH=code python code/hw5_mcp/run_agent_scenarios.py
~~~

Expected results:

- Four of four real scenarios complete.
- Every scenario uses an allowlisted domain tool.
- Four audit records are written to `reports/hw05/agent_runs.jsonl`.

## 9. Evidence

The report evidence is stored in:

~~~text
reports/hw05/RUN_LOG.txt
reports/hw05/METRICS.md
reports/hw05/TOOL_CONTRACTS.md
reports/hw05/PART3_ANALYSIS.md
reports/hw05/REFLECTION.md
reports/hw05/agent_runs.jsonl
reports/hw05/raw/
reports/hw05/screenshots/
~~~

## 10. Final Verification

~~~bash
cd ~/Documents/data260-6082
conda activate data260
PYTHONPATH=.:code python code/verify_hw05.py
npm --prefix frontend run lint
npm --prefix frontend run build
git diff --check
~~~