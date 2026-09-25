"""Self-check script for DATA 260 HW4."""

from __future__ import annotations

import json
import py_compile
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml
from sqlalchemy import func, inspect, select


ROOT_DIR = Path(__file__).resolve().parents[1]
CODE_DIR = ROOT_DIR / "code"
HW4_DIR = ROOT_DIR / "reports" / "hw04"
RAW_DIR = HW4_DIR / "raw"
OUTPUT_PATH = HW4_DIR / "verification.json"

SID4 = 6082
PORT_BASE = 8682
PREFIX = "s6082"
SEED = 6082
VERIFY_SEED = 266082

checks: list[dict[str, Any]] = []


def record(name: str, passed: bool, details: str) -> None:
    """Record and display one verification check."""

    checks.append(
        {
            "name": name,
            "passed": passed,
            "details": details,
        }
    )

    status = "PASS" if passed else "FAIL"
    print(f"{status}: {name} - {details}")


def load_json(path: Path) -> dict[str, Any]:
    """Load a UTF-8 JSON file."""

    return json.loads(path.read_text(encoding="utf-8"))


def verify_python_files() -> None:
    """Compile the HW4 Python files."""

    files = [CODE_DIR / "main.py"]
    files.extend(
        sorted((CODE_DIR / "hw4_backend").glob("*.py"))
    )

    try:
        for path in files:
            py_compile.compile(str(path), doraise=True)

        record(
            "python_compilation",
            True,
            f"{len(files)} Python files compiled",
        )
    except Exception as error:
        record("python_compilation", False, str(error))


def verify_routes() -> None:
    """Confirm that required HW4 API routes exist."""

    sys.path.insert(0, str(ROOT_DIR))
    sys.path.insert(0, str(CODE_DIR))

    try:
        from main import app

        routes: set[tuple[str, str]] = set()

        for route in app.routes:
            methods = getattr(route, "methods", None) or set()

            for method in methods:
                routes.add((route.path, method))

        required = {
            ("/api/auth/login", "POST"),
            ("/api/auth/me", "GET"),
            ("/api/auth/logout", "POST"),
            ("/api/hw4/incidents", "GET"),
            ("/api/hw4/incidents", "POST"),
            ("/api/hw4/incidents/{incident_id}", "GET"),
            ("/api/hw4/incidents/{incident_id}", "PUT"),
            ("/api/hw4/incidents/{incident_id}", "DELETE"),
            ("/api/hw4/benchmark/n-plus-one", "GET"),
            ("/api/hw4/benchmark/optimized", "GET"),
        }

        missing = sorted(required - routes)

        record(
            "required_routes",
            not missing,
            (
                "All authentication, CRUD, and benchmark routes exist"
                if not missing
                else f"Missing routes: {missing}"
            ),
        )
    except Exception as error:
        record("required_routes", False, str(error))


def verify_database() -> None:
    """Verify MySQL tables, row counts, and the category index."""

    sys.path.insert(0, str(CODE_DIR))

    try:
        from hw4_backend.database import engine
        from hw4_backend.models import Incident
        from hw4_backend.models import IncidentNote
        from hw4_backend.models import User

        database_inspector = inspect(engine)
        tables = set(database_inspector.get_table_names())

        required_tables = {
            "users",
            "sessions",
            "incidents",
            "incident_notes",
        }

        missing_tables = sorted(required_tables - tables)

        with engine.connect() as connection:
            user_count = connection.scalar(
                select(func.count()).select_from(User)
            )
            incident_count = connection.scalar(
                select(func.count()).select_from(Incident)
            )
            note_count = connection.scalar(
                select(func.count()).select_from(IncidentNote)
            )

        indexes = database_inspector.get_indexes("incidents")
        index_names = {item["name"] for item in indexes}

        valid = (
            not missing_tables
            and user_count is not None
            and user_count >= 1
            and incident_count == 5000
            and note_count == 200
            and "idx_incidents_category" in index_names
        )

        record(
            "mysql_database",
            valid,
            (
                f"users={user_count}, incidents={incident_count}, "
                f"notes={note_count}, "
                f"category_index="
                f"{'idx_incidents_category' in index_names}"
            ),
        )
    except Exception as error:
        record("mysql_database", False, str(error))


def verify_benchmark() -> None:
    """Verify the saved N+1 benchmark results."""

    try:
        raw = load_json(RAW_DIR / "nplus1_benchmark.json")
        summary = load_json(RAW_DIR / "nplus1_summary.json")

        measurements = raw["measurements"]
        summaries = summary["summaries"]

        expected_sql = {
            ("n_plus_one", 10): 11,
            ("n_plus_one", 50): 51,
            ("n_plus_one", 200): 201,
            ("optimized", 10): 1,
            ("optimized", 50): 1,
            ("optimized", 200): 1,
        }

        observed_sql = {
            (item["version"], item["page_size"]):
            item["sql_statements_per_request"]
            for item in summaries
        }

        request_counts_valid = all(
            item["request_count"] == 30
            for item in summaries
        )

        valid = (
            raw["total_requests"] == 180
            and len(measurements) == 180
            and len(summaries) == 6
            and request_counts_valid
            and observed_sql == expected_sql
        )

        record(
            "n_plus_one_benchmark",
            valid,
            (
                f"measurements={len(measurements)}, "
                f"configurations={len(summaries)}, "
                f"SQL counts={observed_sql}"
            ),
        )
    except Exception as error:
        record("n_plus_one_benchmark", False, str(error))


