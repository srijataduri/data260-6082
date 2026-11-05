"""Two-agent answer, evaluation, revision, and lesson system."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path
from typing import Any

from hw8_kafka.ollama_client import (
    ask_ollama,
)

REFERENCE_PATH = Path("data/hw09/reference_dataset.json")
LESSONS_PATH = Path("data/hw09/lessons.json")


@dataclass(frozen=True)
class Evaluation:
    """One evaluator decision."""

    result: str
    explanation: str
    feedback: str | None
    missing_facts: list[str]

    def to_dict(self) -> dict[str, Any]:
        """Return a serializable evaluation."""

        return asdict(self)


class ReferenceDataset:
    """Load evaluator ground-truth records."""

    def __init__(
        self,
        path: Path = REFERENCE_PATH,
    ) -> None:
        payload = json.loads(path.read_text(encoding="utf-8"))
        self.records = {record["id"]: record for record in payload["records"]}

    def get(
        self,
        item_id: str,
    ) -> dict[str, Any]:
        """Return one reference record."""

        try:
            return self.records[item_id]
        except KeyError as error:
            raise KeyError(f"Reference record not found: {item_id}") from error


class LessonStore:
    """Persist and retrieve reusable lessons."""

    def __init__(
        self,
        path: Path = LESSONS_PATH,
    ) -> None:
        self.path = path

    def load(self) -> list[dict[str, Any]]:
        """Load all stored lessons."""

        if not self.path.exists():
            return []

        return json.loads(self.path.read_text(encoding="utf-8"))

    def save(
        self,
        lessons: list[dict[str, Any]],
    ) -> None:
        """Persist all lessons."""

        self.path.write_text(
            json.dumps(
                lessons,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

    def clear(self) -> None:
        """Reset lessons for a deterministic run."""

        self.save([])

    def add(
        self,
        *,
        lesson_id: str,
        failure_pattern: str,
        correction: str,
        applies_to_terms: list[str],
    ) -> dict[str, Any]:
        """Add one lesson unless it already exists."""

        lessons = self.load()

        for lesson in lessons:
            if lesson["lesson_id"] == lesson_id:
                return lesson

        lesson = {
            "lesson_id": lesson_id,
            "failure_pattern": (failure_pattern),
            "correction": correction,
            "created_at": (date.today().isoformat()),
            "use_count": 0,
            "applies_to_terms": (applies_to_terms),
        }
        lessons.append(lesson)
        self.save(lessons)

        return lesson

    def relevant(
        self,
        question: str,
        *,
        increment_use: bool = True,
    ) -> list[dict[str, Any]]:
        """Return lessons relevant to a question."""

        lessons = self.load()
        normalized = question.lower()

        relevant_lessons = [
            lesson
            for lesson in lessons
            if any(
                term.lower() in normalized
                for term in lesson.get(
                    "applies_to_terms",
                    [],
                )
            )
        ]

        if relevant_lessons and increment_use:
            relevant_ids = {lesson["lesson_id"] for lesson in relevant_lessons}

            for lesson in lessons:
                if lesson["lesson_id"] in relevant_ids:
                    lesson["use_count"] += 1

            self.save(lessons)

        return relevant_lessons


class AnsweringAgent:
    """Generate domain answers with optional feedback."""

    SYSTEM_PROMPT = (
        "You are the Answering Agent for municipal "
        "transit incidents. Give a concise operational "
        "answer in no more than four sentences. Include "
        "specific facts requested by the question. Do "
        "not invent names, times, or incident values."
    )

    def generate(
        self,
        question: str,
        *,
        feedback: str | None = None,
        lessons: list[dict[str, Any]] | None = None,
        controlled_failure: bool = False,
    ) -> str:
        """Generate one answer attempt."""

        if controlled_failure:
            return "Contact maintenance and record the vehicle number."

        prompt_parts = [
            f"Question:\n{question}",
        ]

        if lessons:
            lesson_text = "\n".join((f"- {lesson['correction']}") for lesson in lessons)
            prompt_parts.append(f"Relevant reusable lessons:\n{lesson_text}")

        if feedback:
            prompt_parts.append(
                f"Evaluator feedback that must be addressed:\n{feedback}"
            )

        prompt_parts.append("Return only the final answer.")

        return ask_ollama(
            self.SYSTEM_PROMPT,
            "\n\n".join(prompt_parts),
        )


class EvaluatorAgent:
    """Evaluate answers against reference facts."""

    FACT_ALIASES = {
        "passenger safety": (
            "safety",
            "safe",
            "emergency procedure",
        ),
        "injuries or accessibility": (
            "injur",
            "hurt",
            "medical",
            "accessib",
        ),
        "replacement or assistance": (
            "assist",
            "replac",
            "next available bus",
            "pick up",
            "alternative transportation",
            "shuttle",
        ),
        "assistance or replacement": (
            "assist",
            "replac",
            "next available bus",
            "pick up",
            "alternative transportation",
            "shuttle",
        ),
        "affected passenger": (
            "affected passenger",
            "affected rider",
            "affected individual",
        ),
        "affected rider": (
            "affected passenger",
            "affected rider",
            "affected individual",
        ),
        "assistance and maintenance": (
            "assist",
            "maintenance",
            "repair",
            "corrective action",
            "actions taken",
        ),
        "passenger notification": (
            "notify",
            "notification",
            "inform",
            "communication",
            "announcement",
            "update",
        ),
        "rider notification": (
            "notify",
            "notification",
            "inform",
            "communication",
            "announcement",
            "update",
        ),
        "notification and restoration": (
            "notify",
            "notification",
            "restoration",
            "resume",
            "resumption",
            "service status",
        ),
        "restoration status": (
            "restoration",
            "resume",
            "resumption",
            "expected time",
            "service status",
        ),
        "temporary fare handling": (
            "temporary fare",
            "fare handling",
            "fare procedure",
            "allow passengers",
            "without fare",
        ),
        "maintenance notification": (
            "maintenance",
            "repair",
            "technician",
            "address the issue",
        ),
        "witness and response": (
            "witness",
            "emergency",
            "medical assistance",
            "first aid",
            "response action",
        ),
        "witnesses and response": (
            "witness",
            "emergency",
            "medical assistance",
            "first aid",
            "response action",
        ),
    }

    def __init__(
        self,
        reference: ReferenceDataset,
    ) -> None:
        self.reference = reference

    def _fact_present(
        self,
        requirement: dict[str, Any],
        normalized_answer: str,
    ) -> bool:
        """Match verified keywords and synonyms."""

        candidates = tuple(requirement["keywords"]) + self.FACT_ALIASES.get(
            requirement["fact"],
            (),
        )

        return any(candidate.lower() in normalized_answer for candidate in candidates)

    def evaluate(
        self,
        item_id: str,
        answer: str,
    ) -> Evaluation:
        """Return PASS or REVISE with feedback."""

        reference = self.reference.get(item_id)
        normalized_answer = answer.lower()
        missing_facts: list[str] = []

        for requirement in reference["required_facts"]:
            if not self._fact_present(
                requirement,
                normalized_answer,
            ):
                missing_facts.append(requirement["fact"])

        if not missing_facts:
            return Evaluation(
                result="PASS",
                explanation=(
                    "The answer contains all required facts from the reference dataset."
                ),
                feedback=None,
                missing_facts=[],
            )

        all_required_facts = [
            requirement["fact"] for requirement in reference["required_facts"]
        ]

        feedback = (
            "Revise the answer while preserving "
            "correct details already present. "
            "Include every required fact: "
            + ", ".join(all_required_facts)
            + ". Currently missing: "
            + ", ".join(missing_facts)
            + ". Verified reference facts: "
            + reference["canonical_answer"]
        )

        return Evaluation(
            result="REVISE",
            explanation=(
                "The answer is incomplete when compared with the reference dataset."
            ),
            feedback=feedback,
            missing_facts=missing_facts,
        )


class TwoAgentSystem:
    """Coordinate answering, evaluation, and revision."""

    def __init__(
        self,
        *,
        reference: ReferenceDataset,
        lesson_store: LessonStore,
    ) -> None:
        self.answering_agent = AnsweringAgent()
        self.evaluator_agent = EvaluatorAgent(reference)
        self.lesson_store = lesson_store

    def run(
        self,
        item: dict[str, Any],
        *,
        evaluator_repair: bool,
        use_lessons: bool,
        controlled_failure: bool = False,
        max_attempts: int = 2,
    ) -> dict[str, Any]:
        """Run one item with at most two attempts."""

        if max_attempts not in (1, 2):
            raise ValueError("max_attempts must be 1 or 2")

        question = item["question"]
        item_id = item["id"]

        lessons = self.lesson_store.relevant(question) if use_lessons else []

        attempts: list[dict[str, Any]] = []
        feedback: str | None = None

        for attempt_number in range(
            1,
            max_attempts + 1,
        ):
            answer = self.answering_agent.generate(
                question,
                feedback=feedback,
                lessons=lessons,
                controlled_failure=(controlled_failure and attempt_number == 1),
            )
            evaluation = self.evaluator_agent.evaluate(
                item_id,
                answer,
            )

            attempts.append(
                {
                    "attempt": attempt_number,
                    "answer": answer,
                    "evaluation": (evaluation.to_dict()),
                }
            )

            if evaluation.result == "PASS":
                break

            if not evaluator_repair:
                break

            feedback = evaluation.feedback

        final_attempt = attempts[-1]

        return {
            "item_id": item_id,
            "question": question,
            "lessons_used": [lesson["lesson_id"] for lesson in lessons],
            "attempts": attempts,
            "attempt_count": len(attempts),
            "final_answer": (final_attempt["answer"]),
            "final_evaluation": (final_attempt["evaluation"]),
            "passed": (final_attempt["evaluation"]["result"] == "PASS"),
            "stopped_after_two": (len(attempts) == 2),
        }
