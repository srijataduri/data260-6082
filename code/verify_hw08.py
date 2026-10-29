"""Automated final verification for DATA 260 Homework 8."""

from __future__ import annotations

import json
import py_compile
import re
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "reports" / "hw08"
RAW = REPORT / "raw"
SCREENSHOTS = REPORT / "screenshots"
OUTPUT = REPORT / "verification.json"

results: list[dict[str, Any]] = []


def record(
    name: str,
    passed: bool,
    details: str,
) -> None:
    """Record and print one verification result."""

    results.append(
        {
            "name": name,
            "passed": passed,
            "details": details,
        }
    )

    status = "PASS" if passed else "FAIL"
    print(f"{status}: {name} — {details}")


def load_json(
    relative_path: str,
) -> Any:
    """Load one repository JSON file."""

    return json.loads((ROOT / relative_path).read_text(encoding="utf-8"))


def current_commit_hash() -> str:
    """Return the current Git commit hash."""

    return subprocess.check_output(
        [
            "git",
            "rev-parse",
            "HEAD",
        ],
        cwd=ROOT,
        text=True,
    ).strip()


def verify_required_files() -> None:
    """Verify required HW8 implementation files."""

    required = [
        "Dockerfile.hw8",
        "docker-compose.hw8.yml",
        "requirements-hw8.txt",
        "code/hw8_kafka/api.py",
        "code/hw8_kafka/config.py",
        "code/hw8_kafka/kafka_rpc.py",
        "code/hw8_kafka/schemas.py",
        "code/hw8_kafka/worker.py",
        "code/hw8_kafka/homework_demo.py",
        "code/hw8_kafka/agent_runtime.py",
        "code/hw8_kafka/ollama_client.py",
        "code/hw8_kafka/planner.py",
        "code/hw8_kafka/writer.py",
        "code/hw8_kafka/reviewer.py",
        "code/hw8_kafka/send_question.py",
        "code/hw8_kafka/reliability.py",
        "code/hw8_kafka/crash_worker.py",
        "code/hw8_kafka/ordering_writer.py",
        "code/hw8_kafka/run_duplicate_test.py",
        "code/hw8_kafka/run_crash_recovery_test.py",
        "code/hw8_kafka/run_poison_test.py",
        "code/hw8_kafka/run_ordering_test.py",
        "reports/hw08/RUN_LOG.txt",
        "reports/hw08/METRICS.md",
        "reports/hw08/AI_USE.md",
    ]

    missing = [item for item in required if not (ROOT / item).is_file()]

    record(
        "Required files",
        not missing,
        (
            "all required implementation files exist"
            if not missing
            else f"missing: {missing}"
        ),
    )


def verify_compilation() -> None:
    """Compile all HW8 Python source files."""

    files = sorted((ROOT / "code" / "hw8_kafka").glob("*.py"))
    files.append(ROOT / "code" / "verify_hw08.py")

    errors = []

    for path in files:
        try:
            py_compile.compile(
                str(path),
                doraise=True,
            )
        except py_compile.PyCompileError as error:
            errors.append(f"{path.name}: {error}")

    record(
        "Python compilation",
        not errors,
        (f"{len(files)} Python files compiled" if not errors else "; ".join(errors)),
    )


def verify_configuration() -> None:
    """Verify personalized HW8 configuration."""

    config = (ROOT / "code" / "hw8_kafka" / "config.py").read_text(encoding="utf-8")

    required = [
        "SID4 = 6082",
        "PORT_BASE = 8682",
        'PREFIX = "s6082"',
        "SEED = 6082",
        "VERIFY_SEED = 266082",
        "DOMAIN_ID = 2",
        "s6082",
    ]

    missing = [item for item in required if item not in config]

    record(
        "Personal configuration",
        not missing,
        (
            "SID4, port, prefix, seeds, and domain verified"
            if not missing
            else f"missing terms: {missing}"
        ),
    )


