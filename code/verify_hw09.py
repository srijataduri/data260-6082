"""Automated verification for DATA 260 Homework 9."""

from __future__ import annotations

import json
import py_compile
import re
import subprocess
from collections import Counter
from collections.abc import Callable
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports" / "hw09"
OUTPUT = REPORTS / "verification.json"

checks: list[dict[str, object]] = []


def load_json(relative_path: str) -> object:
    """Load one repository JSON file."""

    return json.loads((ROOT / relative_path).read_text(encoding="utf-8"))


def add_check(
    name: str,
    detail: str,
    function: Callable[[], None],
) -> None:
    """Run one check and record its result."""

    try:
        function()
    except Exception as error:
        checks.append(
            {
                "name": name,
                "passed": False,
                "detail": str(error),
            }
        )
        print(f"FAIL: {name} — {error}")
    else:
        checks.append(
            {
                "name": name,
                "passed": True,
                "detail": detail,
            }
        )
        print(f"PASS: {name} — {detail}")


def require(
    condition: bool,
    message: str,
) -> None:
    """Raise an error when a requirement fails."""

    if not condition:
        raise AssertionError(message)


def check_required_files() -> None:
    """Confirm required implementation and evidence files."""

    required = [
        "docker-compose.hw9.yml",
        "requirements-hw9.txt",
        "cache_cases.yaml",
        "code/hw9_cache/config.py",
        "code/hw9_cache/database.py",
        "code/hw9_cache/semantic_cache.py",
        "code/hw9_cache/cache_service.py",
        "code/hw9_cache/pipeline_client.py",
        "code/hw9_cache/run_view_counter.py",
        "code/hw9_cache/run_semantic_cache.py",
        "code/hw9_cache/run_threshold_sweep.py",
        "code/hw9_cache/run_stale_invalidation.py",
        "code/hw9_cache/self_improving_agents.py",
        "code/hw9_cache/run_self_improvement.py",
        "data/hw09/reference_dataset.json",
        "data/hw09/training_data.json",
        "data/hw09/validation_data.json",
        "data/hw09/test_data.json",
        "data/hw09/lessons.json",
        "reports/hw09/RUN_LOG.txt",
        "reports/hw09/METRICS.md",
        "reports/hw09/AI_USE.md",
    ]

    missing = [filename for filename in required if not (ROOT / filename).is_file()]

    require(
        not missing,
        f"Missing files: {missing}",
    )


def check_compilation() -> None:
    """Compile all HW9 Python files."""

    python_files = sorted((ROOT / "code" / "hw9_cache").glob("*.py"))

    require(
        len(python_files) >= 10,
        "Expected at least 10 HW9 Python files",
    )

    for path in python_files:
        py_compile.compile(
            str(path),
            doraise=True,
        )


def check_configuration() -> None:
    """Verify assigned personal values."""

    text = (ROOT / "code" / "hw9_cache" / "config.py").read_text(encoding="utf-8")

    required_values = [
        "SID4 = 6082",
        'PREFIX = "s6082"',
        "PORT_BASE = 9682",
        "qwen3:8b",
        "Municipal Transit Incidents",
        "all-MiniLM-L6-v2",
    ]

    for value in required_values:
        require(
            value in text,
            f"Missing configuration: {value}",
        )


def check_part1() -> None:
    """Verify Redis counter evidence."""

    result = load_json("reports/hw09/raw/part1/view_counter_result.json")
    require(
        isinstance(result, dict),
        "Part 1 result is not an object",
    )
    require(
        result["accesses"] == 25,
        "Part 1 did not record 25 accesses",
    )
    require(
        result["redis_count"] == 25,
        "Redis count is not 25",
    )
    require(
        result["database_count"] == 20,
        "SQLite count is not 20",
    )
    require(
        result["synchronization_points"] == [10, 20],
        "Synchronization points are incorrect",
    )
    require(
        result["all_keys_prefixed"] is True,
        "Redis key prefix check failed",
    )


def check_part2() -> None:
    """Verify semantic-cache evidence."""

    result = load_json("reports/hw09/raw/part2/semantic_cache_result.json")
    require(
        isinstance(result, dict),
        "Part 2 result is not an object",
    )
    require(
        result["total_queries"] >= 10,
        "Fewer than 10 queries were tested",
    )
    require(
        result["cache_hits"] >= 1,
        "No cache hit was recorded",
    )
    require(
        result["cache_misses"] >= 1,
        "No cache miss was recorded",
    )
    require(
        result["paraphrase_hits"] >= 1,
        "No paraphrase hit was recorded",
    )

    rows = result["results"]
    require(
        len(rows) == result["total_queries"],
        "Part 2 result count is inconsistent",
    )

    for row in rows:
        for field in (
            "cache_hit",
            "similarity",
            "latency_ms",
        ):
            require(
                field in row,
                f"Part 2 row missing {field}",
            )


