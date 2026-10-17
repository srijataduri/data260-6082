# HW6 Reproducible Run Instructions

**Student:** Srija Taduri (019166082)
**Repository:** https://github.com/srijataduri/data260-6082
**Branch:** `hw6`
**Domain:** Municipal Transit Incidents

## 1. Repository and Environment

```bash
git clone \
  https://github.com/srijataduri/data260-6082.git

cd data260-6082
git checkout hw6

conda activate data260
python --version
python -m pip install -r requirements.txt
```

## 2. Start MongoDB

Open Docker Desktop, then start and verify MongoDB:

```bash
open -a Docker

docker start s6082-mongo

docker exec s6082-mongo \
  mongosh \
  --quiet \
  s6082_doc \
  --eval 'db.runCommand({ping: 1})'
```

Expected result:

```text
{ ok: 1 }
```

## 3. Start MySQL

The relational database used by the existing application runs on port 3307:

```bash
nohup \
  /opt/homebrew/opt/mysql@8.4/bin/mysqld_safe \
  --datadir=/opt/homebrew/var/mysql \
  --port=3307 \
  --socket=/tmp/mysql3307.sock \
  --mysqlx-port=33070 \
  --mysqlx-socket=/tmp/mysqlx3307.sock \
  --pid-file=/opt/homebrew/var/mysql/mysql3307.pid \
  > /tmp/mysql3307-startup.log \
  2>&1 &

nc -vz 127.0.0.1 3307
```

If port 3307 already accepts connections, do not start another MySQL process.

## 4. Start Ollama

Open Ollama and verify the required local model:

```bash
open -a Ollama

ollama list

curl -s \
  http://localhost:11434/api/tags |
python -m json.tool
```

The required model is `qwen3:8b`. No external AI application connection is required.

## 5. Start the FastAPI Backend

From the repository root:

```bash
PYTHONPATH=.:code python code/main.py
```

The backend runs at:

```text
http://localhost:8682
```

Verify it from another terminal:

```bash
curl -s -o /dev/null \
  -w "FastAPI status: %{http_code}\n" \
  http://localhost:8682/docs
```

Expected status: `200`.

## 6. Compile the HW6 Code

```bash
PYTHONPATH=.:code python -m py_compile \
  code/main.py \
  code/hw6_backend/*.py
```

No output indicates successful compilation.

## 7. Part 1 — MongoDB Document API

The Part 1 API routes support create, read, update, delete, list, and validation operations for MongoDB incident documents.

Evidence is stored in:

```text
reports/hw06/raw/part1_verification.txt
reports/hw06/screenshots/part1_*.png
```

## 8. Part 2 — Memory Demonstration

Run the ten-message memory demonstration only when fresh evidence must be regenerated:

```bash
PYTHONPATH=.:code python \
  code/hw6_backend/run_memory_demo.py
```

This demonstration verifies short-term, summary, lifetime, and episodic memory.

Existing evidence is stored in:

```text
reports/hw06/raw/part2_*
reports/hw06/screenshots/part2_*.png
```

## 9. Part 3 — Memory-Cost Results

The completed experiments tested short-term windows of 4, 12, and 30 messages and the `recent_four_eviction` policy.

Validate the required result files:

```bash
python -m json.tool \
  reports/hw06/raw/part3_short_term_results.json \
  > /dev/null

python -m json.tool \
  reports/hw06/raw/part3_probe_results.json \
  > /dev/null

python -m json.tool \
  reports/hw06/raw/part3_compression_results.json \
  > /dev/null

python -m json.tool \
  reports/hw06/raw/part3_cost_estimate.json \
  > /dev/null

echo "PASS: Part 3 result files are valid."
```

The full experiment uses many local-model calls and does not need to be repeated when the saved evidence is being reviewed.

## 10. Part 4 — File-Based Memory

Run the file-memory demonstration:

```bash
PYTHONPATH=.:code python \
  code/hw6_backend/run_file_memory_demo.py
```

This verifies:

- Loading `AGENT.md` and `MEMORY.md`
- Adding both files to the system prompt
- `/memory`, `/compact`, `/dream`, and `/help`
- Line-count and elapsed-time consolidation rules
- Instruction-compliant function generation

Evidence is stored in:

```text
reports/hw06/raw/part4_*
reports/hw06/screenshots/part4_file_memory_verification.png
```

## 11. Review Metrics and Verification Evidence

```bash
python -m json.tool \
  reports/hw06/raw/part3_cost_estimate.json

cat reports/hw06/METRICS.md

cat reports/hw06/raw/part2_verification.txt
cat reports/hw06/raw/part3_verification.txt
cat reports/hw06/raw/part4_verification.txt
```

## 12. Confirm Repository State

```bash
git branch --show-current
git status
git log -5 --oneline
```

The working branch should be `hw6`. The final submitted repository state will also be merged into `main` and tagged `hw6`.
