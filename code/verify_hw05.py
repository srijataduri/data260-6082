"""Automated final verification for DATA 260 Homework 5."""

from __future__ import annotations

import json
import py_compile
from collections import Counter
from pathlib import Path
from typing import Any


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
REPORT_ROOT = REPOSITORY_ROOT / "reports" / "hw05"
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
    """Read a repository text file."""

    return (
        REPOSITORY_ROOT / relative_path
    ).read_text(encoding="utf-8")


def read_json(relative_path: str) -> Any:
    """Read a repository JSON file."""

    with (
        REPOSITORY_ROOT / relative_path
    ).open("r", encoding="utf-8") as file:
        return json.load(file)


def verify_required_files() -> None:
    """Verify the required implementation and report files."""

    required = [
        "code/hw5_backend/migrate_part1.py",
        "code/hw5_backend/agencies.py",
        "code/hw5_mcp/meals_server.py",
        "code/hw5_mcp/s6082_rel_server.py",
        "code/hw5_mcp/retry_policy.py",
        "code/hw5_mcp/run_retry_experiment.py",
        "code/hw5_mcp/safe_dispatcher.py",
        "code/hw5_mcp/test_safe_dispatcher.py",
        "code/hw5_mcp/bounded_agent.py",
        "code/hw5_mcp/test_bounded_agent.py",
        "code/hw5_mcp/run_agent_scenarios.py",
        "reports/hw05/METRICS.md",
        "reports/hw05/TOOL_CONTRACTS.md",
        "reports/hw05/PART3_ANALYSIS.md",
        "reports/hw05/REFLECTION.md",
        "reports/hw05/AI_USE.md",
        "reports/hw05/RUN_LOG.txt",
        "reports/hw05/reproducible_run_instructions.md",
        "reports/hw05/agent_runs.jsonl",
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
            "all required files exist"
            if not missing
            else f"missing: {', '.join(missing)}"
        ),
    )


def verify_python_compilation() -> None:
    """Compile every Homework 5 Python source file."""

    files = sorted(
        (REPOSITORY_ROOT / "code").glob(
            "hw5_backend/*.py"
        )
    )
    files += sorted(
        (REPOSITORY_ROOT / "code").glob(
            "hw5_mcp/*.py"
        )
    )
    files.append(
        REPOSITORY_ROOT / "code" / "verify_hw05.py"
    )

    errors: list[str] = []

    for path in files:
        try:
            py_compile.compile(
                str(path),
                doraise=True,
            )
        except py_compile.PyCompileError as exc:
            errors.append(f"{path.name}: {exc}")

    record(
        "Python compilation",
        not errors,
        (
            f"{len(files)} Python files compiled"
            if not errors
            else "; ".join(errors)
        ),
    )


def verify_database_and_api() -> None:
    """Check the related-table models and HW5 API routes."""

    models = read_text("code/hw4_backend/models.py")
    main = read_text("code/main.py")
    agencies = read_text("code/hw5_backend/agencies.py")
    crud = read_text("code/hw4_backend/crud.py")

    required_model_terms = [
        "class TransitAgency",
        "agency_id",
        "incident_code",
        "affected_vehicle_count",
        "ForeignKey",
    ]

    models_ok = all(
        term in models
        for term in required_model_terms
    )

    required_route_terms = [
        "/api/hw5/agencies",
        "/api/hw5/incidents",
        "/incidents",
    ]

    combined_routes = f"{main}\n{agencies}\n{crud}"

    routes_ok = all(
        term in combined_routes
        for term in required_route_terms
    )

    record(
        "Relational database models",
        models_ok,
        "agency relationship and HW5 incident fields found",
    )
    record(
        "Agency and incident API",
        routes_ok,
        "HW5 agency, incident, and relationship routes found",
    )


def verify_redux() -> None:
    """Verify the Redux Toolkit implementation."""

    package = read_json("frontend/package.json")
    dependencies = package.get("dependencies", {})

    files = [
        REPOSITORY_ROOT
        / "frontend/src/store/store.js",
        REPOSITORY_ROOT
        / "frontend/src/store/incidentsSlice.js",
        REPOSITORY_ROOT
        / "frontend/src/store/agenciesSlice.js",
    ]

    passed = (
        "@reduxjs/toolkit" in dependencies
        and "react-redux" in dependencies
        and all(path.is_file() for path in files)
    )

    record(
        "Redux Toolkit",
        passed,
        "store and incident/agency slices verified",
    )


def verify_mcp_servers() -> None:
    """Verify exact MCP tool counts."""

    meals = read_text(
        "code/hw5_mcp/meals_server.py"
    )
    domain = read_text(
        "code/hw5_mcp/s6082_rel_server.py"
    )

    meals_count = meals.count("@mcp.tool")
    domain_count = domain.count("@mcp.tool")

    record(
        "TheMealDB MCP server",
        meals_count == 4,
        f"tool count: {meals_count}",
    )
    record(
        "Domain MCP server",
        domain_count == 3,
        f"tool count: {domain_count}",
    )

    envelope_terms = [
        '"ok"',
        '"data"',
        '"error"',
    ]

    record(
        "Domain response envelope",
        all(term in domain for term in envelope_terms),
        "ok, data, and error fields found",
    )


