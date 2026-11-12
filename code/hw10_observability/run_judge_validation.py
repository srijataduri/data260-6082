"""Validate the local LLM judge against frozen human labels."""

from __future__ import annotations

import csv
import json
import math
import subprocess
from pathlib import Path
from statistics import mean
from typing import Any

from deepeval.metrics import GEval
from deepeval.test_case import (
    LLMTestCase,
    SingleTurnParams,
)
from scipy.stats import spearmanr

from hw10_observability.config import (
    EVAL_CASES_FILE,
    HUMAN_LABELS_FILE,
    JUDGE_VALIDATION_FILE,
    SID4,
    STUDENT_NAME,
)
from hw10_observability.local_judge import (
    OllamaDeepEvalJudge,
)

FROZEN_COMMIT = "e9fd85d1adfa2dd0ee0148524654d69347a319fa"

CHECKPOINT_PATH = Path("reports/hw10/raw/part3/judge_validation_checkpoint.json")
SCORES_PATH = Path("reports/hw10/raw/part3/judge_scores.csv")

EVALUATION_STEPS = [
    ("Determine whether the Writer draft directly answers the transit question."),
    ("Check whether the draft provides useful and actionable operational details."),
    ("Check whether the response is clear, relevant, and free of unsupported claims."),
    ("Assign an overall helpfulness score using the requested scale."),
]


def git_output(
    *arguments: str,
) -> bytes:
    """Run Git and return its standard output."""

    result = subprocess.run(
        ["git", *arguments],
        check=True,
        capture_output=True,
    )
    return result.stdout


def verify_frozen_inputs() -> None:
    """Confirm cases and labels equal the frozen commit."""

    git_output(
        "merge-base",
        "--is-ancestor",
        FROZEN_COMMIT,
        "HEAD",
    )

    paths = (
        EVAL_CASES_FILE,
        HUMAN_LABELS_FILE,
    )

    for path in paths:
        committed = git_output(
            "show",
            f"{FROZEN_COMMIT}:{path.as_posix()}",
        )
        current = path.read_bytes()

        if current != committed:
            raise RuntimeError(f"{path} differs from frozen commit {FROZEN_COMMIT[:7]}")


def load_cases() -> list[dict[str, Any]]:
    """Load the 20 frozen Writer cases."""

    payload = json.loads(
        EVAL_CASES_FILE.read_text(
            encoding="utf-8",
        )
    )
    cases = payload["cases"]

    if len(cases) != 20:
        raise RuntimeError("Expected exactly 20 evaluation cases")

    return cases


def load_human_labels() -> dict[str, int]:
    """Load the frozen human labels."""

    with HUMAN_LABELS_FILE.open(
        "r",
        encoding="utf-8",
        newline="",
    ) as handle:
        rows = list(csv.DictReader(handle))

    labels = {row["case_id"]: int(row["human_label"]) for row in rows}

    if len(labels) != 20:
        raise RuntimeError("Expected exactly 20 human labels")

    if not all(1 <= label <= 5 for label in labels.values()):
        raise RuntimeError("Human labels must use the 1-5 scale")

    return labels


def load_checkpoint() -> dict[str, Any]:
    """Load completed judge calls if available."""

    if not CHECKPOINT_PATH.exists():
        return {
            "frozen_commit": FROZEN_COMMIT,
            "runs": {
                "1": {},
                "2": {},
                "3": {},
            },
        }

    checkpoint = json.loads(
        CHECKPOINT_PATH.read_text(
            encoding="utf-8",
        )
    )

    if checkpoint.get("frozen_commit") != FROZEN_COMMIT:
        raise RuntimeError("Checkpoint uses a different frozen commit")

    return checkpoint


