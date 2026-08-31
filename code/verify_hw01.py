"""Verify the required DATA 260 Homework 1 artifacts."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = ROOT / "reports" / "hw01"
RAW_DIR = REPORT_DIR / "raw"
SCREENSHOT_DIR = REPORT_DIR / "screenshots"

OUTPUT_PATH = REPORT_DIR / "verification.json"


def add_check(
    checks: list[dict[str, object]],
    name: str,
    passed: bool,
    details: str,
) -> None:
    """Add one verification result."""

    checks.append(
        {
            "name": name,
            "passed": passed,
            "details": details,
        }
    )


def main() -> int:
    """Run all verification checks."""

    checks: list[dict[str, object]] = []

    required_files = [
        ROOT / "DOMAIN_SCHEMA.md",
        ROOT / "AGENT.md",
        ROOT / "README.md",
        ROOT / "code" / "web_application" / "index.html",
        ROOT / "code" / "web_application" / "app.js",
        ROOT / "code" / "Dockerfile",
        ROOT / "code" / "agents_demo.py",
        ROOT / "code" / "hw1_client.py",
        ROOT / "src" / "model_client.py",
        REPORT_DIR / "RUN_LOG.txt",
        REPORT_DIR / "METRICS.md",
        REPORT_DIR / "AI_USE.md",
        REPORT_DIR / "reproducible_run_instructions.md",
        REPORT_DIR / "cases" / "nondeterminism_input.json",
        RAW_DIR / "nondeterminism_runs.json",
        RAW_DIR / "nondeterminism_metrics.json",
        RAW_DIR / "hw1_client_session.txt",
    ]

    missing_files = [
        str(path.relative_to(ROOT))
        for path in required_files
        if not path.exists()
    ]

    add_check(
        checks,
        "required_files",
        not missing_files,
        (
            "All required files are present."
            if not missing_files
            else f"Missing files: {missing_files}"
        ),
    )

    html_path = (
        ROOT
        / "code"
        / "web_application"
        / "index.html"
    )

    html = (
        html_path.read_text(encoding="utf-8")
        if html_path.exists()
        else ""
    )

    html_requirements = [
        "<title>HW1-Srija Taduri</title>",
        "<h1>Municipal Transit Incident</h1>",
        "autofocus",
        'type="email"',
        "<textarea",
        "Service Delay",
        "Vehicle Breakdown",
        "Traffic Collision",
        "Safety Incident",
        "I agree to the terms and conditions.",
        '<script src="app.js"></script>',
    ]

    missing_html = [
        item
        for item in html_requirements
        if item not in html
    ]

    add_check(
        checks,
        "html_requirements",
        not missing_html,
        (
            "HTML requirements are present."
            if not missing_html
            else f"Missing HTML text: {missing_html}"
        ),
    )

    javascript_path = (
        ROOT
        / "code"
        / "web_application"
        / "app.js"
    )

    javascript = (
        javascript_path.read_text(encoding="utf-8")
        if javascript_path.exists()
        else ""
    )

    javascript_requirements = [
        "const validateIncidentForm = () =>",
        "description.length <= 25",
        "!termsAccepted",
        "JSON.stringify",
        "JSON.parse",
        "incidentTitle, submitterEmail",
        "...parsedIncident",
        "submissionDate",
        "createSubmissionCounter",
    ]

    missing_javascript = [
        item
        for item in javascript_requirements
        if item not in javascript
    ]

    add_check(
        checks,
        "javascript_requirements",
        not missing_javascript,
        (
            "JavaScript requirements are present."
            if not missing_javascript
            else f"Missing JavaScript text: {missing_javascript}"
        ),
    )

    results_path = RAW_DIR / "nondeterminism_runs.json"

    try:
        records = json.loads(
            results_path.read_text(encoding="utf-8")
        )
    except Exception:
        records = []

    temperature_0_count = sum(
        record.get("temperature") == 0.0
        for record in records
    )

    temperature_07_count = sum(
        record.get("temperature") == 0.7
        for record in records
    )

    experiment_valid = (
        len(records) == 40
        and temperature_0_count == 20
        and temperature_07_count == 20
        and all(
            len(record.get("tags", [])) == 3
            for record in records
        )
        and all(
            len(record.get("summary", "").split()) <= 25
            for record in records
        )
    )

    add_check(
        checks,
        "nondeterminism_experiment",
        experiment_valid,
        (
            f"Total={len(records)}, "
            f"temperature_0.0={temperature_0_count}, "
            f"temperature_0.7={temperature_07_count}"
        ),
    )

    expected_screenshots = [
        "part1_description_validation.png",
        "part1_terms_validation.png",
        "part1_javascript_console.png",
        "part2_agent_pipeline.png",
        "part4_stats_after_turn3.png",
        "part4_stats_after_turn5.png",
    ]

    missing_screenshots = [
        name
        for name in expected_screenshots
        if not (SCREENSHOT_DIR / name).exists()
    ]

    add_check(
        checks,
        "screenshots",
        not missing_screenshots,
        (
            "Expected screenshots are present."
            if not missing_screenshots
            else f"Missing screenshots: {missing_screenshots}"
        ),
    )

    try:
        with urlopen(
            "http://localhost:8682",
            timeout=5,
        ) as response:
            web_status = response.status
    except (URLError, TimeoutError):
        web_status = 0

    add_check(
        checks,
        "docker_web_application",
        web_status == 200,
        f"HTTP status from localhost:8682 = {web_status}",
    )

    passed = all(
        bool(check["passed"])
        for check in checks
    )

    verification = {
        "homework": "hw01",
        "sid4": "6082",
        "domain_id": 2,
        "domain": "Municipal transit incidents",
        "verified_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "passed": passed,
        "checks": checks,
    }

    OUTPUT_PATH.write_text(
        json.dumps(
            verification,
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )

    print(json.dumps(verification, indent=2))

    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())