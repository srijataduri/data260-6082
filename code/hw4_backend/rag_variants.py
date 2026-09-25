"""Three answer-generation variants for DATA 260 HW4 RAG."""

from __future__ import annotations

import json
from typing import Any

from src.model_client import ModelClient

from hw4_backend.rag_pipeline import (
    DEFAULT_TOP_K,
    build_index,
    print_retrieval,
    retrieve,
)


REFUSAL_TEXT = (
    "I cannot answer this question from the provided documents."
)


def compact_model_result(
    model_result: dict[str, Any],
) -> dict[str, Any]:
    """Keep the answer and measurement fields from a model call."""

    return {
        "answer": model_result["content"],
        "input_tokens": model_result["input_tokens"],
        "output_tokens": model_result["output_tokens"],
        "total_tokens": model_result["total_tokens"],
        "latency_ms": model_result["latency_ms"],
    }


def format_context(
    retrieval_result: dict[str, Any],
) -> str:
    """Format retrieved chunks for the language model."""

    context_parts: list[str] = []

    for chunk in retrieval_result["retrieved"]:
        context_parts.append(
            "\n".join(
                [
                    f"Source: {chunk['source_file']}",
                    f"Similarity score: {chunk['score']}",
                    "Content:",
                    chunk["text"],
                ]
            )
        )

    return "\n\n---\n\n".join(context_parts)


def answer_variant_a(
    client: ModelClient,
    question: str,
) -> dict[str, Any]:
    """Variant A: answer using the model without retrieval."""

    model_result = client.complete(
        [
            {
                "role": "system",
                "content": (
                    "Answer the user's municipal-transit question "
                    "concisely."
                ),
            },
            {
                "role": "user",
                "content": question,
            },
        ],
        temperature=0.0,
    )

    result = compact_model_result(model_result)
    result["variant"] = "A_no_rag"
    result["retrieval"] = None
    return result


def answer_variant_b(
    client: ModelClient,
    question: str,
    retrieval_result: dict[str, Any],
) -> dict[str, Any]:
    """Variant B: basic RAG using retrieved context."""

    context = format_context(retrieval_result)

    model_result = client.complete(
        [
            {
                "role": "system",
                "content": (
                    "Answer the question using the supplied context."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Context:\n{context}\n\n"
                    f"Question: {question}"
                ),
            },
        ],
        temperature=0.0,
    )

    result = compact_model_result(model_result)
    result["variant"] = "B_basic_rag"
    result["retrieval"] = retrieval_result
    return result


def parse_json_content(content: str) -> dict[str, Any]:
    """Parse a model JSON response."""

    cleaned = content.strip()

    if cleaned.startswith("```"):
        lines = cleaned.splitlines()

        if lines and lines[0].startswith("```"):
            lines = lines[1:]

        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]

        cleaned = "\n".join(lines).strip()

    parsed = json.loads(cleaned)

    if not isinstance(parsed, dict):
        raise ValueError("Expected a JSON object from the model")

    return parsed


def answer_variant_c(
    client: ModelClient,
    question: str,
    retrieval_result: dict[str, Any],
) -> dict[str, Any]:
    """Variant C: engineered grounded RAG with refusal."""

    context = format_context(retrieval_result)

    model_result = client.complete(
        [
            {
                "role": "system",
                "content": (
                    "You are a grounded municipal-transit assistant. "
                    "Use only the provided documents. Do not use outside "
                    "knowledge. First determine whether the documents "
                    "contain enough information to answer. Return valid "
                    "JSON with exactly two keys: supported, a boolean, "
                    "and answer, a string. If supported is false, the "
                    "answer must be exactly: "
                    f"{REFUSAL_TEXT} "
                    "If supported is true, answer concisely and cite "
                    "the source filename in square brackets."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Provided documents:\n{context}\n\n"
                    f"Question: {question}"
                ),
            },
        ],
        temperature=0.0,
        json_format=True,
    )

    try:
        parsed = parse_json_content(model_result["content"])
        supported = parsed.get("supported") is True
        answer = str(parsed.get("answer", "")).strip()
    except (ValueError, TypeError, json.JSONDecodeError):
        supported = False
        answer = REFUSAL_TEXT

    if not supported:
        answer = REFUSAL_TEXT

    result = compact_model_result(model_result)
    result["variant"] = "C_engineered_rag"
    result["supported"] = supported
    result["answer"] = answer
    result["retrieval"] = retrieval_result
    return result


def main() -> None:
    """Demonstrate all variants and engineered refusal."""

    index, _nodes, _embedding_model = build_index()
    client = ModelClient(
        model="qwen3:8b",
        temperature=0.0,
    )

    answerable_question = (
        "When is a service delay classified as a major delay?"
    )

    retrieval_result = retrieve(
        index,
        answerable_question,
        top_k=DEFAULT_TOP_K,
    )

    print("=" * 70)
    print("ANSWERABLE QUESTION")
    print("=" * 70)
    print_retrieval(retrieval_result)

    variants = [
        answer_variant_a(
            client,
            answerable_question,
        ),
        answer_variant_b(
            client,
            answerable_question,
            retrieval_result,
        ),
        answer_variant_c(
            client,
            answerable_question,
            retrieval_result,
        ),
    ]

    for result in variants:
        print()
        print(f"{result['variant']}:")
        print(result["answer"])
        print(
            f"tokens={result['total_tokens']} "
            f"latency_ms={result['latency_ms']}"
        )

    unanswerable_question = (
        "What is the exact dollar amount of the automatic "
        "passenger refund for a delayed route?"
    )

    refusal_retrieval = retrieve(
        index,
        unanswerable_question,
        top_k=DEFAULT_TOP_K,
    )

    refusal_result = answer_variant_c(
        client,
        unanswerable_question,
        refusal_retrieval,
    )

    print()
    print("=" * 70)
    print("UNANSWERABLE QUESTION")
    print("=" * 70)
    print_retrieval(refusal_retrieval)
    print()
    print("C_engineered_rag:")
    print(refusal_result["answer"])
    print("supported:", refusal_result["supported"])


if __name__ == "__main__":
    main()