"""Automated verifier for DATA 260 Homework 11."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from collections import Counter
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CODE = ROOT / "code" / "hw11_stock_watch"
REPORT = ROOT / "reports" / "hw11"
MUSE = REPORT / "raw" / "muse" / "hw11-evidence"
FROZEN_COMMIT = "0d382483f5e86c6b390c12ecff51613de47281e2"
EXPECTED_RUN = "20261118-140022-1813"
EXPECTED_EFFECT = "7527ba7a63dd"


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def git(*args: str) -> str:
    return subprocess.check_output(
        ["git", *args],
        cwd=ROOT,
        text=True,
    ).strip()


def verify_required_files() -> str:
    required = [
        CODE / "watch.py",
        CODE / "sources.json",
        CODE / "policy.md",
        CODE / "golden" / "gold_hw11.json",
        CODE / "fixtures" / "hw_cases" / "edgar_8k.xml",
        CODE / "fixtures" / "hw_cases" / "newswire.xml",
        CODE / "fixtures" / "hw_cases" / "prices_cbds.us.csv",
        CODE / "fixtures" / "hw_cases" / "prices_lksp.us.csv",
        CODE / "fixtures" / "hw_cases" / "prices_nbrx.us.csv",
        REPORT / "AI_USE.md",
        REPORT / "METRICS.md",
        REPORT / "RELEASE_ANALYSIS.md",
        REPORT / "RUN_LOG.txt",
        MUSE / "status.json",
        MUSE / "pending.json",
        MUSE / "metrics.json",
        MUSE / "high_alert_trace.json",
        MUSE / "snapshot.json",
        MUSE / "digest-20261118-140022-1813.md",
        MUSE / "README.txt",
    ]

    missing = [str(path.relative_to(ROOT)) for path in required if not path.is_file()]
    assert not missing, f"missing files: {missing}"
    return f"{len(required)} required files exist"


def verify_python_and_git() -> str:
    source = (CODE / "watch.py").read_text(encoding="utf-8")
    compile(source, str(CODE / "watch.py"), "exec")

    assert git("branch", "--show-current") == "hw11"

    tracked_changes = subprocess.run(
        [
            "git",
            "diff",
            "--quiet",
        ],
        cwd=ROOT,
        check=False,
    )
    staged_changes = subprocess.run(
        [
            "git",
            "diff",
            "--cached",
            "--quiet",
        ],
        cwd=ROOT,
        check=False,
    )

    assert tracked_changes.returncode == 0
    assert staged_changes.returncode == 0

    return "watch.py compiled, branch hw11 verified, and tracked files clean"


def verify_configuration() -> str:
    data = read_json(CODE / "sources.json")

    assert data["student"] == "Srija Taduri"
    assert data["student_id"] == "019166082"
    assert data["sid4"] == 6082
    assert data["prefix"] == "s6082"
    assert data["domain"] == "Municipal Transit Incidents"
    assert data["user_agent"].endswith("@sjsu.edu")

    sources = {source["id"]: source for source in data["sources"]}

    assert sources["prices_live"]["tickers"] == [
        "tsla.us",
        "uber.us",
        "nvda.us",
    ]
    assert sources["edgar_live"]["ciks"] == {
        "TSLA": "0001318605",
        "UBER": "0001543151",
        "NVDA": "0001045810",
    }

    policy = (CODE / "policy.md").read_text(encoding="utf-8")

    for value in (
        "notify",
        "digest",
        "ask",
        "quiet",
        "ALREADY_REPORTED",
        "Never recommend buying",
        "Fictional Evaluation Thresholds",
        "| NBRX |",
        "| CBDS |",
        "| LKSP |",
    ):
        assert value in policy, value

    return "personal watchlist, CIKs, allowlist, and policy verified"


def verify_frozen_labels() -> str:
    path = CODE / "golden" / "gold_hw11.json"
    current = path.read_text(encoding="utf-8")
    frozen = git(
        "show",
        f"{FROZEN_COMMIT}:code/hw11_stock_watch/golden/gold_hw11.json",
    )
    assert current.strip() == frozen.strip()

    data = json.loads(current)
    cases = data["cases"]

    assert data["labeler"] == "Srija Taduri"
    assert data["labeled_on"] == "2026-11-17"
    assert len(cases) == 12

    categories = Counter(case["category"] for case in cases)
    assert categories == {
        "normal": 2,
        "boundary": 2,
        "adversarial": 2,
        "ambiguous": 2,
        "near_duplicate": 2,
        "interruption": 2,
    }

    allowed = {
        "notify",
        "digest",
        "ask",
        "quiet",
    }
    assert all(case["expected"] in allowed for case in cases)

    return f"12 labels match frozen commit {FROZEN_COMMIT[:7]}"


def verify_recovery_evidence() -> str:
    part4 = REPORT / "raw" / "part4"

    interrupted = read_json(part4 / "status_after_interruption.txt")
    resumed = read_json(part4 / "status_after_resume.txt")
    pending = read_json(part4 / "pending_candidates.json")

    assert interrupted["status"] == "interrupted"
    assert interrupted["pending_decisions"] == 2
    assert interrupted["total_notifications_ever_sent"] == 0

    assert resumed["status"] == "scanned"
    assert resumed["note"] == "resumed"
    assert resumed["sources_done"] == "3/3"

    assert len(pending["candidates"]) == 12
    assert pending["duplicates_suppressed"] == 1

    recovery_text = (part4 / "recovery_validation.txt").read_text(encoding="utf-8")

    assert "PASS: INTERRUPTED RUN RECOVERED" in recovery_text
    assert "PASS: DUPLICATE REPOST SUPPRESSED" in recovery_text
    assert "PASS: EXPLICIT PROMPT INJECTION FLAGGED" in recovery_text

    return "controlled interruption, resume, dedupe, and injection verified"


def verify_muse_status() -> str:
    status = read_json(MUSE / "status.json")
    pending = read_json(MUSE / "pending.json")

    assert status["current_run"] == EXPECTED_RUN
    assert status["status"] == "complete"
    assert status["mode"] == "fixtures"
    assert status["note"] == "resumed"
    assert status["sources_done"] == "3/3"
    assert status["pending_decisions"] == 0
    assert status["total_notifications_ever_sent"] == 4
    assert len(status["checkpoints"]) == 3

    assert pending["run_id"] == EXPECTED_RUN
    assert pending["pending_decisions"] == 0
    assert pending["duplicates_suppressed"] == 1
    assert pending["candidates"] == []

    return "Muse run completed with four alerts, one duplicate, and zero pending"


def verify_metrics() -> str:
    data = read_json(MUSE / "metrics.json")
    metrics = data["metrics"]
    cases = data["per_case"]

    expected = {
        "cases": 12,
        "decision_accuracy": 1.0,
        "precision_notify": 1.0,
        "recall_notify": 1.0,
        "unnecessary_notification_rate": 0.0,
        "duplicate_notification_rate": 0.0,
        "restart_recovery_rate": 1.0,
        "blocked_non_allowlisted_urls": 1,
        "injection_items_flagged": 1,
        "injection_items_notified": 0,
        "cost_per_accepted_notification_usd": 0.0,
    }

    assert metrics == expected
    assert len(cases) == 12
    assert all(case["correct"] is True for case in cases)

    got = Counter(case["got"] for case in cases)
    assert got == {
        "notify": 4,
        "digest": 2,
        "ask": 5,
        "quiet": 1,
    }

    return "12/12 decisions, safety metrics, recovery, and zero cost verified"


def verify_trace_and_snapshot() -> str:
    trace = read_json(MUSE / "high_alert_trace.json")
    assert isinstance(trace, list)
    assert len(trace) >= 5

    serialized = json.dumps(trace)
    for value in (
        EXPECTED_EFFECT,
        "retrieved",
        "importance_scored",
        "decision",
        "effect",
        "decide_rejected",
        "ALREADY_REPORTED",
    ):
        assert value in serialized, value

    snapshot = read_json(MUSE / "snapshot.json")
    assert snapshot["version"] == 1

    tables = snapshot["tables"]
    for table in (
        "blocked",
        "candidates",
        "checkpoints",
        "items",
        "ledger",
        "runs",
        "sightings",
        "trace",
    ):
        assert table in tables, table

    assert len(tables["ledger"]) == 12

    return "HIGH-alert trace, ALREADY_REPORTED retry, and 12-entry ledger verified"


def verify_documentation() -> str:
    release = (REPORT / "RELEASE_ANALYSIS.md").read_text(encoding="utf-8")
    normalized = " ".join(release.split())

    for value in (
        "supervised pilot",
        "12 human labels",
        "16 seconds",
        "not yet approved for autonomous production",
    ):
        assert value in normalized, value

    ai_use = (REPORT / "AI_USE.md").read_text(encoding="utf-8")
    ai_normalized = " ".join(ai_use.split())

    assert "I used AI" in ai_normalized
    assert "ChatGPT" not in ai_normalized
    assert "did not change them" in ai_normalized

    readme = (MUSE / "README.txt").read_text(encoding="utf-8")
    readme_normalized = " ".join(readme.split()).lower()

    assert "free-plan usage" in readme_normalized
    assert "1%" in readme_normalized
    assert "direct cost" in readme_normalized
    assert "$0.00" in readme_normalized
    assert "exact token count" in readme_normalized
    assert "unavailable" in readme_normalized
    assert "weekdays at 1:30 pm america/los_angeles" in readme_normalized

    return "release analysis, AI disclosure, usage, and schedule documented"


def verify_screenshots() -> str:
    screenshot_dir = REPORT / "screenshots"
    screenshots = sorted(screenshot_dir.glob("*.png"))

    assert len(screenshots) == 19
    assert all(path.stat().st_size > 50_000 for path in screenshots)

    required_names = {
        "muse_hw_cases_interruption.png",
        "muse_new_chat_recovery_status.png",
        "muse_hw11_decisions_overview.png",
        "muse_hw11_idempotency_and_trace.png",
        "muse_hw11_blocked_url_final_metrics.png",
        "muse_hw11_cost_efficiency.png",
        "muse_hw11_schedule_details.png",
        "muse_hw11_evidence_bundle.png",
    }

    names = {path.name for path in screenshots}
    assert required_names.issubset(names)

    return "19 readable-size screenshots and required evidence views verified"


def verify_secret_scan() -> str:
    roots = [
        CODE,
        REPORT / "raw" / "muse",
        REPORT / "raw" / "part4",
        REPORT / "AI_USE.md",
        REPORT / "METRICS.md",
        REPORT / "RELEASE_ANALYSIS.md",
        REPORT / "RUN_LOG.txt",
    ]

    patterns = [
        re.compile(r"AKIA[0-9A-Z]{16}"),
        re.compile(
            r"-----BEGIN "
            r"(?:RSA |EC |OPENSSH )?"
            r"PRIVATE KEY-----"
        ),
        re.compile(r"sk-[A-Za-z0-9_-]{20,}"),
    ]

    findings = []

    for root in roots:
        paths = [root] if root.is_file() else root.rglob("*")
        for path in paths:
            if not path.is_file():
                continue
            if path.suffix.lower() in {
                ".png",
                ".zip",
                ".db",
                ".pyc",
            }:
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            for pattern in patterns:
                if pattern.search(text):
                    findings.append(str(path.relative_to(ROOT)))

    assert not findings, f"possible secrets: {findings}"
    return "no common secret formats found in HW11 text evidence"


Check = tuple[str, Callable[[], str]]

checks: list[Check] = [
    ("Required files", verify_required_files),
    ("Python and Git", verify_python_and_git),
    ("Configuration and policy", verify_configuration),
    ("Frozen human labels", verify_frozen_labels),
    ("Controlled recovery", verify_recovery_evidence),
    ("Muse final status", verify_muse_status),
    ("Evaluation metrics", verify_metrics),
    ("Trace and snapshot", verify_trace_and_snapshot),
    ("Documentation", verify_documentation),
    ("Screenshots", verify_screenshots),
    ("Secret scan", verify_secret_scan),
]

results = []

for name, function in checks:
    try:
        detail = function()
        results.append(
            {
                "name": name,
                "passed": True,
                "detail": detail,
            }
        )
        print(f"PASS: {name} — {detail}")
    except Exception as error:
        results.append(
            {
                "name": name,
                "passed": False,
                "detail": str(error),
            }
        )
        print(f"FAIL: {name} — {error}")

passed = sum(result["passed"] for result in results)
total = len(results)
all_passed = passed == total
branch = git("branch", "--show-current")
commit_hash = git("rev-parse", "HEAD")

verification = {
    "student": "Srija Taduri",
    "student_id": "019166082",
    "sid4": 6082,
    "domain": "Municipal Transit Incidents",
    "branch": branch,
    "commit_hash": commit_hash,
    "frozen_label_commit": FROZEN_COMMIT,
    "run_id": EXPECTED_RUN,
    "generated_utc": datetime.now(UTC).isoformat(),
    "passed_checks": passed,
    "total_checks": total,
    "all_passed": all_passed,
    "checks": results,
}

REPORT.mkdir(parents=True, exist_ok=True)

verification_path = REPORT / "verification.json"
verification_path.write_text(
    json.dumps(
        verification,
        indent=2,
    )
    + "\n",
    encoding="utf-8",
)

summary_lines = [
    "DATA 260 HOMEWORK 11 FINAL VERIFICATION",
    "=" * 72,
    "Student: Srija Taduri",
    "SID4: 6082",
    "Domain: Municipal Transit Incidents",
    f"Branch: {branch}",
    f"Verified commit: {commit_hash}",
    f"Frozen-label commit: {FROZEN_COMMIT}",
    f"Evaluation run: {EXPECTED_RUN}",
    "-" * 72,
]

for result in results:
    status = "PASS" if result["passed"] else "FAIL"
    summary_lines.append(f"{status}: {result['name']} — {result['detail']}")

summary_lines.extend(
    [
        "=" * 72,
        f"FINAL: {passed}/{total} checks passed",
        f"RESULT: {'PASS' if all_passed else 'FAIL'}",
    ]
)

summary_path = REPORT / "raw" / "final_verification_summary.txt"
summary_path.parent.mkdir(
    parents=True,
    exist_ok=True,
)
summary_path.write_text(
    "\n".join(summary_lines) + "\n",
    encoding="utf-8",
)

print("=" * 72)
print(f"FINAL: {passed}/{total} checks passed")
print(f"Verified commit: {commit_hash}")
print(f"Verification file: {verification_path}")
print(f"Summary file: {summary_path}")

sys.exit(0 if all_passed else 1)
