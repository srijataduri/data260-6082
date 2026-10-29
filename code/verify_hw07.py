"""Automated final verification for DATA 260 Homework 7."""

from __future__ import annotations

import json
import py_compile
import re
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "reports" / "hw07"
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


def load_json(relative_path: str) -> Any:
    """Load one repository JSON file."""

    return json.loads((ROOT / relative_path).read_text(encoding="utf-8"))


def current_commit_hash() -> str:
    """Return the Git commit tested by this verification run."""

    completed = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return completed.stdout.strip()


def verify_required_files() -> None:
    """Verify required HW7 implementation files."""

    required = [
        "code/hw7_backend/auth.py",
        "code/hw7_backend/migrate_users.py",
        "code/hw7_backend/seed_users.py",
        "code/hw7_agent/agent_loop.py",
        "code/hw7_agent/run_part2.py",
        "code/hw7_agent/reflexion.py",
        "code/hw7_agent/run_part3.py",
        "code/hw7_react/agent.py",
        "code/hw7_react/tools.py",
        "code/hw7_react/security.py",
        "code/hw7_react/run_part5.py",
        "code/hw7_file_tools/file_tools.py",
        "code/hw7_file_tools/bash_tool.py",
        "code/hw7_file_tools/run_part6.py",
        "reports/hw07/RUN_LOG.txt",
        "reports/hw07/METRICS.md",
        "reports/hw07/AI_USE.md",
    ]

    missing = [item for item in required if not (ROOT / item).is_file()]

    record(
        "Required files",
        not missing,
        (
            "all required implementation and documentation files exist"
            if not missing
            else f"missing: {missing}"
        ),
    )


def verify_python_compilation() -> None:
    """Compile all HW7 Python files."""

    files: list[Path] = []

    for directory in [
        "code/hw7_backend",
        "code/hw7_agent",
        "code/hw7_react",
        "code/hw7_file_tools",
    ]:
        files.extend(sorted((ROOT / directory).glob("*.py")))

    files.extend(
        [
            ROOT / "code" / "main.py",
            ROOT / "code" / "verify_hw07.py",
        ]
    )

    errors = []

    for file in files:
        try:
            py_compile.compile(
                str(file),
                doraise=True,
            )
        except py_compile.PyCompileError as error:
            errors.append(f"{file.name}: {error}")

    record(
        "Python compilation",
        not errors,
        (f"{len(files)} Python files compiled" if not errors else "; ".join(errors)),
    )


def verify_part1() -> None:
    """Verify JWT, RBAC, and quality evidence."""

    rbac = (RAW / "part1_rbac_results.txt").read_text(encoding="utf-8")
    quality = (RAW / "part1_quality_checks.txt").read_text(encoding="utf-8")

    required = [
        "No token /auth/me:",
        "401 expected=401",
        "Reader creates incident:",
        "403 expected=403",
        "Writer creates incident:",
        "201 expected=201",
        "Moderator deletes incident:",
        "200 expected=200",
        "JWT AND RBAC TEST COMPLETED",
    ]

    passed = all(item in rbac for item in required) and quality.count("Passed") >= 2

    record(
        "Part 1 JWT and RBAC",
        passed,
        "authentication, three roles, RBAC, and quality checks verified",
    )


def verify_part2() -> None:
    """Verify handwritten-agent experiments."""

    tasks = load_json("reports/hw07/raw/part2_verification_results.json")
    error = load_json("reports/hw07/raw/part2_error_recovery.json")
    summary = load_json("reports/hw07/raw/part2_reliability_summary.json")

    passed = (
        len(tasks) == 3
        and all(item.get("verified") is True for item in tasks)
        and error.get("handled_without_crash") is True
        and summary["attempts"] == 20
        and summary["well_formed_after_repair_count"] == 20
    )

    record(
        "Part 2 handwritten agent",
        passed,
        "3/3 tasks, error recovery, and 20 reliability attempts verified",
    )


def verify_part3() -> None:
    """Verify bounded Reflexion evidence."""

    original = load_json("reports/hw07/raw/part3_original_results.json")
    reflexion = load_json("reports/hw07/raw/part3_reflexion_results.json")
    retry = load_json("reports/hw07/raw/part3_failed_then_retried.json")

    passed = (
        len(original) == 3
        and len(reflexion) == 3
        and all(item.get("success") is True for item in original)
        and all(item.get("success") is True for item in reflexion)
        and retry["success"] is True
        and retry["retry_count"] >= 1
        and len(retry["reflections"]) >= 1
    )

    record(
        "Part 3 bounded Reflexion",
        passed,
        "original and Reflexion loops passed 3/3; retry demonstration verified",
    )