def verify_part1() -> None:
    """Verify Kafka request-response evidence."""

    result = load_json("reports/hw08/raw/part1/homework_demo_result.json")
    create = result["create_response"]
    get = result["get_response"]

    passed = (
        create["success"] is True
        and get["success"] is True
        and create["entity_id"] == get["entity"]["entity_id"]
        and result["correlation_id_preserved"] is True
        and result["request_topic"] == "s6082_entity_requests"
        and result["response_topic"] == "s6082_entity_responses"
    )

    record(
        "Part 1 request-response",
        passed,
        ("CREATE, GET, UUID, topics, and correlation verified"),
    )


def verify_part1_flow() -> None:
    """Verify complete Part 1 Kafka flow markers."""

    flow = (RAW / "part1" / "kafka_sequence_ordered.log").read_text(encoding="utf-8")

    markers = [
        "REQUEST SEND",
        "REQUEST SENT",
        "RECEIVED",
        "PROCESSED",
        "REPLIED",
        "RESPONSE RECEIVED",
        "CLIENT RESPONSE",
        "OFFSET COMMITTED",
    ]

    missing = [marker for marker in markers if marker not in flow]

    record(
        "Part 1 message flow",
        not missing,
        (
            "complete request, worker, response, and commit flow found"
            if not missing
            else f"missing markers: {missing}"
        ),
    )


def verify_part2() -> None:
    """Verify the multi-agent pipeline."""

    result = load_json("reports/hw08/raw/part2/pipeline_result.json")
    final = result["final_result"]

    logs = [
        (RAW / "part2" / "planner.log").read_text(encoding="utf-8"),
        (RAW / "part2" / "writer.log").read_text(encoding="utf-8"),
        (RAW / "part2" / "reviewer.log").read_text(encoding="utf-8"),
    ]

    passed = (
        final["status"] == "approved"
        and bool(final["answer"])
        and result["correlation_id_preserved"] is True
        and all(log.count("RECEIVED") == 1 for log in logs)
        and not any(
            re.search(
                r"Heartbeat failed|session expired",
                log,
            )
            for log in logs
        )
    )

    record(
        "Part 2 multi-agent pipeline",
        passed,
        ("Planner, Writer, Reviewer, final answer, and correlation verified"),
    )


def verify_part3_failures() -> None:
    """Verify duplicate, crash, and poison tests."""

    duplicate = load_json("reports/hw08/raw/part3/duplicate_result.json")
    crash = load_json("reports/hw08/raw/part3/crash_recovery_result.json")
    poison = load_json("reports/hw08/raw/part3/poison_result.json")

    passed = (
        duplicate["messages_published"] == 2
        and duplicate["business_actions"] == 1
        and duplicate["duplicates_suppressed"] == 1
        and duplicate["idempotency_passed"] is True
        and crash["redelivery_verified"] is True
        and crash["manual_commit_verified"] is True
        and poison["max_attempts"] == 3
        and poison["dead_letter_verified"] is True
    )

    record(
        "Part 3 failure recovery",
        passed,
        ("duplicate suppression, redelivery, manual commit, retries, and DLQ verified"),
    )


def verify_part3_ordering() -> None:
    """Verify unkeyed and keyed ordering results."""

    ordering = load_json("reports/hw08/raw/part3/ordering_result.json")
    unkeyed = ordering["unkeyed"]
    keyed = ordering["keyed"]

    passed = (
        ordering["message_count_per_run"] == 20
        and ordering["verify_seed"] == 266082
        and ordering["writer_processes"] == 2
        and len(unkeyed["partitions_used"]) == 2
        and unkeyed["order_preserved"] is False
        and len(keyed["partitions_used"]) == 1
        and keyed["order_preserved"] is True
        and keyed["completion_order"] == list(range(20))
        and ordering["comparison_passed"] is True
    )

    record(
        "Part 3 ordering",
        passed,
        ("20-message unkeyed reorder and keyed 20/20 ordering verified"),
    )