def check_cache_cases() -> None:
    """Verify the committed 40-case evaluation."""

    data = yaml.safe_load((ROOT / "cache_cases.yaml").read_text(encoding="utf-8"))
    cases = data["cases"]
    counts = Counter(case["category"] for case in cases)

    expected = {
        "exact_hit": 10,
        "paraphrase_hit": 10,
        "similar_different_miss": 10,
        "unrelated_miss": 10,
    }

    require(
        len(data["seed_queries"]) == 10,
        "Expected 10 seed queries",
    )
    require(
        len(cases) == 40,
        "Expected exactly 40 cache cases",
    )
    require(
        dict(counts) == expected,
        f"Incorrect category counts: {counts}",
    )


def check_threshold_sweep() -> None:
    """Verify threshold economics."""

    result = load_json("reports/hw09/raw/part3/threshold_sweep_result.json")
    require(
        isinstance(result, dict),
        "Threshold result is not an object",
    )

    rows = result["threshold_results"]
    thresholds = [row["threshold"] for row in rows]

    require(
        thresholds == [0.75, 0.8, 0.85, 0.9, 0.95],
        f"Incorrect thresholds: {thresholds}",
    )

    for row in rows:
        for field in (
            "hit_rate_percent",
            "false_hit_rate_percent",
            "mean_latency_ms",
            "total_cost",
        ):
            require(
                field in row,
                f"Threshold row missing {field}",
            )

    require(
        result["selected_threshold"] == 0.85,
        "Selected threshold is not 0.85",
    )
    require(
        result["case_commit_verified"] is True,
        "Case commit was not verified",
    )

    false_hit = result["false_hit_full"]
    for field in (
        "cached_query",
        "incoming_query",
        "similarity",
        "cached_answer_returned",
        "correct_answer",
        "explanation",
    ):
        require(
            field in false_hit,
            f"False-hit evidence missing {field}",
        )


def check_stale_invalidation() -> None:
    """Verify stale-hit and invalidation evidence."""

    result = load_json("reports/hw09/raw/part3/stale_invalidation_result.json")
    require(
        isinstance(result, dict),
        "Stale result is not an object",
    )

    required_sections = [
        "before_update",
        "database_update",
        "stale_hit",
        "invalidation",
        "refreshed_cache",
        "trade_off",
    ]

    for section in required_sections:
        require(
            section in result,
            f"Missing stale-cache section: {section}",
        )

    summary = (REPORTS / "raw" / "part3" / "part3_stale_summary.txt").read_text(
        encoding="utf-8"
    )

    for statement in (
        "PASS: STALE HIT DEMONSTRATED",
        "PASS: VERSION-BASED INVALIDATION",
        "PASS: CURRENT ANSWER RECACHED",
    ):
        require(
            statement in summary,
            f"Missing stale-cache result: {statement}",
        )


def check_part4_datasets() -> None:
    """Verify input-only and reference datasets."""

    reference = load_json("data/hw09/reference_dataset.json")
    require(
        isinstance(reference, dict),
        "Reference dataset is not an object",
    )
    require(
        len(reference["records"]) == 12,
        "Expected 12 reference records",
    )

    for filename in (
        "training_data.json",
        "validation_data.json",
        "test_data.json",
    ):
        dataset = load_json(f"data/hw09/{filename}")
        require(
            isinstance(dataset, dict),
            f"{filename} is not an object",
        )

        for item in dataset["items"]:
            require(
                set(item) == {"id", "question"},
                f"{filename} contains answer data",
            )


def check_part4_results() -> None:
    """Verify revision, lesson, and variants."""

    result = load_json("reports/hw09/raw/part4/self_improvement_result.json")
    require(
        isinstance(result, dict),
        "Part 4 result is not an object",
    )
    require(
        result["maximum_attempts"] == 2,
        "Maximum attempts is not two",
    )

    controlled = result["controlled_revision"]
    require(
        controlled["attempt_count"] == 2,
        "Controlled revision did not use two attempts",
    )
    require(
        controlled["final_evaluation"]["result"] == "PASS",
        "Controlled revision did not finish with PASS",
    )

    lessons = result["lessons"]
    require(
        len(lessons) >= 1,
        "No lesson was saved",
    )
    require(
        lessons[0]["use_count"] > 0,
        "Lesson use_count did not increase",
    )

    reuse = result["lesson_reuse_example"]
    require(
        reuse["lessons_used"],
        "No lesson was loaded by the reuse example",
    )
    require(
        reuse["passed"] is True,
        "Lesson reuse example did not pass",
    )

    variants = result["variants"]
    names = [variant["variant"] for variant in variants]
    expected_names = [
        "Baseline",
        "Evaluator Repair",
        "Lesson Memory",
        "Validated Improvement",
    ]

    require(
        names == expected_names,
        f"Incorrect variants: {names}",
    )

    for variant in variants:
        require(
            variant["correct_answers"] + variant["incorrect_answers"] == 6,
            f"Variant count failed: {variant['variant']}",
        )
        require(
            variant["average_attempts"] <= 2,
            f"Attempt limit failed: {variant['variant']}",
        )


