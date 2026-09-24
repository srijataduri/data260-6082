"""Run the complete DATA 260 HW4 RAG evaluation."""

from __future__ import annotations

import json
from pathlib import Path
from statistics import mean
from typing import Any

import yaml

from src.model_client import ModelClient
from hw4_backend.rag_pipeline import build_index, retrieve
from hw4_backend.rag_variants import (
    REFUSAL_TEXT,
    answer_variant_a,
    answer_variant_b,
    answer_variant_c,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]
QUESTIONS_PATH = (
    PROJECT_ROOT / "reports" / "hw04" / "questions.yaml"
)
RAW_DIRECTORY = (
    PROJECT_ROOT / "reports" / "hw04" / "raw"
)
OUTPUT_PATH = RAW_DIRECTORY / "rag_evaluation.json"
SUMMARY_PATH = RAW_DIRECTORY / "rag_evaluation_summary.json"

TOP_K_VALUES = (1, 3, 5)


def load_questions() -> list[dict[str, Any]]:
    """Load the questions committed before the experiment."""

    data = yaml.safe_load(
        QUESTIONS_PATH.read_text(encoding="utf-8")
    )

    return data["questions"]


def load_checkpoint() -> dict[str, Any]:
    """Load previous results so interrupted runs can resume."""

    if OUTPUT_PATH.exists():
        return json.loads(
            OUTPUT_PATH.read_text(encoding="utf-8")
        )

    return {
        "metadata": {
            "seed": 6082,
            "model": "qwen3:8b",
            "embedding_model": (
                "sentence-transformers/all-MiniLM-L6-v2"
            ),
            "chunk_size": 500,
            "chunk_overlap": 50,
            "default_top_k": 3,
            "question_count": 6,
            "planned_model_calls": 30,
        },
        "records": [],
    }


def save_checkpoint(data: dict[str, Any]) -> None:
    """Save results after every completed model call."""

    RAW_DIRECTORY.mkdir(parents=True, exist_ok=True)

    OUTPUT_PATH.write_text(
        json.dumps(data, indent=2) + "\n",
        encoding="utf-8",
    )


def make_key(
    experiment: str,
    variant: str,
    question_id: str,
    top_k: int | None,
) -> str:
    """Create a stable key for checkpoint/resume behavior."""

    return (
        f"{experiment}:{variant}:"
        f"{question_id}:k={top_k}"
    )


def normalize_text(value: str) -> str:
    """Normalize case and whitespace for keyword matching."""

    return " ".join(value.casefold().split())


def evaluate_result(
    question_data: dict[str, Any],
    result: dict[str, Any],
) -> dict[str, Any]:
    """Evaluate retrieval, answer, grounding, and refusal."""

    answer = result["answer"].strip()
    answer_normalized = normalize_text(answer)
    supported = bool(question_data["supported"])

    expected_keywords = question_data["expected_keywords"]

    found_answer_keywords = [
        keyword
        for keyword in expected_keywords
        if normalize_text(keyword) in answer_normalized
    ]

    expected_sources = set(
        question_data["expected_sources"]
    )

    retrieval_result = result.get("retrieval")

    retrieved_sources: set[str] = set()
    retrieved_text = ""

    if retrieval_result:
        retrieved_sources = {
            item["source_file"]
            for item in retrieval_result["retrieved"]
        }

        retrieved_text = normalize_text(
            " ".join(
                item["text"]
                for item in retrieval_result["retrieved"]
            )
        )

    if supported:
        answer_correct = (
            len(found_answer_keywords)
            == len(expected_keywords)
        )

        if retrieval_result:
            source_recall = expected_sources.issubset(
                retrieved_sources
            )

            found_retrieval_keywords = [
                keyword
                for keyword in expected_keywords
                if normalize_text(keyword) in retrieved_text
            ]

            evidence_recall = (
                len(found_retrieval_keywords)
                == len(expected_keywords)
            )
        else:
            source_recall = None
            found_retrieval_keywords = []
            evidence_recall = None

        refusal_correct = answer != REFUSAL_TEXT

    else:
        answer_correct = answer == REFUSAL_TEXT
        source_recall = None
        found_retrieval_keywords = []
        evidence_recall = None
        refusal_correct = answer == REFUSAL_TEXT

    cited_sources = [
        source
        for source in expected_sources
        if source in answer
    ]

    if result["variant"] == "A_no_rag":
        grounded = None

    elif not supported:
        grounded = refusal_correct

    elif result["variant"] == "C_engineered_rag":
        grounded = bool(
            answer_correct
            and evidence_recall
            and len(cited_sources) == len(expected_sources)
        )

    else:
        grounded = bool(
            answer_correct and evidence_recall
        )

    return {
        "answer_correct": answer_correct,
        "grounded": grounded,
        "refusal_correct": refusal_correct,
        "source_recall": source_recall,
        "evidence_recall": evidence_recall,
        "found_answer_keywords": found_answer_keywords,
        "found_retrieval_keywords": (
            found_retrieval_keywords
        ),
        "retrieved_sources": sorted(retrieved_sources),
        "cited_expected_sources": sorted(cited_sources),
    }