def verify_screenshots() -> None:
    """Verify all required evidence screenshots."""

    required = [
        "part1_api_code.png",
        "part1_create_get.png",
        "part1_docker_services.png",
        "part1_homework_demo_code.png",
        "part1_kafka_client_code.png",
        "part1_kafka_flow.png",
        "part1_worker_code.png",
        "part2_pipeline_result.png",
        "part2_topics_processes.png",
        "part3_ordering_comparison.png",
        "part3_reliability_summary.png",
    ]

    missing = [item for item in required if not (SCREENSHOTS / item).is_file()]

    record(
        "Evidence screenshots",
        not missing,
        (
            f"{len(required)} screenshots found"
            if not missing
            else f"missing: {missing}"
        ),
    )


def verify_documentation() -> None:
    """Verify required documentation is populated."""

    run_log = (REPORT / "RUN_LOG.txt").read_text(encoding="utf-8")
    metrics = (REPORT / "METRICS.md").read_text(encoding="utf-8")
    ai_use = (REPORT / "AI_USE.md").read_text(encoding="utf-8")

    passed = (
        "PART 1" in run_log
        and "PART 2" in run_log
        and "PART 3" in run_log
        and "Part 1" in metrics
        and "Part 2" in metrics
        and "Part 3" in metrics
        and bool(ai_use.strip())
    )

    record(
        "Documentation",
        passed,
        (
            "RUN_LOG, METRICS, and AI_USE are populated"
            if passed
            else "AI_USE or required Part 1–3 documentation is incomplete"
        ),
    )


def verify_secrets() -> None:
    """Check HW8 files for committed secrets."""

    patterns = [
        re.compile(r"Bearer\s+eyJ"),
        re.compile(r"JWT_SECRET\s*=\s*['\"][^'\"]+"),
        re.compile(r"mysql[^:\s]*://[^:\s]+:[^@\s]+@"),
    ]

    files = list((ROOT / "code" / "hw8_kafka").glob("*.py"))
    files.extend(
        [
            ROOT / "Dockerfile.hw8",
            ROOT / "docker-compose.hw8.yml",
            ROOT / "requirements-hw8.txt",
        ]
    )

    findings = []

    for path in files:
        text = path.read_text(encoding="utf-8")

        for pattern in patterns:
            if pattern.search(text):
                findings.append(path.name)

    record(
        "Secret scan",
        not findings,
        (
            "no bearer tokens, assigned JWT secrets, or database passwords found"
            if not findings
            else f"possible secrets: {sorted(set(findings))}"
        ),
    )


def main() -> None:
    """Run all final HW8 checks."""

    verify_required_files()
    verify_compilation()
    verify_configuration()
    verify_part1()
    verify_part1_flow()
    verify_part2()
    verify_part3_failures()
    verify_part3_ordering()
    verify_screenshots()
    verify_documentation()
    verify_secrets()

    passed_count = sum(int(result["passed"]) for result in results)

    output = {
        "homework": 8,
        "student": {
            "name": "Srija Taduri",
            "student_id": "019166082",
            "student_id_suffix": "6082",
        },
        "repository": ("https://github.com/srijataduri/data260-6082"),
        "branch": "hw8",
        "commit_hash": (current_commit_hash()),
        "configuration": {
            "SID4": 6082,
            "PORT_BASE": 8682,
            "PREFIX": "s6082",
            "SEED": 6082,
            "VERIFY_SEED": 266082,
            "DOMAIN_ID": 2,
        },
        "model_configuration": {
            "model": "qwen3:8b",
            "temperature": 0.0,
            "num_ctx": 4096,
            "extended_thinking": False,
        },
        "all_passed": (passed_count == len(results)),
        "passed_checks": passed_count,
        "total_checks": len(results),
        "checks": results,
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
    print(f"FINAL: {passed_count}/{len(results)} checks passed")
    print(f"Verification file: {OUTPUT}")

    if passed_count != len(results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
