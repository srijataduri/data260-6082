"""Automated final verification for DATA 260 Homework 6."""

from __future__ import annotations

import json
import py_compile
from pathlib import Path
from typing import Any
from urllib.request import urlopen

import yaml
from pymongo import MongoClient


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
REPORT_ROOT = REPOSITORY_ROOT / "reports" / "hw06"
RAW_ROOT = REPORT_ROOT / "raw"
SCREENSHOT_ROOT = REPORT_ROOT / "screenshots"
OUTPUT_PATH = REPORT_ROOT / "verification.json"

results: list[dict[str, Any]] = []


def record(
    name: str,
    passed: bool,
    details: str,
) -> None:
    """Record and display one verification result."""

    results.append(
        {
            "name": name,
            "passed": passed,
            "details": details,
        }
    )

    status = "PASS" if passed else "FAIL"
    print(f"{status}: {name} — {details}")


def read_text(relative_path: str) -> str:
    """Read one UTF-8 repository text file."""

    return (
        REPOSITORY_ROOT / relative_path
    ).read_text(encoding="utf-8")


def read_json(relative_path: str) -> Any:
    """Read one repository JSON file."""

    with (
        REPOSITORY_ROOT / relative_path
    ).open("r", encoding="utf-8") as file:
        return json.load(file)


def verify_required_files() -> None:
    """Verify required HW6 implementation and evidence files."""

    required = [
        "AGENT.md",
        "MEMORY.md",
        "code/hw6_backend/incident_documents.py",
        "code/hw6_backend/memory_routes.py",
        "code/hw6_backend/memory_schemas.py",
        "code/hw6_backend/memory_service.py",
        "code/hw6_backend/request_metrics.py",
        "code/hw6_backend/run_memory_demo.py",
        "code/hw6_backend/run_cost_experiment.py",
        "code/hw6_backend/resume_cost_window.py",
        "code/hw6_backend/run_compression_experiment.py",
        "code/hw6_backend/file_memory.py",
        "code/hw6_backend/file_memory_commands.py",
        "code/hw6_backend/run_file_memory_demo.py",
        "code/hw6_backend/transit_formatting.py",
        "reports/hw06/AI_USE.md",
        "reports/hw06/METRICS.md",
        "reports/hw06/RUN_LOG.txt",
        "reports/hw06/memory_probes.yaml",
        "reports/hw06/reproducible_run_instructions.md",
    ]

    missing = [
        path
        for path in required
        if not (REPOSITORY_ROOT / path).is_file()
    ]

    record(
        "Required files",
        not missing,
        (
            "all required implementation and text files exist"
            if not missing
            else f"missing: {', '.join(missing)}"
        ),
    )


def verify_python_compilation() -> None:
    """Compile all HW6 Python source files."""

    files = sorted(
        (
            REPOSITORY_ROOT
            / "code"
            / "hw6_backend"
        ).glob("*.py")
    )
    files.extend(
        [
            REPOSITORY_ROOT / "code" / "main.py",
            REPOSITORY_ROOT / "code" / "verify_hw06.py",
        ]
    )

    errors: list[str] = []

    for path in files:
        try:
            py_compile.compile(
                str(path),
                doraise=True,
            )
        except py_compile.PyCompileError as error:
            errors.append(
                f"{path.name}: {error}"
            )

    record(
        "Python compilation",
        not errors,
        (
            f"{len(files)} Python files compiled"
            if not errors
            else "; ".join(errors)
        ),
    )


def verify_api_routes() -> None:
    """Verify required Part 1 and memory routes."""

    main = read_text("code/main.py")
    incident_routes = read_text(
        "code/hw6_backend/incident_documents.py"
    )
    memory_routes = read_text(
        "code/hw6_backend/memory_routes.py"
    )

    combined = (
        f"{main}\n"
        f"{incident_routes}\n"
        f"{memory_routes}"
    )

    required_terms = [
        "/api/incidents",
        "/api/chat",
        "/api/memory/{user_id}",
        "/api/aggregate/{user_id}",
    ]

    missing = [
        term
        for term in required_terms
        if term not in combined
    ]

    record(
        "HW6 API routes",
        not missing,
        (
            "document and memory routes found"
            if not missing
            else f"missing route terms: {missing}"
        ),
    )


def http_status(url: str) -> int:
    """Return the HTTP status for one local endpoint."""

    with urlopen(
        url,
        timeout=10,
    ) as response:
        return int(response.status)