def add_result(
    data: dict[str, Any],
    experiment: str,
    question_data: dict[str, Any],
    top_k: int | None,
    result: dict[str, Any],
) -> None:
    """Add one model result and save it immediately."""

    key = make_key(
        experiment,
        result["variant"],
        question_data["id"],
        top_k,
    )

    record = {
        "key": key,
        "experiment": experiment,
        "question_id": question_data["id"],
        "question_type": question_data["type"],
        "question": question_data["question"],
        "supported_by_corpus": (
            question_data["supported"]
        ),
        "expected_answer": (
            question_data["expected_answer"]
        ),
        "expected_sources": (
            question_data["expected_sources"]
        ),
        "expected_keywords": (
            question_data["expected_keywords"]
        ),
        "top_k": top_k,
        **result,
    }

    record["evaluation"] = evaluate_result(
        question_data,
        result,
    )

    data["records"].append(record)
    save_checkpoint(data)

    print(
        f"Saved {key} | "
        f"correct="
        f"{record['evaluation']['answer_correct']} | "
        f"grounded="
        f"{record['evaluation']['grounded']} | "
        f"latency_ms={result['latency_ms']}"
    )

    print(f"Answer: {result['answer']}")
    print()


def metric_rate(
    records: list[dict[str, Any]],
    metric: str,
) -> dict[str, Any]:
    """Calculate a metric while ignoring null values."""

    values = [
        record["evaluation"][metric]
        for record in records
        if record["evaluation"][metric] is not None
    ]

    if not values:
        return {
            "correct": 0,
            "total": 0,
            "rate": None,
        }

    correct = sum(value is True for value in values)

    return {
        "correct": correct,
        "total": len(values),
        "rate": round(correct / len(values), 4),
    }


def summarize_records(
    records: list[dict[str, Any]],
) -> dict[str, Any]:
    """Summarize a group of evaluation records."""

    if not records:
        return {}

    return {
        "record_count": len(records),
        "answer_accuracy": metric_rate(
            records,
            "answer_correct",
        ),
        "grounded_rate": metric_rate(
            records,
            "grounded",
        ),
        "refusal_accuracy": metric_rate(
            records,
            "refusal_correct",
        ),
        "source_recall": metric_rate(
            records,
            "source_recall",
        ),
        "evidence_recall": metric_rate(
            records,
            "evidence_recall",
        ),
        "mean_model_latency_ms": round(
            mean(
                record["latency_ms"]
                for record in records
            ),
            2,
        ),
        "mean_total_tokens": round(
            mean(
                record["total_tokens"]
                for record in records
            ),
            2,
        ),
    }