def save_checkpoint(
    checkpoint: dict[str, Any],
) -> None:
    """Save progress after every judge call."""

    CHECKPOINT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )
    CHECKPOINT_PATH.write_text(
        json.dumps(
            checkpoint,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


def score_on_five_point_scale(
    raw_score: float,
) -> int:
    """Convert DeepEval's score to an integer 1-5."""

    if 0.0 <= raw_score <= 1.0:
        converted = round(1.0 + (4.0 * raw_score))
    else:
        converted = round(raw_score)

    return max(
        1,
        min(
            5,
            int(converted),
        ),
    )


def judge_case(
    judge: OllamaDeepEvalJudge,
    case: dict[str, Any],
) -> dict[str, Any]:
    """Judge one Writer draft."""

    metric = GEval(
        name="Writer Helpfulness",
        evaluation_steps=EVALUATION_STEPS,
        evaluation_params=[
            SingleTurnParams.INPUT,
            SingleTurnParams.ACTUAL_OUTPUT,
        ],
        model=judge,
        async_mode=False,
    )

    test_case = LLMTestCase(
        input=case["question"],
        actual_output=case["writer_draft"],
    )

    metric.measure(test_case)

    raw_score = float(metric.score)
    score = score_on_five_point_scale(raw_score)

    return {
        "score": score,
        "raw_score": round(
            raw_score,
            6,
        ),
        "reason": str(metric.reason or "").strip(),
    }


def correlation(
    first: list[float],
    second: list[float],
) -> float | None:
    """Return Spearman correlation or None."""

    result = spearmanr(
        first,
        second,
    )
    value = float(result.statistic)

    if math.isnan(value):
        return None

    return round(
        value,
        6,
    )


def main() -> None:
    """Run three judge passes and summarize results."""

    verify_frozen_inputs()
    cases = load_cases()
    human_labels = load_human_labels()
    checkpoint = load_checkpoint()
    judge = OllamaDeepEvalJudge()

    print(f"Student: {STUDENT_NAME} | SID4: {SID4}")
    print("HOMEWORK 10 PART 3: LOCAL JUDGE VALIDATION")
    print("=" * 76)
    print(
        "Frozen commit:",
        FROZEN_COMMIT,
    )
    print("Cases:", len(cases))
    print("Judge runs: 3")
    print("Judge:", judge.get_model_name())
    print("=" * 76)

    for run_number in range(1, 4):
        run_key = str(run_number)
        completed = checkpoint["runs"][run_key]

        for case_number, case in enumerate(
            cases,
            start=1,
        ):
            case_id = case["case_id"]

            if case_id in completed:
                print(
                    f"[run {run_number}] "
                    f"[{case_number:02d}/20] "
                    f"{case_id} already completed",
                    flush=True,
                )
                continue

            print(
                f"[run {run_number}] [{case_number:02d}/20] judging {case_id}...",
                flush=True,
            )

            result = judge_case(
                judge,
                case,
            )
            completed[case_id] = result
            save_checkpoint(checkpoint)

            print(
                f"  score={result['score']} raw={result['raw_score']}",
                flush=True,
            )

    human_scores = [human_labels[case["case_id"]] for case in cases]

    run_scores: dict[str, list[int]] = {}

    for run_number in range(1, 4):
        run_key = str(run_number)
        run_scores[run_key] = [
            int(checkpoint["runs"][run_key][case["case_id"]]["score"]) for case in cases
        ]

    average_scores = [
        round(
            mean(
                [
                    run_scores["1"][index],
                    run_scores["2"][index],
                    run_scores["3"][index],
                ]
            ),
            3,
        )
        for index in range(len(cases))
    ]

    per_run_metrics: list[dict[str, Any]] = []

    for run_number in range(1, 4):
        scores = run_scores[str(run_number)]
        absolute_differences = [
            abs(human - judge_score)
            for human, judge_score in zip(
                human_scores,
                scores,
                strict=True,
            )
        ]

        per_run_metrics.append(
            {
                "run": run_number,
                "spearman_correlation": (
                    correlation(
                        human_scores,
                        scores,
                    )
                ),
                "mean_absolute_difference": round(
                    mean(absolute_differences),
                    6,
                ),
            }
        )

    average_differences = [
        abs(human - judge_score)
        for human, judge_score in zip(
            human_scores,
            average_scores,
            strict=True,
        )
    ]

    primary_spearman = correlation(
        human_scores,
        average_scores,
    )
    primary_mad = round(
        mean(average_differences),
        6,
    )

    repeated_comparisons: list[int] = []

    for scores in (
        run_scores["2"],
        run_scores["3"],
    ):
        repeated_comparisons.extend(
            abs(current - original)
            for current, original in zip(
                scores,
                run_scores["1"],
                strict=True,
            )
        )

    changed_comparisons = sum(difference != 0 for difference in repeated_comparisons)
    comparison_count = len(repeated_comparisons)
    change_rate = round(
        (changed_comparisons / comparison_count * 100),
        3,
    )

    cases_with_any_change = sum(
        len(
            {
                run_scores["1"][index],
                run_scores["2"][index],
                run_scores["3"][index],
            }
        )
        > 1
        for index in range(len(cases))
    )

    trust_conditions = {
        "spearman_at_least_0_70": (
            primary_spearman is not None and primary_spearman >= 0.70
        ),
        "mad_at_most_1_00": (primary_mad <= 1.0),
        "repeat_score_change_at_most_10_percent": (change_rate <= 10.0),
    }
    trusted_for_gating = all(trust_conditions.values())

    if trusted_for_gating:
        conclusion = (
            "The local judge met the selected "
            "agreement and repeatability thresholds. "
            "It can support deployment gating with "
            "continued human review and monitoring."
        )
    else:
        conclusion = (
            "The local judge did not meet every "
            "selected agreement and repeatability "
            "threshold. It should not independently "
            "gate deployment. Human review remains "
            "required."
        )

    additional_evidence = [
        ("Collect labels from a second human reviewer and adjudicate disagreements."),
        ("Validate on more municipal-transit questions and failure cases."),
        ("Monitor judge drift and disagreement after model or prompt changes."),
    ]

    per_case: list[dict[str, Any]] = []

    for index, case in enumerate(cases):
        case_id = case["case_id"]

        per_case.append(
            {
                "case_id": case_id,
                "question": case["question"],
                "writer_draft": (case["writer_draft"]),
                "human_label": (human_scores[index]),
                "run_1": checkpoint["runs"]["1"][case_id],
                "run_2": checkpoint["runs"]["2"][case_id],
                "run_3": checkpoint["runs"]["3"][case_id],
                "average_judge_score": (average_scores[index]),
                "absolute_difference": round(
                    average_differences[index],
                    3,
                ),
            }
        )

    output = {
        "student": STUDENT_NAME,
        "sid4": SID4,
        "frozen_commit": FROZEN_COMMIT,
        "case_count": len(cases),
        "judge": judge.get_model_name(),
        "framework": "DeepEval GEval",
        "scale": {
            "minimum": 1,
            "maximum": 5,
        },
        "per_run_metrics": per_run_metrics,
        "primary_metrics": {
            "score_source": ("Mean of three judge runs"),
            "spearman_correlation": (primary_spearman),
            "mean_absolute_difference": (primary_mad),
        },
        "repeatability": {
            "comparison_method": ("Run 2 and Run 3 compared independently with Run 1"),
            "comparison_count": (comparison_count),
            "changed_comparisons": (changed_comparisons),
            "change_rate_percent": (change_rate),
            "mean_absolute_score_change": round(
                mean(repeated_comparisons),
                6,
            ),
            "maximum_score_change": max(repeated_comparisons),
            "cases_with_any_change": (cases_with_any_change),
        },
        "trust_assessment": {
            "conditions": trust_conditions,
            "trusted_for_deployment_gating": (trusted_for_gating),
            "conclusion": conclusion,
            "additional_evidence_needed": (additional_evidence),
        },
        "per_case": per_case,
    }

    JUDGE_VALIDATION_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )
    JUDGE_VALIDATION_FILE.write_text(
        json.dumps(
            output,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    with SCORES_PATH.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "case_id",
                "human_label",
                "judge_run_1",
                "judge_run_2",
                "judge_run_3",
                "average_judge_score",
                "absolute_difference",
            ],
            lineterminator="\n",
        )
        writer.writeheader()

        for item in per_case:
            writer.writerow(
                {
                    "case_id": item["case_id"],
                    "human_label": (item["human_label"]),
                    "judge_run_1": (item["run_1"]["score"]),
                    "judge_run_2": (item["run_2"]["score"]),
                    "judge_run_3": (item["run_3"]["score"]),
                    "average_judge_score": (item["average_judge_score"]),
                    "absolute_difference": (item["absolute_difference"]),
                }
            )

    print()
    print("=" * 76)
    print("VALIDATION RESULTS")
    print("-" * 76)

    for item in per_run_metrics:
        print(
            f"Run {item['run']}: "
            f"Spearman="
            f"{item['spearman_correlation']} | "
            f"MAD="
            f"{item['mean_absolute_difference']}"
        )

    print("-" * 76)
    print(
        "Primary Spearman:",
        primary_spearman,
    )
    print(
        "Primary MAD:     ",
        primary_mad,
    )
    print(
        "Changed repeated comparisons:",
        f"{changed_comparisons}/{comparison_count}",
        f"({change_rate:.3f}%)",
    )
    print(
        "Cases with any score change:",
        f"{cases_with_any_change}/20",
    )
    print(
        "Trusted for deployment gating:",
        trusted_for_gating,
    )
    print("Conclusion:", conclusion)
    print("=" * 76)
    print("PASS: FROZEN HUMAN LABELS VERIFIED")
    print("PASS: 20 CASES JUDGED THREE TIMES")
    print("PASS: SPEARMAN AND MAD CALCULATED")
    print("PASS: REPEATABILITY MEASURED")
    print("PASS: TRUST ASSESSMENT COMPLETED")
    print(f"Saved: {JUDGE_VALIDATION_FILE}")
    print(f"Saved: {SCORES_PATH}")


if __name__ == "__main__":
    main()