def check_screenshots_and_docs() -> None:
    """Verify screenshots and documentation."""

    screenshots = sorted((REPORTS / "screenshots").glob("*.png"))
    require(
        len(screenshots) >= 6,
        "Expected at least six screenshots",
    )

    for filename in (
        "RUN_LOG.txt",
        "METRICS.md",
        "AI_USE.md",
    ):
        path = REPORTS / filename
        require(
            path.stat().st_size > 100,
            f"{filename} is empty or incomplete",
        )


def check_secrets() -> None:
    """Scan HW9 text files for common secrets."""

    paths = [
        ROOT / "code" / "hw9_cache",
        ROOT / "data" / "hw09",
        ROOT / "reports" / "hw09",
    ]
    patterns = [
        re.compile(
            r"Bearer\s+[A-Za-z0-9._-]{20,}",
            re.IGNORECASE,
        ),
        re.compile(
            r"(password|api_key|secret)\s*=\s*"
            r"['\"][^'\"]{8,}['\"]",
            re.IGNORECASE,
        ),
    ]

    findings: list[str] = []

    for base in paths:
        for path in base.rglob("*"):
            if not path.is_file():
                continue
            if path.suffix not in {
                ".py",
                ".json",
                ".txt",
                ".md",
                ".csv",
                ".yaml",
                ".yml",
            }:
                continue

            text = path.read_text(
                encoding="utf-8",
                errors="ignore",
            )

            if any(pattern.search(text) for pattern in patterns):
                findings.append(str(path.relative_to(ROOT)))

    require(
        not findings,
        f"Possible secrets found: {findings}",
    )


def main() -> None:
    """Run all HW9 verification checks."""

    add_check(
        "Required files",
        "all HW9 implementation and evidence files exist",
        check_required_files,
    )
    add_check(
        "Python compilation",
        "all HW9 Python files compiled",
        check_compilation,
    )
    add_check(
        "Personal configuration",
        "SID4, prefix, port, domain, and models verified",
        check_configuration,
    )
    add_check(
        "Part 1 Redis counter",
        "25 accesses and synchronization at 10 and 20 verified",
        check_part1,
    )
    add_check(
        "Part 2 semantic cache",
        "hit, miss, paraphrase, similarity, and latency verified",
        check_part2,
    )
    add_check(
        "Part 3 cache cases",
        "40 cases with four balanced categories verified",
        check_cache_cases,
    )
    add_check(
        "Part 3 threshold sweep",
        "five thresholds, costs, selection, and false hit verified",
        check_threshold_sweep,
    )
    add_check(
        "Part 3 invalidation",
        "stale hit, version invalidation, and refresh verified",
        check_stale_invalidation,
    )
    add_check(
        "Part 4 datasets",
        "reference and input-only datasets verified",
        check_part4_datasets,
    )
    add_check(
        "Part 4 agent system",
        "revision, lesson reuse, attempt limit, and variants verified",
        check_part4_results,
    )
    add_check(
        "Evidence and documentation",
        "screenshots and documentation verified",
        check_screenshots_and_docs,
    )
    add_check(
        "Secret scan",
        "no common secrets found in HW9 files",
        check_secrets,
    )

    passed_count = sum(bool(check["passed"]) for check in checks)

    try:
        commit_hash = subprocess.check_output(
            [
                "git",
                "rev-parse",
                "HEAD",
            ],
            cwd=ROOT,
            text=True,
        ).strip()
    except subprocess.CalledProcessError:
        commit_hash = "unknown"

    output = {
        "student": "Srija Taduri",
        "student_id": "019166082",
        "sid4": 6082,
        "assignment": "Homework 9",
        "commit_hash": commit_hash,
        "configuration": {
            "domain": "Municipal Transit Incidents",
            "primary_entity": "Incident",
            "redis_prefix": "s6082",
            "port": 9682,
            "ollama_model": "qwen3:8b",
            "embedding_model": ("sentence-transformers/all-MiniLM-L6-v2"),
        },
        "all_passed": (passed_count == len(checks)),
        "passed_checks": passed_count,
        "total_checks": len(checks),
        "checks": checks,
    }

    OUTPUT.write_text(
        json.dumps(
            output,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    print("=" * 72)
    print(f"FINAL: {passed_count}/{len(checks)} checks passed")
    print(f"Verification file: {OUTPUT}")

    if passed_count != len(checks):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
