"""Evaluate one end-to-end Kafka pipeline result."""

from __future__ import annotations

import json
from pathlib import Path

from hw10_observability.config import (
    PIPELINE_EVALUATION_FILE,
)
from hw10_observability.evaluator import (
    PipelineEvaluator,
)
from hw10_observability.trace_store import (
    TraceStore,
)

INPUT_PATH = Path("reports/hw10/raw/part4/instrumented_smoke_result.json")


def main() -> None:
    """Evaluate the captured cache-miss pipeline."""

    smoke_result = json.loads(INPUT_PATH.read_text(encoding="utf-8"))
    pipeline_record = smoke_result["cache_miss"]

    evaluator = PipelineEvaluator()
    result = evaluator.evaluate(pipeline_record)

    trace_store = TraceStore()
    complete_trace = trace_store.get_trace(result["trace_id"])

    output = {
        "student": "Srija Taduri",
        "sid4": 6082,
        "evaluation": result,
        "complete_trace": complete_trace,
    }

    PIPELINE_EVALUATION_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )
    PIPELINE_EVALUATION_FILE.write_text(
        json.dumps(
            output,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    print("Student: Srija Taduri | SID4: 6082")
    print("HOMEWORK 10 PART 2: PIPELINE EVALUATION")
    print("=" * 76)
    print(
        "Trace ID:",
        result["trace_id"],
    )
    print(
        "Judge:",
        result["judge_model"],
    )
    print(
        "Framework:",
        result["framework"],
    )
    print("-" * 76)
    print(
        "Plan Quality:",
        result["plan_quality"]["score"],
        "/ 5",
    )
    print(
        "Reason:",
        result["plan_quality"]["reason"],
    )
    print("-" * 76)
    print(
        "Writer Helpfulness:",
        result["writer_helpfulness"]["score"],
        "/ 5",
    )
    print(
        "Reason:",
        result["writer_helpfulness"]["reason"],
    )
    print("-" * 76)
    print(
        "Final Answer Helpfulness:",
        result["final_answer_helpfulness"]["score"],
        "/ 5",
    )
    print(
        "Reason:",
        result["final_answer_helpfulness"]["reason"],
    )
    print("-" * 76)
    print(
        "Draft score:",
        result["final_vs_draft"]["draft_score"],
    )
    print(
        "Final score:",
        result["final_vs_draft"]["final_score"],
    )
    print(
        "Difference:",
        result["final_vs_draft"]["difference"],
    )
    print(
        "Interpretation:",
        result["final_vs_draft"]["interpretation"],
    )
    print(
        "Coordination:",
        result["coordination_interpretation"],
    )
    print("-" * 76)
    print(
        "Trace stages:",
        [span["stage"] for span in complete_trace],
    )
    print("=" * 76)

    assert result["trace_id"] == result["correlation_id"]
    assert 1 <= result["plan_quality"]["score"] <= 5
    assert 1 <= result["writer_helpfulness"]["score"] <= 5
    assert 1 <= result["final_answer_helpfulness"]["score"] <= 5
    assert complete_trace[-1]["stage"] == "evaluation"
    assert complete_trace[-1]["status"] == "ok"

    print("PASS: PLAN QUALITY EVALUATED")
    print("PASS: WRITER HELPFULNESS EVALUATED")
    print("PASS: FINAL ANSWER HELPFULNESS EVALUATED")
    print("PASS: FINAL-VS-DRAFT COMPARISON COMPLETED")
    print("PASS: EVALUATION SPAN RECORDED")
    print(f"Saved: {PIPELINE_EVALUATION_FILE}")


if __name__ == "__main__":
    main()
