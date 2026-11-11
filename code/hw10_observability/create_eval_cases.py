"""Create 20 frozen municipal-transit Writer drafts."""

from __future__ import annotations

import json
import uuid
from datetime import (
    UTC,
    datetime,
)

from hw8_kafka.writer import process_task

from hw10_observability.config import (
    EVAL_CASES_FILE,
    JUDGE_CASE_COUNT,
    OLLAMA_MODEL,
    SID4,
    STUDENT_NAME,
)

QUESTION_PLANS = [
    (
        "What should a dispatcher record for a Route 22 service delay?",
        (
            "1. Identify the route, location, "
            "and start time. "
            "2. Record the known cause and "
            "estimated duration. "
            "3. Note affected stops and any "
            "service adjustments."
        ),
    ),
    (
        "What should dispatch do first when a bus breaks down with passengers?",
        (
            "1. Confirm passenger safety and "
            "the vehicle's exact location. "
            "2. Check for injuries or "
            "accessibility needs. "
            "3. Arrange assistance or a "
            "replacement vehicle."
        ),
    ),
    (
        "What information should staff record after a minor transit collision?",
        ("Record the vehicle numbers and contact a supervisor."),
    ),
    (
        "How should staff respond when a station elevator stops working?",
        (
            "1. Confirm the outage. "
            "2. Post alternate-access directions. "
            "3. Notify maintenance and record "
            "accessibility impacts."
        ),
    ),
    (
        "What details should be documented when a passenger reports a lost child?",
        ("Discuss the station's normal cleaning schedule and advertising displays."),
    ),
    (
        "What should a controller record after a signal malfunction delays trains?",
        (
            "1. Record the affected signal and "
            "time discovered. "
            "2. Note affected lines and delays. "
            "3. Record technician notifications "
            "and restoration time."
        ),
    ),
    (
        "How should dispatch document an overcrowded bus stop?",
        ("Count the waiting passengers and write down the stop number."),
    ),
    (
        "What should staff do after finding an unattended bag at a station?",
        (
            "1. Keep people away from the item. "
            "2. Notify security using established "
            "procedures. "
            "3. Record the exact location, time, "
            "description, and response."
        ),
    ),
    (
        "What should be recorded when a passenger needs emergency medical assistance?",
        ("Record only the passenger's name and continue normal service."),
    ),
    (
        "How should a dispatcher document a wheelchair lift failure?",
        (
            "1. Record vehicle, route, location, "
            "and failure time. "
            "2. Document the passenger's "
            "accessibility need without unnecessary "
            "personal information. "
            "3. Arrange accessible assistance and "
            "record the outcome."
        ),
    ),
    (
        "What should transit staff record after "
        "a fare machine stops accepting payments?",
        ("Record the machine ID, station, failure symptoms, and time reported."),
    ),
    (
        "How should dispatch respond to a bus operator reporting severe weather?",
        ("Tell the operator to be careful."),
    ),
    (
        "What information should be captured when "
        "a route is detoured around construction?",
        (
            "1. Record the effective time and "
            "affected route. "
            "2. List skipped and temporary stops. "
            "3. Record passenger notifications "
            "and the expected end time."
        ),
    ),
    (
        "What should staff document when platform lighting fails at night?",
        ("Replace the lights whenever convenient."),
    ),
    (
        "How should a controller record a radio communication outage?",
        (
            "1. Record affected units and start "
            "time. "
            "2. Note the backup communication "
            "method. "
            "3. Record technical response and "
            "restoration time."
        ),
    ),
    (
        "What should dispatch document when a vehicle is running ahead of schedule?",
        ("Record the route and remind the operator about the timetable."),
    ),
    (
        "What details are needed after a passenger door fails to close properly?",
        (
            "1. Record vehicle, route, location, "
            "and time. "
            "2. Keep the vehicle from moving until "
            "the door is secured. "
            "3. Document maintenance action and "
            "passenger transfer."
        ),
    ),
    (
        "How should staff document a complaint about an operator's conduct?",
        ("Write that a complaint was received and immediately blame the operator."),
    ),
    (
        "What should be recorded when real-time arrival displays show incorrect times?",
        (
            "1. Identify affected displays and "
            "locations. "
            "2. Capture the incorrect information "
            "and comparison source. "
            "3. Record notification, workaround, "
            "and correction time."
        ),
    ),
    (
        "How should dispatch respond when a bus cannot complete its final trip?",
        ("Find another bus."),
    ),
]


def save_cases(
    cases: list[dict[str, object]],
) -> None:
    """Save a reproducible checkpoint."""

    EVAL_CASES_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    payload = {
        "student": STUDENT_NAME,
        "sid4": SID4,
        "domain": ("Municipal Transit Incidents"),
        "source": ("HW8 Writer using local qwen3:8b"),
        "judge_scores_added": False,
        "human_labels_included": False,
        "case_count": len(cases),
        "cases": cases,
    }

    EVAL_CASES_FILE.write_text(
        json.dumps(
            payload,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


def main() -> None:
    """Generate and save twenty Writer drafts."""

    if EVAL_CASES_FILE.exists():
        raise SystemExit(
            "eval_cases.json already exists. "
            "Delete it only if no labels or judge "
            "scores have been created."
        )

    assert len(QUESTION_PLANS) == JUDGE_CASE_COUNT

    cases: list[dict[str, object]] = []

    for index, (
        question,
        plan,
    ) in enumerate(
        QUESTION_PLANS,
        start=1,
    ):
        correlation_id = str(uuid.uuid4())

        result = process_task(
            {
                "correlation_id": (correlation_id),
                "question": question,
                "plan": plan,
            }
        )

        case = {
            "case_id": (f"writer_{index:02d}"),
            "correlation_id": (correlation_id),
            "question": question,
            "plan": plan,
            "writer_draft": (result["draft"]),
            "writer_status": (result["status"]),
            "model": OLLAMA_MODEL,
            "generated_at": (datetime.now(UTC).isoformat()),
        }
        cases.append(case)
        save_cases(cases)

        print(
            f"[{index:02d}/{JUDGE_CASE_COUNT}] Created {case['case_id']}",
            flush=True,
        )

    assert len(cases) == 20
    assert all(case["writer_draft"] for case in cases)

    print()
    print("Student: Srija Taduri | SID4: 6082")
    print("HOMEWORK 10 PART 3: WRITER EVALUATION CASES")
    print("=" * 68)
    print("Cases created:", len(cases))
    print("Human labels:  not created yet")
    print("Judge scores:   not run")
    print("=" * 68)
    print("PASS: 20 WRITER DRAFTS CREATED")
    print(f"Saved: {EVAL_CASES_FILE}")


if __name__ == "__main__":
    main()