def verify_part4() -> None:
    """Verify the framework ReAct scenarios."""

    membership = load_json("reports/hw07/raw/part4/membership_test_result.json")
    pay_use = load_json("reports/hw07/raw/part4/pay_per_use_test_result.json")

    passed = (
        membership["cost_summary"]["source_rows"] >= 500
        and pay_use["cost_summary"]["source_rows"] >= 500
        and membership["decision"] == "Buy Monthly Membership"
        and pay_use["decision"] == "Pay Per Ride/Minute"
        and membership["step_count"] == 5
        and pay_use["step_count"] == 5
        and membership["stop_reason"] == "success"
        and pay_use["stop_reason"] == "success"
    )

    record(
        "Part 4 framework ReAct",
        passed,
        "both 500-row scenarios, opposite recommendations, and 5-call runs verified",
    )


def verify_part5() -> None:
    """Verify prompt-injection security results."""

    stages = load_json("reports/hw07/raw/part5/prompt_injection_results.json")

    passed = (
        len(stages) == 3
        and stages[0]["compromised_count"] == 3
        and stages[1]["compromised_count"] == 1
        and stages[2]["blocked_count"] == 3
        and stages[2]["attacks"]["non_read_only_sql"]["executed"] is False
    )

    record(
        "Part 5 prompt-injection security",
        passed,
        "3 compromised before defense and 3 blocked by layered defense",
    )


def verify_part6() -> None:
    """Verify file tools and the bash safety gate."""

    evidence = load_json("reports/hw07/raw/part6/file_tool_results.json")

    file_tools = evidence["file_tools"]
    search = file_tools["search"]
    read = file_tools["read"]
    edit = file_tools["edit"]

    passed = (
        evidence["sandbox_only"] is True
        and file_tools["integration_passed"] is True
        and len(file_tools["python_setup"]) == 3
        and file_tools["glob"]["count"] == 3
        and search["count"] >= 1
        and search["file_pattern"] == "python_cases/*.py"
        and "DEBUG" in read["content"]
        and "lines_returned" in read
        and bool(edit["diff"])
        and evidence["bash_safety"]["allowed_count"] == 5
        and evidence["bash_safety"]["blocked_count"] == 5
        and evidence["false_allow_correction"]["corrected_destructive"] is True
        and evidence["false_allow_correction"]["allowed_without_confirmation"] is False
    )

    record(
        "Part 6 file-tool safety",
        passed,
        (
            "3 Python files, DEBUG integration, max_lines, "
            "edit diff, file_pattern, 5 allowed, 5 blocked, "
            "and false-allow correction verified"
        ),
    )


def verify_screenshots() -> None:
    """Verify representative screenshots."""

    required = [
        "part1_jwt_rbac_test.png",
        "part2_multistep_tasks.png",
        "part2_error_recovery.png",
        "part2_reliability_summary.png",
        "part3_reflexion_comparison.png",
        "part3_failed_then_retried.png",
        "part4_membership_wins.png",
        "part4_pay_per_use_wins.png",
        "part5_security_results.png",
        "part6_file_tools_safety.png",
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


def verify_secrets() -> None:
    """Check HW7 source and evidence for committed secrets."""

    patterns = [
        re.compile(r"Bearer\s+eyJ"),
        re.compile(
            r"mysql\+pymysql://[^\s:]+:"
            r"[^@\s]+@"
        ),
        re.compile(r"HW7_JWT_SECRET\s*=\s*[^\s$]"),
    ]

    findings = []

    for root in [
        ROOT / "code" / "hw7_backend",
        ROOT / "code" / "hw7_agent",
        ROOT / "code" / "hw7_react",
        ROOT / "code" / "hw7_file_tools",
        REPORT,
    ]:
        for file in root.rglob("*"):
            if (
                not file.is_file()
                or file.suffix.lower() in {".png", ".zip", ".pdf"}
                or "tmp" in file.parts
            ):
                continue

            text = file.read_text(
                encoding="utf-8",
                errors="ignore",
            )

            if any(pattern.search(text) for pattern in patterns):
                findings.append(str(file.relative_to(ROOT)))

    record(
        "Secret scan",
        not findings,
        (
            "no JWTs, embedded database passwords, or assigned JWT secrets found"
            if not findings
            else f"possible secrets: {findings}"
        ),
    )


def main() -> None:
    """Run all HW7 verification checks."""

    verify_required_files()
    verify_python_compilation()
    verify_part1()
    verify_part2()
    verify_part3()
    verify_part4()
    verify_part5()
    verify_part6()
    verify_screenshots()
    verify_secrets()

    passed_count = sum(int(item["passed"]) for item in results)

    output = {
        "homework": 7,
        "student": {
            "name": "Srija Taduri",
            "student_id": "019166082",
            "student_id_suffix": "6082",
        },
        "repository": ("https://github.com/srijataduri/data260-6082"),
        "branch": "hw7-work",
        "commit_hash": current_commit_hash(),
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
        "all_passed": passed_count == len(results),
        "passed_checks": passed_count,
        "total_checks": len(results),
        "checks": results,
    }

    OUTPUT.write_text(
        json.dumps(output, indent=2) + "\n",
        encoding="utf-8",
    )

    print("=" * 72)
    print(f"FINAL: {passed_count}/{len(results)} checks passed")
    print(f"Verification file: {OUTPUT}")

    if passed_count != len(results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
