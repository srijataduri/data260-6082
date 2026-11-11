"""Interactively collect human helpfulness labels."""

from __future__ import annotations

import csv
import json
from datetime import (
    UTC,
    datetime,
)
from pathlib import Path

from hw10_observability.config import (
    EVAL_CASES_FILE,
    HUMAN_LABELS_FILE,
    JUDGE_CASE_COUNT,
    STUDENT_NAME,
)


def load_existing_labels(
    path: Path,
) -> dict[str, dict[str, str]]:
    """Load partial labels for safe resume."""

    if not path.exists():
        return {}

    with path.open(
        "r",
        encoding="utf-8",
        newline="",
    ) as handle:
        return {row["case_id"]: row for row in csv.DictReader(handle)}


def save_labels(
    labels: list[dict[str, object]],
) -> None:
    """Write current human labels."""

    HUMAN_LABELS_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with HUMAN_LABELS_FILE.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "case_id",
                "human_label",
                "labeled_by",
                "labeled_at",
            ],
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(labels)


def read_label() -> int:
    """Read one valid manual label."""

    while True:
        value = input("Your helpfulness label (1-5): ").strip()

        try:
            label = int(value)
        except ValueError:
            print("Please enter an integer from 1 through 5.")
            continue

        if 1 <= label <= 5:
            return label

        print("Please enter an integer from 1 through 5.")


def main() -> None:
    """Display each draft and collect labels."""

    data = json.loads(EVAL_CASES_FILE.read_text(encoding="utf-8"))
    cases = data["cases"]

    assert len(cases) == JUDGE_CASE_COUNT

    existing = load_existing_labels(HUMAN_LABELS_FILE)
    labels: list[dict[str, object]] = [
        {
            "case_id": row["case_id"],
            "human_label": int(row["human_label"]),
            "labeled_by": row["labeled_by"],
            "labeled_at": row["labeled_at"],
        }
        for row in existing.values()
    ]

    print("HOMEWORK 10 HUMAN LABELING")
    print("=" * 72)
    print("Judge only how helpful the Writer draft is for the question.")
    print("1=very poor, 2=poor, 3=adequate, 4=good, 5=excellent")
    print("These labels must reflect your own judgment.")
    print("=" * 72)

    for index, case in enumerate(
        cases,
        start=1,
    ):
        case_id = case["case_id"]

        if case_id in existing:
            print(f"Skipping {case_id}: already labeled")
            continue

        print()
        print("=" * 72)
        print(f"CASE {index:02d}/{JUDGE_CASE_COUNT}: {case_id}")
        print("-" * 72)
        print("QUESTION")
        print(case["question"])
        print("-" * 72)
        print("WRITER DRAFT")
        print(case["writer_draft"])
        print("-" * 72)

        label = read_label()

        labels.append(
            {
                "case_id": case_id,
                "human_label": label,
                "labeled_by": (STUDENT_NAME),
                "labeled_at": (datetime.now(UTC).isoformat()),
            }
        )
        save_labels(labels)

        print(f"Saved {case_id} with label {label}.")

    labels_by_id = {str(row["case_id"]): int(row["human_label"]) for row in labels}

    assert len(labels_by_id) == 20
    assert set(labels_by_id) == {case["case_id"] for case in cases}
    assert all(1 <= label <= 5 for label in (labels_by_id.values()))

    print()
    print("=" * 72)
    print(
        "Student:",
        STUDENT_NAME,
    )
    print(
        "Human labels completed:",
        len(labels_by_id),
    )
    print(
        "Labels by score:",
        {
            score: sum(label == score for label in (labels_by_id.values()))
            for score in range(1, 6)
        },
    )
    print("=" * 72)
    print("PASS: 20 HUMAN LABELS RECORDED")
    print("PASS: ALL LABELS USE THE 1-5 SCALE")
    print(f"Saved: {HUMAN_LABELS_FILE}")


if __name__ == "__main__":
    main()
