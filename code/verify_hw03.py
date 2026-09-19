"""Self-check script for DATA 260 HW3."""

from __future__ import annotations

import hashlib
import json
import py_compile
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml


ROOT_DIR = Path(__file__).resolve().parents[1]
CODE_DIR = ROOT_DIR / "code"
HW3_DIR = ROOT_DIR / "reports" / "hw03"
OUTPUT_PATH = HW3_DIR / "verification.json"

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


def sha256_file(path: Path) -> str:
    """Calculate a file's SHA-256 checksum."""

    digest = hashlib.sha256()

    with path.open("rb") as source:
        for block in iter(lambda: source.read(65536), b""):
            digest.update(block)

    return digest.hexdigest()


def verify_python_files() -> None:
    """Compile the important Python files."""

    files = [
        CODE_DIR / "main.py",
        CODE_DIR / "routers" / "auth.py",
        CODE_DIR / "hw3_retrieval" / "warmup.py",
        CODE_DIR / "hw3_retrieval" / "build_manifest.py",
        CODE_DIR / "hw3_retrieval" / "run_comparison.py",
    ]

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
    """Confirm that the required authentication routes exist."""

    sys.path.insert(0, str(CODE_DIR))

    try:
        from main import app

        routes = {route.path for route in app.routes}
        required = {"/", "/login", "/dashboard", "/logout"}
        missing = sorted(required - routes)

        record(
            "authentication_routes",
            not missing,
            (
                "All required routes are registered"
                if not missing
                else f"Missing routes: {missing}"
            ),
        )
    except Exception as error:
        record("authentication_routes", False, str(error))


def verify_manifest() -> None:
    """Verify corpus sizes and SHA-256 checksums."""

    manifest_path = HW3_DIR / "CORPUS_MANIFEST.json"

    try:
        manifest = json.loads(
            manifest_path.read_text(encoding="utf-8")
        )
        valid = True

        for item in manifest["files"]:
            path = HW3_DIR / "corpus" / item["filename"]

            if not path.exists():
                valid = False
                continue

            if path.stat().st_size != item["bytes"]:
                valid = False

            if sha256_file(path) != item["sha256"]:
                valid = False

        valid = (
            valid
            and manifest["total_bytes"] >= 200 * 1024
            and manifest["meets_minimum_size"] is True
        )

        record(
            "corpus_manifest",
            valid,
            f"{len(manifest['files'])} files; "
            f"{manifest['total_bytes']} bytes",
        )
    except Exception as error:
        record("corpus_manifest", False, str(error))


def verify_questions() -> None:
    """Verify the committed evaluation question file."""

    try:
        data = yaml.safe_load(
            (HW3_DIR / "questions.yaml").read_text(encoding="utf-8")
        )
        questions = data["questions"]
        sources = {item["expected_source"] for item in questions}

        valid = (
            data["question_count"] == 5
            and len(questions) == 5
            and len(sources) >= 2
        )

        record(
            "evaluation_questions",
            valid,
            f"{len(questions)} questions using {len(sources)} sources",
        )
    except Exception as error:
        record("evaluation_questions", False, str(error))


def verify_results() -> None:
    """Verify the machine-readable retrieval results."""

    try:
        data = json.loads(
            (
                HW3_DIR / "raw" / "retrieval_comparison.json"
            ).read_text(encoding="utf-8")
        )

        expected = {"token", "semantic", "sentence_window"}
        strategies = set(data["strategies"])

        five_questions_each = all(
            len(result["questions"]) == 5
            for result in data["strategies"].values()
        )

        correct_index = (
            data.get("index_type") == "VectorStoreIndex"
            and data.get("vector_store_type") == "SimpleVectorStore"
            and all(
                result.get("index_type") == "VectorStoreIndex"
                and result.get("vector_store_type")
                == "SimpleVectorStore"
                for result in data["strategies"].values()
            )
        )

        valid = (
            data["retrieval_only"] is True
            and strategies == expected
            and five_questions_each
            and correct_index
        )

        record(
            "retrieval_results",
            valid,
            f"Strategies: {sorted(strategies)}",
        )
    except Exception as error:
        record("retrieval_results", False, str(error))


def verify_report_files() -> None:
    """Verify the required supporting report files."""

    required = [
        "AI_USE.md",
        "METRICS.md",
        "RUN_LOG.txt",
        "SOURCES.md",
        "CORPUS_MANIFEST.json",
        "questions.yaml",
        "reproducible_run_instructions.md",
    ]

    missing = [
        name for name in required if not (HW3_DIR / name).exists()
    ]

    record(
        "supporting_files",
        not missing,
        (
            "All supporting files exist"
            if not missing
            else f"Missing: {missing}"
        ),
    )


def main() -> None:
    """Run all checks and write verification.json."""

    verify_python_files()
    verify_routes()
    verify_manifest()
    verify_questions()
    verify_results()
    verify_report_files()

    passed_count = sum(check["passed"] for check in checks)
    all_passed = passed_count == len(checks)

    output = {
        "assignment": "DATA 260 HW3",
        "sid4": 6082,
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
    print(f"Verification file: {OUTPUT_PATH.relative_to(ROOT_DIR)}")
    print(f"Passed: {passed_count}/{len(checks)}")
    print(f"All passed: {all_passed}")

    if not all_passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()