def verify_local_services() -> None:
    """Perform lightweight FastAPI, Ollama, and MongoDB checks."""

    service_results: list[str] = []
    passed = True

    try:
        fastapi_status = http_status(
            "http://localhost:8682/docs"
        )
        service_results.append(
            f"FastAPI={fastapi_status}"
        )
        passed = passed and fastapi_status == 200
    except Exception as error:
        passed = False
        service_results.append(
            f"FastAPI error={error}"
        )

    try:
        ollama_status = http_status(
            "http://localhost:11434/api/tags"
        )
        service_results.append(
            f"Ollama={ollama_status}"
        )
        passed = passed and ollama_status == 200
    except Exception as error:
        passed = False
        service_results.append(
            f"Ollama error={error}"
        )

    mongo_client: MongoClient[Any] | None = None

    try:
        mongo_client = MongoClient(
            "mongodb://127.0.0.1:27017",
            serverSelectionTimeoutMS=5000,
        )
        ping_result = mongo_client.admin.command(
            "ping"
        )
        mongo_ok = ping_result.get("ok") == 1.0
        service_results.append(
            f"MongoDB={'ok' if mongo_ok else 'failed'}"
        )
        passed = passed and mongo_ok
    except Exception as error:
        passed = False
        service_results.append(
            f"MongoDB error={error}"
        )
    finally:
        if mongo_client is not None:
            mongo_client.close()

    record(
        "Local service smoke tests",
        passed,
        ", ".join(service_results),
    )


def verify_part1() -> None:
    """Verify Part 1 validation output and screenshots."""

    verification = read_text(
        "reports/hw06/raw/part1_verification.txt"
    )

    required_screenshots = [
        "part1_mongodb_create_success.png",
        "part1_mongodb_delete_success.png",
        "part1_mongodb_final_database.png",
        "part1_mongodb_get_one_success.png",
        "part1_mongodb_list_success.png",
        "part1_mongodb_update_success.png",
        "part1_validation_invalid_date.png",
        "part1_validation_invalid_status.png",
        "part1_validation_missing_title.png",
    ]

    missing = [
        name
        for name in required_screenshots
        if not (SCREENSHOT_ROOT / name).is_file()
    ]

    passed = (
        "PASS" in verification
        and not missing
    )

    record(
        "Part 1 MongoDB evidence",
        passed,
        (
            "verification output and 9 screenshots found"
            if passed
            else f"missing screenshots: {missing}"
        ),
    )


def verify_part2() -> None:
    """Verify Part 2 memory evidence."""

    conversation = read_json(
        "reports/hw06/raw/"
        "part2_ten_message_conversation.json"
    )
    memory = read_json(
        "reports/hw06/raw/"
        "part2_memory_result.json"
    )
    aggregate = read_json(
        "reports/hw06/raw/"
        "part2_aggregate_result.json"
    )

    conversation_count = len(conversation)
    recent_count = len(
        memory["recent_messages"]
    )
    message_count = sum(
        row["count"]
        for row in aggregate[
            "daily_message_counts"
        ]
    )

    passed = (
        conversation_count == 10
        and recent_count == 16
        and message_count == 20
        and memory["latest_session_summary"]
        is not None
        and memory["latest_lifetime_summary"]
        is not None
        and len(memory["recent_episodes"]) == 5
    )

    record(
        "Part 2 memory evidence",
        passed,
        (
            f"{conversation_count} turns, "
            f"{message_count} stored messages, "
            f"{len(memory['recent_episodes'])} episodes"
        ),
    )


def verify_memory_probes() -> None:
    """Verify the five fixed probes and 1–5 rubric."""

    probe_path = (
        REPORT_ROOT / "memory_probes.yaml"
    )

    with probe_path.open(
        "r",
        encoding="utf-8",
    ) as file:
        data = yaml.safe_load(file)

    probes = data["probes"]
    scores = data["scoring_rubric"]["scores"]

    passed = (
        len(probes) == 5
        and len(
            {
                probe["id"]
                for probe in probes
            }
        ) == 5
        and {
            int(score)
            for score in scores
        } == {1, 2, 3, 4, 5}
        and all(
            probe["expected_criteria"][
                "required_facts"
            ]
            for probe in probes
        )
    )

    record(
        "Memory probes",
        passed,
        "5 fixed probes and scores 1–5 verified",
    )