def verify_retry_experiment() -> None:
    """Verify retry configuration and saved call counts."""

    policy = read_text(
        "code/hw5_mcp/retry_policy.py"
    )
    calls = read_json(
        "reports/hw05/raw/part3_retry_calls.json"
    )

    counts = Counter(
        float(call["failure_rate"])
        for call in calls
    )

    passed = (
        "VERIFY_SEED = 266082" in policy
        and len(calls) == 150
        and counts[0.0] == 50
        and counts[0.2] == 50
        and counts[0.5] == 50
    )

    record(
        "Retry experiment",
        passed,
        (
            f"{len(calls)} calls; "
            f"rate counts={dict(counts)}"
        ),
    )


def verify_dispatcher() -> None:
    """Verify dispatcher tests and allowed tool names."""

    dispatcher = read_text(
        "code/hw5_mcp/safe_dispatcher.py"
    )
    output = read_text(
        "reports/hw05/raw/"
        "part4_offline_test_results.txt"
    )

    tools = [
        "search_incidents",
        "incident_detail",
        "aggregate_incidents",
    ]

    passed = (
        "def execute_tool(" in dispatcher
        and all(tool in dispatcher for tool in tools)
        and "9/9 tests passed" in output
    )

    record(
        "Safe dispatcher",
        passed,
        "allowlist and 9/9 offline tests verified",
    )


def verify_bounded_agent() -> None:
    """Verify safety, max_steps, scenarios, and JSONL logs."""

    agent = read_text(
        "code/hw5_mcp/bounded_agent.py"
    )
    offline = read_text(
        "reports/hw05/raw/"
        "part5_offline_test_results.txt"
    )
    scenarios = read_json(
        "reports/hw05/raw/"
        "part5_real_scenarios.json"
    )

    log_path = (
        REPOSITORY_ROOT
        / "reports/hw05/agent_runs.jsonl"
    )

    log_records = [
        json.loads(line)
        for line in log_path.read_text(
            encoding="utf-8"
        ).splitlines()
        if line.strip()
    ]

    scenario_passed = (
        len(scenarios) == 4
        and all(
            item["result"]["status"] == "completed"
            for item in scenarios
        )
        and all(
            any(
                trace.get("action") == "tool"
                for trace in item["result"]["trace"]
            )
            for item in scenarios
        )
    )

    passed = (
        "def domain_safety_check(" in agent
        and "max_steps" in agent
        and "2/2 required offline tests passed" in offline
        and scenario_passed
        and len(log_records) == 4
    )

    record(
        "Bounded Ollama agent",
        passed,
        (
            f"{len(scenarios)} scenarios and "
            f"{len(log_records)} JSONL records verified"
        ),
    )


def verify_documentation() -> None:
    """Verify reflection length and evidence files."""

    reflection = read_text(
        "reports/hw05/REFLECTION.md"
    )
    word_count = len(reflection.split())

    required_screenshots = [
        "part1_database_relationship.png",
        "part1_redux_home_list.png",
        "part2_meals_search_by_name.png",
        "part2_domain_search_success.png",
        "part2_domain_search_invalid.png",
        "part3_retry_demonstrations.png",
        "part3_retry_metrics.png",
        "part4_offline_tests.png",
        "part5_real_scenarios.png",
        "part5_offline_safety_tests.png",
    ]

    missing = [
        name
        for name in required_screenshots
        if not (SCREENSHOT_ROOT / name).is_file()
    ]

    record(
        "Reflection length",
        200 <= word_count <= 300,
        f"{word_count} words",
    )
    record(
        "Evidence screenshots",
        not missing,
        (
            "all representative screenshots found"
            if not missing
            else f"missing: {', '.join(missing)}"
        ),
    )


def main() -> None:
    """Run all Homework 5 verification checks."""

    print("DATA 260 Homework 5 Verification")
    print("=" * 42)

    verify_required_files()
    verify_python_compilation()
    verify_database_and_api()
    verify_redux()
    verify_mcp_servers()
    verify_retry_experiment()
    verify_dispatcher()
    verify_bounded_agent()
    verify_documentation()

    passed_count = sum(
        result["passed"]
        for result in results
    )
    total_count = len(results)
    all_passed = passed_count == total_count

    verification = {
        "homework": 5,
        "student_id_suffix": "6082",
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
        ),
        encoding="utf-8",
    )

    print("=" * 42)
    print(
        f"FINAL SUMMARY: "
        f"{passed_count}/{total_count} checks passed"
    )
    print(f"Verification file: {OUTPUT_PATH}")

    if not all_passed:
        raise SystemExit(1)

    print("PASS: Homework 5 verification succeeded.")


if __name__ == "__main__":
    main()