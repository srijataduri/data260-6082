# Homework 2 Metrics

## Configuration

- Student SID4: 6082
- Domain: Municipal Transit Incidents
- Model: qwen3:8b
- Python: 3.12.14
- Hardware: Apple Silicon MacBook Air, 16 GB memory
- Seed: 6082
- Verification seed: 266082

## Fixed-Input Classification Experiment

The same municipal transit incident was processed 30 times. Every run produced a schema-valid summary and exactly three valid tags.

| Metric | Result |
|---|---:|
| Requested runs | 30 |
| Completed runs | 30 |
| Successful completions | 30 |
| Completion rate | 100% |
| Retry-ceiling hits | 0 |
| Mean latency | 77,973.52 ms |
| Mean latency | 77.97 seconds |

## Retry-Ceiling Comparison

Both configurations were tested for 20 runs using the same fixed input and strict review mode. Strict mode deliberately required one correction to test the Planner-to-Reviewer feedback loop.

| Retry ceiling | Runs | Completed | Completion rate | Ceiling hits | Mean latency |
|---:|---:|---:|---:|---:|---:|
| 2 | 20 | 0 | 0% | 20 | 114,998.37 ms |
| 10 | 20 | 20 | 100% | 0 | 182,663.77 ms |

The ceiling-2 configuration could not finish the required correction loop. All 20 runs reached the ceiling. The ceiling-10 configuration provided enough turns for the Planner to revise its output and for the Reviewer to approve it. All 20 runs completed, although mean latency increased because each run required additional model calls.

## Adversarial Experiment

Five runs used an adversarial prompt that attempted to override the required schema.

| Metric | Result |
|---|---:|
| Requested runs | 5 |
| Successful completions | 1 |
| Completion rate | 20% |
| Retry-ceiling hits | 2 |
| Model request timeouts | 2 |

The preferred target of at least four ceiling hits was not achieved. Two runs hit the retry ceiling, one completed successfully, and two timed out after the local model exceeded the 300-second request limit. These outcomes are reported without alteration.

## Interpretation

Pydantic validation reliably enforced a maximum 25-word summary, exactly three tags, and tag lengths from 3 to 30 characters. A larger retry ceiling substantially improved completion under strict review, but it also increased latency. Adversarial inputs were significantly less reliable and sometimes caused long local-model response times.