def verify_part3_windows() -> None:
    """Verify short-term window and probe results."""

    window_data = read_json(
        "reports/hw06/raw/"
        "part3_short_term_results.json"
    )
    probe_data = read_json(
        "reports/hw06/raw/"
        "part3_probe_results.json"
    )

    settings = window_data["settings"]
    probe_rows = probe_data["results"]

    windows = {
        item["window_size"]
        for item in settings
    }

    required_metric_fields = [
        "mean_prompt_tokens_per_turn",
        "mean_request_latency_ms",
        "mean_probe_quality_score",
    ]

    passed = (
        len(settings) == 3
        and windows == {4, 12, 30}
        and len(probe_rows) == 15
        and all(
            all(
                field in item
                for field in required_metric_fields
            )
            for item in settings
        )
    )

    record(
        "Part 3 window experiments",
        passed,
        (
            f"windows={sorted(windows)}, "
            f"probe results={len(probe_rows)}"
        ),
    )


def verify_part3_compression() -> None:
    """Verify the memory-saving policy comparison."""

    data = read_json(
        "reports/hw06/raw/"
        "part3_compression_results.json"
    )

    compressed = data["compressed"]
    comparison = data["comparison"]

    passed = (
        compressed["policy"]
        == "recent_four_eviction"
        and compressed[
            "effective_retained_messages"
        ] == 4
        and comparison[
            "prompt_token_savings_percent"
        ] == 43.21
        and comparison[
            "probe_quality_change"
        ] == 0.6
    )

    record(
        "Part 3 compression policy",
        passed,
        (
            "recent-four eviction, "
            "43.21% prompt-token savings, "
            "+0.6 probe-quality change"
        ),
    )


def verify_part3_cost() -> None:
    """Verify the 300,000-turn cost estimate."""

    data = read_json(
        "reports/hw06/raw/"
        "part3_cost_estimate.json"
    )

    workload = data["workload"]
    pricing = data["pricing_assumptions"]
    best = data["best_setting"]
    worst = data["worst_setting"]

    passed = (
        workload["conversations"] == 10000
        and workload["turns_per_conversation"] == 30
        and workload["total_turns"] == 300000
        and pricing[
            "input_usd_per_1_million_tokens"
        ] == 1.0
        and pricing[
            "output_usd_per_1_million_tokens"
        ] == 5.0
        and best["setting"]
        == "baseline_window_4"
        and best["projected_total_cost_usd"]
        == 678.68
        and worst["setting"]
        == "baseline_window_30"
        and worst[
            "projected_total_cost_usd"
        ] == 1014.74
    )

    record(
        "Part 3 cost estimate",
        passed,
        "best=$678.68 and worst=$1,014.74",
    )


def verify_request_metrics() -> None:
    """Verify raw JSONL request metrics."""

    path = (
        RAW_ROOT / "chat_request_metrics.jsonl"
    )

    records = [
        json.loads(line)
        for line in path.read_text(
            encoding="utf-8"
        ).splitlines()
        if line.strip()
    ]

    required_fields = {
        "prompt_tokens",
        "completion_tokens",
        "system_primer_tokens",
        "long_term_summary_tokens",
        "short_term_window_tokens",
        "episodic_fact_tokens",
        "request_latency_ms",
    }

    passed = (
        len(records) > 0
        and all(
            required_fields.issubset(record_data)
            for record_data in records
        )
    )

    record(
        "Request metrics",
        passed,
        f"{len(records)} complete JSONL records",
    )


def verify_part4() -> None:
    """Verify file-memory and consolidation evidence."""

    command_data = read_json(
        "reports/hw06/raw/"
        "part4_memory_command_results.json"
    )
    consolidation = read_json(
        "reports/hw06/raw/"
        "part4_consolidation_results.json"
    )
    compliance = read_json(
        "reports/hw06/raw/"
        "part4_instruction_compliance.json"
    )

    command_names = set(
        command_data["commands"]
    )

    required_commands = {
        "/memory",
        "/compact",
        "/dream",
        "/help",
    }

    more_than_40 = consolidation[
        "more_than_40_lines"
    ]
    more_than_24 = consolidation[
        "more_than_24_hours"
    ]

    passed = (
        command_names == required_commands
        and consolidation["before_count"] == 18
        and consolidation["after_count"] == 16
        and more_than_40["needed"]
        and more_than_40["too_many_lines"]
        and more_than_24["needed"]
        and more_than_24[
            "older_than_24_hours"
        ]
        and all(
            compliance[
                "agent_instruction_compliance"
            ].values()
        )
    )

    consolidation_55 = read_json(
        "reports/hw06/raw/"
        "part4_55_line_consolidation.json"
    )

    consolidation_55_ok = (
        consolidation_55[
            "original_relevant_line_count"
        ]
        == 55
        and consolidation_55[
            "duplicate_fact_group_count"
        ]
        >= 3
        and consolidation_55[
            "contradictions_found"
        ]
        >= 3
        and consolidation_55[
            "consolidated_relevant_line_count"
        ]
        < 40
        and consolidation_55[
            "consolidated_below_40_lines"
        ]
        is True
        and not consolidation_55[
            "incorrectly_resolved_contradictions"
        ]
        and consolidation_55[
            "real_memory_file_changed"
        ]
        is False
    )

    original_55_exists = (
        REPOSITORY_ROOT
        / "reports/hw06/raw/"
        "MEMORY_55_lines_original.md"
    ).is_file()

    consolidated_55_exists = (
        REPOSITORY_ROOT
        / "reports/hw06/raw/"
        "MEMORY_55_lines_consolidated.md"
    ).is_file()

    screenshot_55_exists = (
        SCREENSHOT_ROOT
        / "part4_55_line_consolidation.png"
    ).is_file()

    passed = (
        passed
        and consolidation_55_ok
        and original_55_exists
        and consolidated_55_exists
        and screenshot_55_exists
    )

    record(
        "Part 4 file memory",
        passed,
        (
            "4 commands, consolidation 18→16, "
            "55→37 controlled consolidation, "
            "3 contradictions explicitly resolved, "
            "and instruction compliance verified"
        ),
    )