def build_summary(
    records: list[dict[str, Any]],
) -> dict[str, Any]:
    """Build variant and top-k summaries."""

    comparison_summary: dict[str, Any] = {}

    for variant in (
        "A_no_rag",
        "B_basic_rag",
        "C_engineered_rag",
    ):
        matching = [
            record
            for record in records
            if (
                record["experiment"]
                == "variant_comparison"
                and record["variant"] == variant
            )
        ]

        comparison_summary[variant] = (
            summarize_records(matching)
        )

    top_k_summary: dict[str, Any] = {}

    for top_k in TOP_K_VALUES:
        if top_k == 3:
            matching = [
                record
                for record in records
                if (
                    record["experiment"]
                    == "variant_comparison"
                    and record["variant"]
                    == "C_engineered_rag"
                    and record["top_k"] == 3
                )
            ]

        else:
            matching = [
                record
                for record in records
                if (
                    record["experiment"]
                    == "top_k_sweep"
                    and record["variant"]
                    == "C_engineered_rag"
                    and record["top_k"] == top_k
                )
            ]

        top_k_summary[str(top_k)] = (
            summarize_records(matching)
        )

    return {
        "variant_comparison_at_k3": (
            comparison_summary
        ),
        "engineered_rag_top_k_sweep": (
            top_k_summary
        ),
    }


def main() -> None:
    """Run or resume the complete RAG evaluation."""

    questions = load_questions()
    data = load_checkpoint()

    # Recalculate every stored evaluation using normalized
    # whitespace. This fixes keyword matching across line breaks
    # without changing or rerunning any model answers.
    questions_by_id = {
        question["id"]: question
        for question in questions
    }

    for record in data["records"]:
        record["evaluation"] = evaluate_result(
            questions_by_id[record["question_id"]],
            record,
        )

    save_checkpoint(data)

    existing_keys = {
        record["key"]
        for record in data["records"]
    }

    index, nodes, _embedding_model = build_index()

    print(f"Questions: {len(questions)}")
    print(f"Chunks: {len(nodes)}")
    print(
        f"Existing completed calls: {len(existing_keys)}"
    )
    print()

    client = ModelClient(
        model="qwen3:8b",
        temperature=0.0,
    )

    # Compare A, B, and C at the required default k=3.
    for question_data in questions:
        question = question_data["question"]

        retrieval_k3 = retrieve(
            index,
            question,
            top_k=3,
        )

        comparison_calls = (
            (
                "A_no_rag",
                lambda: answer_variant_a(
                    client,
                    question,
                ),
            ),
            (
                "B_basic_rag",
                lambda: answer_variant_b(
                    client,
                    question,
                    retrieval_k3,
                ),
            ),
            (
                "C_engineered_rag",
                lambda: answer_variant_c(
                    client,
                    question,
                    retrieval_k3,
                ),
            ),
        )

        for variant, operation in comparison_calls:
            key = make_key(
                "variant_comparison",
                variant,
                question_data["id"],
                3,
            )

            if key in existing_keys:
                print(f"Skipping completed {key}")
                continue

            result = operation()

            add_result(
                data,
                "variant_comparison",
                question_data,
                3,
                result,
            )

            existing_keys.add(key)

    # The k=3 engineered results already exist above.
    # Only k=1 and k=5 require additional model calls.
    for top_k in (1, 5):
        for question_data in questions:
            question = question_data["question"]

            key = make_key(
                "top_k_sweep",
                "C_engineered_rag",
                question_data["id"],
                top_k,
            )

            if key in existing_keys:
                print(f"Skipping completed {key}")
                continue

            retrieval_result = retrieve(
                index,
                question,
                top_k=top_k,
            )

            result = answer_variant_c(
                client,
                question,
                retrieval_result,
            )

            add_result(
                data,
                "top_k_sweep",
                question_data,
                top_k,
                result,
            )

            existing_keys.add(key)

    summary = build_summary(data["records"])

    SUMMARY_PATH.write_text(
        json.dumps(
            {
                "metadata": data["metadata"],
                "summary": summary,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    print("=" * 70)
    print("EVALUATION COMPLETE")
    print("=" * 70)
    print(
        "Completed model calls:",
        len(data["records"]),
    )
    print("Raw output:", OUTPUT_PATH)
    print("Summary:", SUMMARY_PATH)
    print()
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()