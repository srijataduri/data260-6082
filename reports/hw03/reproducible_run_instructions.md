# HW3 Reproducible Run Instructions

## Requirements

- Python 3.12
- Conda environment named `data260`
- macOS on Apple Silicon
- Repository root: `/Users/srijataduri/Documents/data260-6082`

## 1. Activate the environment

From the repository root, run:

`conda activate data260`

Install the required packages:

`python -m pip install -r requirements.txt`

## 2. Verify the Python files

Run:

`python -m py_compile code/main.py code/routers/auth.py`

Run:

`python -m py_compile code/hw3_retrieval/warmup.py code/hw3_retrieval/build_manifest.py code/hw3_retrieval/run_comparison.py`

No output from these commands means the files compiled successfully.

## 3. Run the authentication application

Start the FastAPI application:

`python code/main.py`

Open the following URL:

`http://localhost:8682`

Login credentials:

- Username: `admin`
- Password: `password`

Available routes include:

- `/`
- `/login`
- `/dashboard`
- `/logout`
- `/incidents`
- `/api/incidents`

Stop the server with `Control+C`.

## 4. Rebuild the corpus manifest

Run:

`python code/hw3_retrieval/build_manifest.py`

The command creates:

`reports/hw03/CORPUS_MANIFEST.json`

The manifest should report two files, 811,293 total bytes, and confirmation
that the corpus exceeds the 200 KB minimum.

## 5. Run the Tiny Shakespeare warm-up

Run:

`caffeinate -i python code/hw3_retrieval/warmup.py`

The warm-up compares TokenTextSplitter, SemanticSplitterNodeParser, and
SentenceWindowNodeParser. Tiny Shakespeare is not included in the graded
municipal-transit corpus.

## 6. Run the graded retrieval comparison

The five evaluation questions are stored in:

`reports/hw03/questions.yaml`

Run:

`caffeinate -i python code/hw3_retrieval/run_comparison.py 2>&1 | tee reports/hw03/raw/retrieval_console.txt`

The program creates:

`reports/hw03/raw/retrieval_comparison.json`

It reports the query embedding dimension and first eight values, retrieved
rank, vector-store score, cosine similarity, chunk length, preview, vector
matrix shape, retrieval latency, and aggregate metrics for all three
strategies.

## 7. Validate the result file

Run:

`python -c "import json; d=json.load(open('reports/hw03/raw/retrieval_comparison.json')); print(d['domain']); print(d['retrieval_only']); print(list(d['strategies']))"`

The strategy list should contain:

- `token`
- `semantic`
- `sentence_window`

## 8. Review the results

Human-readable metrics and analysis are available in:

- `reports/hw03/METRICS.md`
- `reports/hw03/RUN_LOG.txt`

Machine-readable results are available in:

- `reports/hw03/raw/retrieval_comparison.json`
- `reports/hw03/raw/retrieval_console.txt`