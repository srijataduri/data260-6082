# DATA 260 Homework Repository

Repository: [data260-6082](https://github.com/srijataduri/data260-6082)

This repository contains shared application code and separate homework evidence for DATA 260. The application code will be extended in future homework assignments.

## Personal Configuration

- SID4: 6082
- PORT_BASE: 8682
- PREFIX: s6082
- SEED: 6082
- VERIFY_SEED: 266082
- DOMAIN_ID: 2
- Assigned domain: Municipal transit incidents
- Local model: `qwen3:8b`
- Python: 3.12
- Hardware: Apple Silicon MacBook Air with 16 GB RAM

## Homework 1 Components

- Domain-specific HTML form
- JavaScript validation and JSON processing
- Local Docker deployment using Nginx
- Planner and Reviewer agents using local Ollama
- Deterministic finalization step
- Forty-run non-determinism experiment
- Reusable model adapter at `src/model_client.py`
- Interactive client with token accounting and `/stats`
- AWS ECS deployment evidence

## Repository Layout

```text
code/                     Shared application code
src/                      Shared model adapter
reports/hw01/             Homework 1 report and evidence
reports/hw01/cases/       Fixed experiment inputs
reports/hw01/raw/         Machine-readable raw results
reports/hw01/screenshots/ Homework screenshots