def verify_index_evidence() -> None:
    """Verify the saved before-and-after EXPLAIN evidence."""

    try:
        before_path = RAW_DIR / "explain_before_index.txt"
        after_path = RAW_DIR / "explain_after_index.txt"

        before = before_path.read_text(encoding="utf-8")
        after = after_path.read_text(encoding="utf-8")

        required_files = [
            before_path,
            after_path,
            RAW_DIR / "explain_before_index.json",
            RAW_DIR / "explain_after_index.json",
        ]

        valid = (
            all(path.exists() for path in required_files)
            and "ALL" in before
            and "idx_incidents_category" in after
            and "ref" in after
        )

        record(
            "index_experiment",
            valid,
            (
                "Before used ALL; after used "
                "idx_incidents_category with ref"
            ),
        )
    except Exception as error:
        record("index_experiment", False, str(error))


def verify_corpus_and_questions() -> None:
    """Verify the committed RAG corpus and question set."""

    try:
        corpus_files = sorted((HW4_DIR / "corpus").glob("*.md"))
        question_data = yaml.safe_load(
            (HW4_DIR / "questions.yaml").read_text(
                encoding="utf-8"
            )
        )
        questions = question_data["questions"]

        question_types = {
            question["type"] for question in questions
        }
        expected_types = {
            "direct_factual",
            "numerical",
            "procedural",
            "comparative",
            "multi_document",
            "unanswerable",
        }

        unsupported = [
            question
            for question in questions
            if question["supported"] is False
        ]

        valid = (
            len(corpus_files) == 5
            and len(questions) == 6
            and question_types == expected_types
            and len(unsupported) == 1
        )

        record(
            "rag_corpus_and_questions",
            valid,
            (
                f"corpus_files={len(corpus_files)}, "
                f"questions={len(questions)}, "
                f"types={sorted(question_types)}"
            ),
        )
    except Exception as error:
        record("rag_corpus_and_questions", False, str(error))


def verify_rag_results() -> None:
    """Verify the saved RAG evaluation results."""

    try:
        raw = load_json(RAW_DIR / "rag_evaluation.json")
        summary_data = load_json(
            RAW_DIR / "rag_evaluation_summary.json"
        )

        records = raw["records"]
        summary = summary_data["summary"]

        variant_groups = set(
            summary["variant_comparison_at_k3"]
        )
        top_k_groups = set(
            summary["engineered_rag_top_k_sweep"]
        )

        expected_variants = {
            "A_no_rag",
            "B_basic_rag",
            "C_engineered_rag",
        }

        refusal_records = [
            record_item
            for record_item in records
            if (
                record_item["variant"] == "C_engineered_rag"
                and record_item["question_id"] == "q6_unanswerable"
                and record_item["answer"].strip()
                == (
                    "I cannot answer this question "
                    "from the provided documents."
                )
            )
        ]

        valid = (
            len(records) == 30
            and variant_groups == expected_variants
            and top_k_groups == {"1", "3", "5"}
            and len(refusal_records) >= 1
        )

        record(
            "rag_evaluation",
            valid,
            (
                f"records={len(records)}, "
                f"variants={sorted(variant_groups)}, "
                f"top_k={sorted(top_k_groups)}, "
                f"refusal_records={len(refusal_records)}"
            ),
        )
    except Exception as error:
        record("rag_evaluation", False, str(error))


def verify_supporting_files() -> None:
    """Verify required HW4 documentation and evidence files."""

    required = [
        HW4_DIR / "AI_USE.md",
        HW4_DIR / "METRICS.md",
        HW4_DIR / "RUN_LOG.txt",
        HW4_DIR / "questions.yaml",
        RAW_DIR / "nplus1_benchmark.json",
        RAW_DIR / "nplus1_summary.json",
        RAW_DIR / "rag_retrieval_demo.txt",
        RAW_DIR / "rag_variants_demo.txt",
        RAW_DIR / "rag_evaluation.json",
        RAW_DIR / "rag_evaluation_summary.json",
    ]

    missing = [
        str(path.relative_to(ROOT_DIR))
        for path in required
        if not path.exists()
    ]

    record(
        "supporting_files",
        not missing,
        (
            "All supporting files exist"
            if not missing
            else f"Missing files: {missing}"
        ),
    )


def main() -> None:
    """Run all checks and write verification.json."""

    verify_python_files()
    verify_routes()
    verify_database()
    verify_benchmark()
    verify_index_evidence()
    verify_corpus_and_questions()
    verify_rag_results()
    verify_supporting_files()

    passed_count = sum(
        check["passed"] for check in checks
    )
    all_passed = passed_count == len(checks)

    output = {
        "assignment": "DATA 260 HW4",
        "sid4": SID4,
        "port_base": PORT_BASE,
        "prefix": PREFIX,
        "seed": SEED,
        "verify_seed": VERIFY_SEED,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "all_passed": all_passed,
        "passed_checks": passed_count,
        "total_checks": len(checks),
        "checks": checks,
    }

    OUTPUT_PATH.write_text(
        json.dumps(output, indent=2) + "\n",
        encoding="utf-8",
    )

    print()
    print(
        "Verification file: "
        f"{OUTPUT_PATH.relative_to(ROOT_DIR)}"
    )
    print(f"Passed: {passed_count}/{len(checks)}")
    print(f"All passed: {all_passed}")

    if not all_passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()