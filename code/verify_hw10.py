"""Final automated verification for DATA 260 Homework 10."""

from __future__ import annotations

import compileall
import json
import re
import subprocess
import sys
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CODE_ROOT = ROOT / "code"
REPORT_ROOT = ROOT / "reports" / "hw10"
RAW_ROOT = REPORT_ROOT / "raw"

VERIFICATION_PATH = REPORT_ROOT / "verification.json"
SUMMARY_PATH = RAW_ROOT / "final_verification_summary.txt"

FROZEN_COMMIT = "e9fd85d1adfa2dd0ee0148524654d69347a319fa"

CheckFunction = Callable[[], str]


def read_json(path: Path) -> dict:
    """Read one JSON object."""

    return json.loads(
        path.read_text(
            encoding="utf-8",
        )
    )


def git_output(*arguments: str) -> str:
    """Run a read-only Git command."""

    result = subprocess.run(
        ["git", *arguments],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def require_files() -> str:
    """Verify required implementation and evidence files."""

    required = [
        "requirements-hw10.txt",
        "code/hw10_observability/__init__.py",
        "code/hw10_observability/config.py",
        "code/hw10_observability/trace_store.py",
        "code/hw10_observability/instrumented_agents.py",
        "code/hw10_observability/observability_service.py",
        "code/hw10_observability/run_trace_smoke.py",
        "code/hw10_observability/local_judge.py",
        "code/hw10_observability/evaluator.py",
        "code/hw10_observability/run_pipeline_evaluation.py",
        "code/hw10_observability/create_eval_cases.py",
        "code/hw10_observability/label_eval_cases.py",
        "code/hw10_observability/run_judge_validation.py",
        "code/hw10_observability/run_failure_trace.py",
        "code/hw10_observability/run_latency_experiment.py",
        "code/hw10_observability/dashboard.py",
        "data/hw10/eval_cases.json",
        "data/hw10/human_labels.csv",
        "data/hw10/request_metrics.jsonl",
        "data/hw10/trace_spans.jsonl",
        "reports/hw10/RUN_LOG.txt",
        "reports/hw10/METRICS.md",
        "reports/hw10/AI_USE.md",
        "reports/hw10/raw/part2/pipeline_evaluation.json",
        "reports/hw10/raw/part3/judge_validation.json",
        "reports/hw10/raw/part3/judge_scores.csv",
        "reports/hw10/raw/part4/failed_trace_result.json",
        "reports/hw10/raw/part4/instrumented_smoke_result.json",
        "reports/hw10/raw/part4/latency_experiment.json",
        "reports/hw10/raw/part4/latency_stage_table.csv",
    ]

    missing = [relative for relative in required if not (ROOT / relative).is_file()]

    if missing:
        raise AssertionError("Missing required files: " + ", ".join(missing))

    return f"{len(required)} required implementation and evidence files exist"


def verify_compilation() -> str:
    """Compile the complete HW10 Python package."""

    package = CODE_ROOT / "hw10_observability"
    success = compileall.compile_dir(
        package,
        quiet=1,
        force=True,
    )

    if not success:
        raise AssertionError("HW10 Python compilation failed")

    verifier = compileall.compile_file(
        Path(__file__),
        quiet=1,
        force=True,
    )

    if not verifier:
        raise AssertionError("Verifier compilation failed")

    return "all HW10 Python files compiled"


def verify_configuration() -> str:
    """Verify the personalized HW10 configuration."""

    sys.path.insert(
        0,
        str(CODE_ROOT),
    )

    from hw10_observability import config

    assert config.SID4 == 6082
    assert config.PORT_BASE == 10682
    assert config.PREFIX == "s6082"
    assert config.DOMAIN_ID == 2
    assert config.STUDENT_NAME == "Srija Taduri"
    assert config.STUDENT_ID == "019166082"
    assert config.DOMAIN == "Municipal Transit Incidents"
    assert config.OLLAMA_MODEL == "qwen3:8b"
    assert config.STREAMLIT_PORT == 10682
    assert config.INBOX_TOPIC == "s6082_inbox"
    assert config.TASKS_TOPIC == "s6082_tasks"
    assert config.DRAFTS_TOPIC == "s6082_drafts"
    assert config.FINAL_TOPIC == "s6082_final"
    assert config.JUDGE_CASE_COUNT == 20
    assert config.JUDGE_REPEAT_RUNS == 3
    assert config.LATENCY_REQUEST_COUNT == 50

    return "SID4, prefix, port, domain, model, topics, and experiment sizes verified"


def verify_dashboard() -> str:
    """Verify the required Streamlit dashboard pages."""

    dashboard = (CODE_ROOT / "hw10_observability" / "dashboard.py").read_text(
        encoding="utf-8",
    )

    required_terms = [
        "Summary",
        "Evaluation",
        "Trace Lookup",
        "Semantic-cache hit rate",
        "End-to-end p50",
        "End-to-end p95",
        "Pipeline evaluation",
        "Human-versus-judge validation",
        "Full request journey",
        "st.cache_data",
    ]

    missing = [term for term in required_terms if term not in dashboard]

    if missing:
        raise AssertionError("Dashboard requirements missing: " + ", ".join(missing))

    return "Summary, Evaluation, Trace Lookup, metrics, and caching verified"


def verify_pipeline_evaluation() -> str:
    """Verify Part 2 evaluation results."""

    path = RAW_ROOT / "part2" / "pipeline_evaluation.json"
    data = read_json(path)
    evaluation = data["evaluation"]

    assert evaluation["plan_quality"]["score"] == 5
    assert evaluation["writer_helpfulness"]["score"] == 5
    assert evaluation["final_answer_helpfulness"]["score"] == 5
    assert evaluation["final_vs_draft"]["draft_score"] == 5
    assert evaluation["final_vs_draft"]["final_score"] == 5
    assert evaluation["final_vs_draft"]["difference"] == 0

    trace = data["complete_trace"]
    stages = [span["stage"] for span in trace]

    assert stages[-1] == "evaluation"
    assert all(span["status"] == "ok" for span in trace)

    return (
        "Planner, Writer, Reviewer, final-vs-draft, "
        "reasons, and evaluation span verified"
    )


def verify_frozen_human_data() -> str:
    """Verify the frozen Part 3 inputs."""

    cases = read_json(ROOT / "data/hw10/eval_cases.json")
    case_rows = cases["cases"]

    assert len(case_rows) == 20
    assert cases["judge_scores_added"] is False
    assert cases["human_labels_included"] is False

    labels_path = ROOT / "data/hw10/human_labels.csv"
    label_lines = (
        labels_path.read_text(
            encoding="utf-8",
        )
        .strip()
        .splitlines()
    )

    assert len(label_lines) == 21

    scores = [int(line.split(",")[1]) for line in label_lines[1:]]

    assert len(scores) == 20
    assert all(1 <= score <= 5 for score in scores)

    difference = git_output(
        "diff",
        FROZEN_COMMIT,
        "--",
        "data/hw10/eval_cases.json",
        "data/hw10/human_labels.csv",
    )

    if difference:
        raise AssertionError("Frozen cases or labels changed after the frozen commit")

    return f"20 cases and 20 human labels match frozen commit {FROZEN_COMMIT[:7]}"


def verify_judge_validation() -> str:
    """Verify Part 3 agreement and repeatability."""

    path = RAW_ROOT / "part3" / "judge_validation.json"
    data = read_json(path)

    assert data["case_count"] == 20
    assert len(data["per_case"]) == 20
    assert len(data["per_run_metrics"]) == 3

    text = json.dumps(
        data,
        sort_keys=True,
    )
    summary = (RAW_ROOT / "part3" / "part3_judge_summary.txt").read_text(
        encoding="utf-8",
    )

    assert "0.089856" in text
    assert "1.55" in text
    assert "0.089856" in summary
    assert "1.55" in summary
    assert "Changed comparisons:      0" in summary
    assert "Change rate:              0.000%" in summary
    assert "Trusted for gating:       False" in summary

    return (
        "20 cases, three judge runs, Spearman, MAD, "
        "repeatability, and trust decision verified"
    )


def verify_trace_examples() -> str:
    """Verify hit, miss, and controlled-failure traces."""

    smoke = read_json(RAW_ROOT / "part4" / "instrumented_smoke_result.json")
    failure = read_json(RAW_ROOT / "part4" / "failed_trace_result.json")

    miss_stages = [span["stage"] for span in smoke["miss_trace"]]
    hit_stages = [span["stage"] for span in smoke["hit_trace"]]

    assert miss_stages == [
        "cache_lookup",
        "inbox",
        "planner",
        "tasks",
        "writer",
        "drafts",
        "reviewer",
        "final",
    ]
    assert hit_stages == ["cache_lookup"]
    assert smoke["cache_miss"]["cache_result"] == "miss"
    assert smoke["cache_hit"]["cache_result"] == "hit"

    assert failure["failed_stage"] == "planner"
    assert failure["failure_message"] == "Controlled HW10 failure at planner"

    failed_stages = [span["stage"] for span in failure["trace"]]
    failed_statuses = [span["status"] for span in failure["trace"]]

    assert failed_stages == [
        "cache_lookup",
        "inbox",
        "planner",
    ]
    assert failed_statuses == [
        "ok",
        "ok",
        "error",
    ]

    return "cache hit, successful cache miss, and controlled failed trace verified"


def verify_latency_experiment() -> str:
    """Verify the fixed 50-cache-miss experiment."""

    summary = (RAW_ROOT / "part4" / "part4_latency_summary.txt").read_text(
        encoding="utf-8",
    )
    table = (RAW_ROOT / "part4" / "latency_stage_table.csv").read_text(
        encoding="utf-8",
    )

    required_summary = [
        "Confirmed cache misses: 50/50",
        "Cache hits in experiment: 0",
        "Miss end-to-end p50: 61058.505 ms",
        "Miss end-to-end p95: 88132.189 ms",
        "Dominant contributor: evaluation (57.264%)",
    ]

    for value in required_summary:
        assert value in summary

    required_stages = [
        "cache_lookup",
        "planner",
        "writer",
        "reviewer",
        "queue_wait_total",
        "evaluation",
    ]

    for stage in required_stages:
        assert stage in table

    assert "405.932" in table
    assert "621.929" in table
    assert "34783.463" in table
    assert "50430.105" in table
    assert "57.264" in table

    return (
        "50 confirmed misses, p50, p95, stage "
        "percentages, and dominant contributor verified"
    )


def verify_trace_and_metric_data() -> str:
    """Verify JSONL trace and request-metric evidence."""

    trace_path = ROOT / "data/hw10/trace_spans.jsonl"
    metric_path = ROOT / "data/hw10/request_metrics.jsonl"

    traces = [
        json.loads(line)
        for line in trace_path.read_text(
            encoding="utf-8",
        ).splitlines()
        if line.strip()
    ]
    metrics = [
        json.loads(line)
        for line in metric_path.read_text(
            encoding="utf-8",
        ).splitlines()
        if line.strip()
    ]

    assert len(traces) >= 400
    assert len(metrics) >= 50

    trace_ids = {row["trace_id"] for row in traces}

    assert "e09c6ae3-b38f-474f-91a9-cdda0f017969" in trace_ids
    assert "b7155380-4ba3-4d92-9db9-bcd2e2c6df6a" in trace_ids
    assert "65c21809-6d75-4906-bb7e-c64efb7c7eaf" in trace_ids

    return f"{len(traces)} trace spans and {len(metrics)} request metrics parsed"


def verify_screenshots_and_docs() -> str:
    """Verify dashboard screenshots and documentation."""

    screenshot_directory = REPORT_ROOT / "screenshots"
    expected = {
        "dashboard_summary_metrics.png",
        "dashboard_summary_latency.png",
        "dashboard_pipeline_evaluation.png",
        "dashboard_judge_validation_top.png",
        "dashboard_judge_validation_bottom.png",
        "dashboard_trace_miss_overview.png",
        "dashboard_trace_miss_journey.png",
        "dashboard_trace_failure.png",
    }

    actual = {path.name for path in screenshot_directory.glob("*.png")}

    missing = expected - actual

    if missing:
        raise AssertionError("Missing screenshots: " + ", ".join(sorted(missing)))

    for name in expected:
        size = (screenshot_directory / name).stat().st_size
        assert size > 50_000

    for name in (
        "RUN_LOG.txt",
        "METRICS.md",
        "AI_USE.md",
    ):
        path = REPORT_ROOT / name
        assert path.stat().st_size > 200

    return "eight dashboard screenshots and three documentation files verified"


def verify_secret_scan() -> str:
    """Scan HW10 text files for common secret formats."""

    patterns = {
        "OpenAI-style key": re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"),
        "GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
        "AWS access key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
        "Private key": re.compile(r"BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY"),
    }

    candidates = [
        *(CODE_ROOT / "hw10_observability").glob("*.py"),
        ROOT / "code/verify_hw10.py",
        ROOT / "requirements-hw10.txt",
        REPORT_ROOT / "RUN_LOG.txt",
        REPORT_ROOT / "METRICS.md",
        REPORT_ROOT / "AI_USE.md",
    ]

    findings = []

    for path in candidates:
        text = path.read_text(
            encoding="utf-8",
        )
        for label, pattern in patterns.items():
            if pattern.search(text):
                findings.append(f"{label}: {path.relative_to(ROOT)}")

    if findings:
        raise AssertionError("Potential secrets found: " + "; ".join(findings))

    return "no common secret formats found in HW10 text files"


def main() -> None:
    """Run all final HW10 verification checks."""

    checks: list[tuple[str, CheckFunction]] = [
        ("Required files", require_files),
        ("Python compilation", verify_compilation),
        ("Personal configuration", verify_configuration),
        ("Part 1 dashboard", verify_dashboard),
        ("Part 2 pipeline evaluation", verify_pipeline_evaluation),
        ("Part 3 frozen human data", verify_frozen_human_data),
        ("Part 3 judge validation", verify_judge_validation),
        ("Part 4 trace examples", verify_trace_examples),
        ("Part 4 latency experiment", verify_latency_experiment),
        ("Trace and metric data", verify_trace_and_metric_data),
        ("Evidence and documentation", verify_screenshots_and_docs),
        ("Secret scan", verify_secret_scan),
    ]

    results = []
    passed = 0

    for name, function in checks:
        try:
            detail = function()
        except Exception as error:
            results.append(
                {
                    "name": name,
                    "status": "FAIL",
                    "detail": str(error),
                }
            )
            print(
                f"FAIL: {name} — {error}",
                flush=True,
            )
        else:
            passed += 1
            results.append(
                {
                    "name": name,
                    "status": "PASS",
                    "detail": detail,
                }
            )
            print(
                f"PASS: {name} — {detail}",
                flush=True,
            )

    commit_hash = git_output("rev-parse", "HEAD")
    branch = git_output(
        "branch",
        "--show-current",
    )

    payload = {
        "student": "Srija Taduri",
        "student_id": "019166082",
        "sid4": 6082,
        "domain": "Municipal Transit Incidents",
        "branch": branch,
        "commit_hash": commit_hash,
        "verified_at": datetime.now(UTC).isoformat(),
        "passed_checks": passed,
        "total_checks": len(checks),
        "all_passed": passed == len(checks),
        "checks": results,
    }

    VERIFICATION_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )
    SUMMARY_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    VERIFICATION_PATH.write_text(
        json.dumps(
            payload,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    summary_lines = [
        "DATA 260 HOMEWORK 10 FINAL VERIFICATION",
        "=" * 72,
        "Student: Srija Taduri",
        "SID4: 6082",
        "Domain: Municipal Transit Incidents",
        f"Branch: {branch}",
        f"Verified commit: {commit_hash}",
        "-" * 72,
    ]

    summary_lines.extend(
        (f"{row['status']}: {row['name']} — {row['detail']}") for row in results
    )

    summary_lines.extend(
        [
            "=" * 72,
            (f"FINAL: {passed}/{len(checks)} checks passed"),
            ("RESULT: PASS" if passed == len(checks) else "RESULT: FAIL"),
        ]
    )

    SUMMARY_PATH.write_text(
        "\n".join(summary_lines) + "\n",
        encoding="utf-8",
    )

    print("=" * 72)
    print(f"FINAL: {passed}/{len(checks)} checks passed")
    print(f"Verified commit: {commit_hash[:7]}")
    print(f"Verification file: {VERIFICATION_PATH}")
    print(f"Summary file: {SUMMARY_PATH}")

    if passed != len(checks):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