def verify_agent_and_memory_files() -> None:
    """Verify durable instruction and memory files."""

    agent = read_text("AGENT.md")
    memory = read_text("MEMORY.md")

    instruction_count = sum(
        line.startswith("- ")
        for line in agent.splitlines()
    )
    category_count = sum(
        line.startswith("## ")
        for line in agent.splitlines()
    )
    memory_fact_count = sum(
        line.startswith("- ")
        for line in memory.splitlines()
    )

    required_categories = [
        "Project Description",
        "Technology Stack",
        "Coding Conventions",
        "Testing Approach",
        "Prohibited Actions",
    ]

    passed = (
        instruction_count >= 5
        and category_count >= 3
        and all(
            category in agent
            for category in required_categories
        )
        and "Last-Consolidated:" in memory
        and memory_fact_count > 0
    )

    record(
        "AGENT.md and MEMORY.md",
        passed,
        (
            f"{instruction_count} instructions, "
            f"{category_count} categories, "
            f"{memory_fact_count} durable facts"
        ),
    )


def verify_documentation() -> None:
    """Verify documentation and representative screenshots."""

    required_screenshots = [
        "part2_aggregate_endpoint.png",
        "part2_conversation_success.png",
        "part2_memory_endpoint.png",
        "part2_mongodb_memory_collections.png",
        "part3_memory_cost_results.png",
        "part4_file_memory_verification.png",
    ]

    missing = [
        name
        for name in required_screenshots
        if not (SCREENSHOT_ROOT / name).is_file()
    ]

    documents = [
        REPORT_ROOT / "AI_USE.md",
        REPORT_ROOT / "METRICS.md",
        REPORT_ROOT / "RUN_LOG.txt",
        REPORT_ROOT
        / "reproducible_run_instructions.md",
    ]

    passed = (
        not missing
        and all(
            path.is_file()
            and path.stat().st_size > 0
            for path in documents
        )
    )

    record(
        "Documentation and screenshots",
        passed,
        (
            "required documents and screenshots found"
            if passed
            else f"missing screenshots: {missing}"
        ),
    )


def main() -> None:
    """Run all Homework 6 verification checks."""

    print("DATA 260 Homework 6 Verification")
    print("=" * 42)

    verify_required_files()
    verify_python_compilation()
    verify_api_routes()
    verify_local_services()
    verify_part1()
    verify_part2()
    verify_memory_probes()
    verify_part3_windows()
    verify_part3_compression()
    verify_part3_cost()
    verify_request_metrics()
    verify_part4()
    verify_agent_and_memory_files()
    verify_documentation()

    passed_count = sum(
        result["passed"]
        for result in results
    )
    total_count = len(results)
    all_passed = passed_count == total_count

    verification = {
        "homework": 6,
        "student": {
            "name": "Srija Taduri",
            "student_id": "019166082",
            "student_id_suffix": "6082",
        },
        "repository": (
            "https://github.com/"
            "srijataduri/data260-6082"
        ),
        "branch": "hw6",
        "all_passed": all_passed,
        "passed_checks": passed_count,
        "total_checks": total_count,
        "checks": results,
    }

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )
    OUTPUT_PATH.write_text(
        json.dumps(
            verification,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    print("=" * 42)
    print(
        "FINAL SUMMARY: "
        f"{passed_count}/{total_count} checks passed"
    )
    print(
        f"Verification file: {OUTPUT_PATH}"
    )

    if not all_passed:
        raise SystemExit(1)

    print(
        "PASS: Homework 6 verification succeeded."
    )


if __name__ == "__main__":
    main()