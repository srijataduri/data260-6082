"""GEval evaluation for traced pipeline outputs."""

from __future__ import annotations

from typing import Any

from deepeval.metrics import GEval
from deepeval.test_case import (
    LLMTestCase,
    SingleTurnParams,
)

from hw10_observability.local_judge import (
    OllamaDeepEvalJudge,
)
from hw10_observability.trace_store import (
    SpanTimer,
    TraceStore,
)


def _score_on_five_point_scale(
    normalized_score: float,
) -> int:
    """Convert DeepEval 0-1 score to 1-5."""

    bounded = max(
        0.0,
        min(
            1.0,
            float(normalized_score),
        ),
    )

    return int(round(1.0 + 4.0 * bounded))


class PipelineEvaluator:
    """Evaluate plan, draft, and final answer."""

    def __init__(
        self,
        *,
        judge: OllamaDeepEvalJudge | None = None,
        trace_store: TraceStore | None = None,
    ) -> None:
        self.judge = judge or OllamaDeepEvalJudge()
        self.trace_store = trace_store or TraceStore()

    def _measure(
        self,
        *,
        name: str,
        question: str,
        output: str,
        evaluation_steps: list[str],
    ) -> dict[str, Any]:
        """Measure one output using GEval."""

        metric = GEval(
            name=name,
            evaluation_steps=(evaluation_steps),
            evaluation_params=[
                SingleTurnParams.INPUT,
                SingleTurnParams.ACTUAL_OUTPUT,
            ],
            model=self.judge,
            async_mode=False,
            verbose_mode=False,
        )

        test_case = LLMTestCase(
            input=question,
            actual_output=output,
        )

        raw_score = float(
            metric.measure(
                test_case,
                _show_indicator=False,
            )
        )

        return {
            "criterion": name,
            "raw_deepeval_score": round(
                raw_score,
                6,
            ),
            "score": (_score_on_five_point_scale(raw_score)),
            "scale": "1-5",
            "reason": (metric.reason or "No reason returned."),
        }

    def evaluate(
        self,
        record: dict[str, Any],
    ) -> dict[str, Any]:
        """Evaluate one completed pipeline record."""

        trace_id = str(record["trace_id"])
        question = str(record["question"])
        plan = str(record["plan"])
        draft = str(record["draft"])
        answer = str(record["answer"])

        with SpanTimer(
            self.trace_store,
            trace_id,
            "evaluation",
            metadata={
                "judge_model": (self.judge.get_model_name()),
                "framework": ("DeepEval GEval"),
            },
        ):
            plan_result = self._measure(
                name="Plan Quality",
                question=question,
                output=plan,
                evaluation_steps=[
                    ("Check whether the plan directly addresses the transit question."),
                    (
                        "Check whether its steps "
                        "are ordered, practical, "
                        "and useful to the Writer."
                    ),
                    (
                        "Penalize missing required "
                        "actions, irrelevant steps, "
                        "or an answer disguised as "
                        "a plan."
                    ),
                ],
            )

            draft_result = self._measure(
                name="Writer Helpfulness",
                question=question,
                output=draft,
                evaluation_steps=[
                    (
                        "Check whether the draft "
                        "accurately and directly "
                        "answers the question."
                    ),
                    (
                        "Check whether it gives "
                        "useful operational details "
                        "for municipal transit staff."
                    ),
                    (
                        "Penalize unsupported claims, "
                        "missing key details, unsafe "
                        "guidance, or unnecessary text."
                    ),
                ],
            )

            final_result = self._measure(
                name=("Final Answer Helpfulness"),
                question=question,
                output=answer,
                evaluation_steps=[
                    (
                        "Check whether the final "
                        "answer accurately and "
                        "directly answers the question."
                    ),
                    (
                        "Check whether it is clear, "
                        "relevant, concise, safe, and "
                        "operationally useful."
                    ),
                    (
                        "Penalize unsupported claims, "
                        "missing key details, unsafe "
                        "guidance, or unnecessary text."
                    ),
                ],
            )

            difference = final_result["score"] - draft_result["score"]

            if difference > 0:
                improvement = "The Reviewer improved the draft's helpfulness."
            elif difference < 0:
                improvement = (
                    "The final answer scored below "
                    "the Writer draft; Reviewer "
                    "coordination reduced helpfulness."
                )
            else:
                improvement = (
                    "The final answer did not improve "
                    "the Writer draft on the 1-5 "
                    "helpfulness scale."
                )

            average_score = (
                plan_result["score"] + draft_result["score"] + final_result["score"]
            ) / 3.0

            if average_score >= 4.0:
                coordination = (
                    "Planner, Writer, and Reviewer showed strong overall coordination."
                )
            elif average_score >= 3.0:
                coordination = (
                    "The stages coordinated adequately, with room for improvement."
                )
            else:
                coordination = (
                    "The low scores indicate weak coordination across stages."
                )

        return {
            "trace_id": trace_id,
            "correlation_id": trace_id,
            "question": question,
            "judge_model": (self.judge.get_model_name()),
            "framework": "DeepEval GEval",
            "score_scale": {
                "minimum": 1,
                "maximum": 5,
                "meaning": ("1 means very poor; 5 means excellent"),
                "conversion": ("round(1 + 4 * DeepEval_normalized_score)"),
            },
            "plan": plan,
            "plan_quality": plan_result,
            "draft": draft,
            "writer_helpfulness": (draft_result),
            "final_answer": answer,
            "final_answer_helpfulness": (final_result),
            "final_vs_draft": {
                "draft_score": (draft_result["score"]),
                "final_score": (final_result["score"]),
                "difference": difference,
                "interpretation": improvement,
            },
            "coordination_interpretation": (coordination),
        }
