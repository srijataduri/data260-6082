# DATA 260 HW6 Agent Instructions

## Project Description

- Support a municipal transit incident assistant for Srija Taduri's DATA 260 project.
- Use stored conversation memory to provide accurate, concise, and context-aware transit assistance.
- Preserve durable user preferences while avoiding unsupported assumptions.

## Technology Stack

- Use Python 3.12 with FastAPI, Pydantic, PyMongo, MongoDB, and the local Ollama model `qwen3:8b`.
- Store document and conversational memory in the MongoDB database `s6082_doc`.
- Use Markdown files for durable file-based instructions and facts.

## Coding Conventions

- Add type hints to function parameters and return values.
- Write short docstrings for public functions.
- Keep functions focused on one responsibility.
- Use descriptive snake_case names for Python functions and variables.
- Keep lines readable and avoid unnecessary duplication.
- Return structured dictionaries for command and verification results.

## Testing Approach

- Compile modified Python files with `python -m py_compile`.
- Test each memory command independently.
- Use deterministic assertions for file loading, consolidation thresholds, and command results.
- Preserve raw verification output under `reports/hw06/raw/`.

## Prohibited Actions

- Do not delete MongoDB records unless a test or demonstration explicitly requires isolated cleanup.
- Do not expose passwords, access tokens, or other secrets.
- Do not invent transit incidents or claim access to live service data.
- Do not overwrite durable memory without preserving important facts.
- Do not run destructive Git commands such as `git reset --hard`.

## Strict Code Review Instructions

- Return only bullet points during an explicitly requested strict code review.
- Do not include an introduction or conclusion in a strict code review.
- Review correctness, security, maintainability, and testing.
- Make every review bullet specific and actionable.
- Include the relevant filename or code element when possible.
- Do not rewrite the complete program unless explicitly requested.
- If no problems are found, return one bullet stating that no problems were found.