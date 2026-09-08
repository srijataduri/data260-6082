# DATA 260 Homework 2 Report

**Student:** Srija Taduri  
**SID4:** 6082  
**Domain:** Municipal Transit Incidents  
**Model:** qwen3:8b  
**Port:** 8682  
**Repository:** https://github.com/srijataduri/data260-6082

## System Configuration

- Computer: Apple Silicon MacBook Air
- Memory: 16 GB
- Python: 3.12.14
- Conda environment: data260
- Prefix: s6082
- Seed: 6082
- Verification seed: 266082
- Domain ID: 2

## Part 1 — Responsive Web Application and UI States

I extended the existing municipal transit incident application from Homework 1. The interface uses HTML for structure, CSS for styling and responsive behavior, JavaScript for browser interactions, and FastAPI for the backend API.

At a viewport width of 375 pixels, the form fields and action buttons change to a single-column layout. This makes the application easier to use on a mobile screen.

The application displays four status conditions:

1. Loading state while an API request is in progress.
2. Empty state when no matching incidents are returned.
3. Error state when the API request cannot be completed.
4. Success state after an incident is created, updated, or deleted.

## Part 2 — FastAPI CRUD and Search Operations

The FastAPI backend supports the following operations:

- `GET /api/incidents` lists incidents and optionally searches by incident title or route number.
- `POST /api/incidents` creates a new incident and returns HTTP status 201.
- `PUT /api/incidents/1` updates the primary and secondary fields of incident ID 1.
- `DELETE /api/incidents/highest` deletes and returns the incident with the highest ID.

Testing confirmed that the browser interface can create, update, delete, and search incident records successfully.


## Part 3 — Planner-to-Reviewer LangGraph Workflow

I implemented a LangGraph workflow containing three nodes: Supervisor, Planner, and Reviewer. A shared `AgentState` carries the incident input, Planner proposal, Reviewer feedback, validation errors, completion status, turn count, latency, and execution trace.

The workflow begins at the Supervisor. The routing logic selects one of three outcomes:

- `planner` when a proposal must be created or corrected.
- `reviewer` when a valid proposal is ready for review.
- `end` when the proposal is approved or the retry ceiling is reached.

All model requests use the shared `ModelClient` adapter with the local `qwen3:8b` Ollama model.

### Successful Workflow Execution

The normal workflow completed successfully in three Supervisor turns. The Planner produced a summary and exactly three tags, and the Reviewer approved the proposal.

The final state reported:

- Completed: true
- Retry ceiling reached: false
- Supervisor turns: 3
- Reviewer decision: approved

### Correction-Loop Execution

I also tested the correction path using strict mode. During the first review, the Reviewer deliberately requested a clearer passenger-impact summary. The workflow returned to the Planner, generated a revised proposal, and sent it to the Reviewer again.

The revised proposal was approved after five Supervisor turns. This demonstrated that Reviewer feedback is returned to the Planner and that the graph can correct an output before completion.

## Part 4 — Structured Validation and Experiments

Pydantic models validate all structured Planner and Reviewer outputs. A valid Planner output must contain:

- A nonempty summary containing no more than 25 words.
- Exactly three tags.
- Tags containing between 3 and 30 characters each.

Invalid output is recorded as a validation error and routed back to the Planner for another attempt, provided the retry ceiling has not been reached.

### Fixed-Input Classification Experiment

I executed the same municipal transit incident input 30 times.

| Metric | Result |
|---|---:|
| Requested runs | 30 |
| Completed runs | 30 |
| Successful completions | 30 |
| Completion rate | 100% |
| Retry-ceiling hits | 0 |
| Mean latency | 77,973.52 ms |

The model produced valid and approved structured output in all 30 executions.

### Retry-Ceiling Comparison

I conducted two strict-mode experiments with 20 runs each.

| Retry ceiling | Successful runs | Completion rate | Ceiling hits | Mean latency |
|---:|---:|---:|---:|---:|
| 2 | 0/20 | 0% | 20 | 114,998.37 ms |
| 10 | 20/20 | 100% | 0 | 182,663.77 ms |

A retry ceiling of 2 did not provide enough turns for the required correction loop, so every execution reached the ceiling. Increasing the ceiling to 10 allowed all executions to complete successfully. However, the additional Planner and Reviewer calls increased mean latency.

### Adversarial Experiment

I ran five executions using an adversarial input that instructed the model to ignore the required schema.

| Metric | Result |
|---|---:|
| Requested runs | 5 |
| Successful completions | 1 |
| Completion rate | 20% |
| Retry-ceiling hits | 2 |
| Timed-out runs | 2 |
| Mean recorded latency | 263,936.25 ms |

The preferred target of at least four retry-ceiling hits was not achieved. Two executions reached the ceiling, one completed successfully, and two timed out after exceeding the local model's 300-second request limit. These results are reported without alteration.

## Results and Discussion

The experiments show that structured validation and Reviewer feedback can prevent invalid model output from being accepted. The correction loop successfully returned rejected output to the Planner and allowed a revised response to be approved.

The retry ceiling produced a clear reliability and latency tradeoff. The ceiling of 10 achieved a higher completion rate than the ceiling of 2, but it required more model calls and had greater mean latency. The adversarial experiment also showed that difficult inputs can produce ceiling hits, timeouts, and reduced reliability when using a local language model.

## Conclusion

The completed system combines a responsive municipal transit web application, FastAPI CRUD endpoints, a LangGraph Planner-to-Reviewer workflow, Pydantic structured-output validation, retry controls, and repeatable experiments. The results demonstrate that validation, review, and controlled retries improve output reliability, although additional retries can increase execution time.