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
