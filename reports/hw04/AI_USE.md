# Homework 4 AI Use Disclosure

## 1. What did I use an AI assistant for, and what did I do myself?

I used an AI assistant when I needed clarification about the Homework 4 requirements and when I encountered technical problems with SQLAlchemy, Python import paths, and result verification. I reviewed each suggestion and decided whether it was appropriate before applying it.

I implemented and organized the project in my repository, configured the MySQL database, created the React and FastAPI components, ran all commands locally, and tested authentication and CRUD operations. I also generated the seeded data, performed the N+1 and index experiments, prepared the RAG corpus and evaluation questions, ran the model experiments, examined the raw results, corrected the evaluation issue, captured the evidence, and committed the completed work to Git. I verified the final code and results using compilation, linting, database queries, browser tests, and machine-readable output files.

## 2. What AI-produced output was wrong or unsuitable, or what did I independently verify?

When I encountered errors while writing and running the code, I asked the AI assistant for possible explanations and suggestions. I did not use every suggestion directly. I reviewed the relevant code, tested proposed changes, and made my own decisions about what should be included in the final implementation.

For example, the original command for running the RAG code used:

```text
PYTHONPATH=code
```

This command produced a `ModuleNotFoundError` because Python could not locate `src/model_client.py`. After reviewing the project folders and testing the import, I changed the command to:

```text
PYTHONPATH=.:code
```

This allowed Python to find both `src/model_client.py` and the `hw4_backend` package.

I also independently reviewed the RAG evaluation results and found that a correct answer had been marked as ungrounded. The source document contained the phrase “direction of travel,” but the words were separated by a line break. I decided to update the evaluator by adding whitespace normalization:

```python
def normalize_text(value: str) -> str:
    return " ".join(value.casefold().split())
```

I then rescored the saved results and confirmed that the procedural answer was correctly recognized. I did not rerun the model or change any generated answers.

I also found that the multi-document RAG answer omitted the transfer option and used shortened citations instead of complete filenames. I did not change this answer because it was an actual experimental result. I preserved it in the raw output and described it as a limitation.

Therefore, I used the AI assistant mainly for guidance when I encountered errors or needed clarification. I independently examined the code, selected the appropriate changes, ran the tests, and verified authentication, CRUD operations, database counts, benchmark results, index behavior, retrieval results, model responses, and final output files myself.

## 3. How did I detect the problems or verify the results?

I detected problems by compiling the Python code, testing the API and React interface, inspecting the MySQL database, and reviewing the saved benchmark and RAG outputs. I used these final checks:

```text
python -m py_compile code/main.py code/hw4_backend/*.py
npm --prefix frontend run lint
npm --prefix frontend run build
git diff --check
```

The Python compilation completed without errors, Oxlint reported zero warnings and zero errors, the React production build completed successfully, and `git diff --check` produced no output.

I verified that the database contained exactly 5,000 incident records and 200 related notes. I also confirmed that the N+1 benchmark contained 180 measurements and that the optimized implementation used one SQL statement instead of 11, 51, or 201 statements.

For the index experiment, I compared the saved `EXPLAIN` output before and after creating `idx_incidents_category`. The access type changed from `ALL` to `ref`, and the estimated number of examined rows decreased from 4,996 to 1,249.

For the RAG experiment, I reviewed the retrieved sources, similarity scores, generated answers, token counts, and latency. I compared three answer variants across six committed questions and tested engineered RAG using `top_k` values of 1, 3, and 5.

I also intentionally asked an unanswerable question about the exact dollar amount of an automatic passenger refund. Variant A invented a possible refund amount, while engineered Variant C correctly responded:

```text
I cannot answer this question from the provided documents.
```

This helped me verify that the engineered prompt reduced unsupported answers and followed the required refusal behavior.

## 4. What did I change, and why does it work now?

I corrected the Python module search path by using:

```text
PYTHONPATH=.:code
```

The `.` entry allows Python to locate `src/model_client.py`, while the `code` entry allows it to locate the `hw4_backend` package. After this change, the RAG variant script imported the model adapter and ran successfully.

I corrected the evaluation false negative by normalizing capitalization and whitespace before comparing keywords:

```python
def normalize_text(value: str) -> str:
    return " ".join(value.casefold().split())
```

This converts line breaks and repeated spaces into ordinary single spaces. The evaluator can therefore recognize “direction of travel” even when the phrase is split across lines in the source document.

I rescored the 30 stored results without rerunning the language model or modifying any generated response. The procedural answer was then correctly recognized as grounded.

I did not alter the failed multi-document answer. Its missing transfer information and incomplete citation format remain in the raw results and metrics analysis. This preserves the original experimental evidence.