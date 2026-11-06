"""Cache-first service for the HW8 agent pipeline."""

from __future__ import annotations

import asyncio
import time
from typing import Any

from hw9_cache.pipeline_client import (
    ask_hw8_pipeline,
)
from hw9_cache.semantic_cache import (
    SemanticResponseCache,
)


class CachedAgentService:
    """Search Redis before calling the agent pipeline."""

    def __init__(
        self,
        *,
        threshold: float = 0.85,
    ) -> None:
        self.cache = SemanticResponseCache(
            threshold=threshold,
        )
        self.threshold = threshold

    async def ask(
        self,
        question: str,
        *,
        data_version: str = "1",
        record_id: str = "incident-6082-001",
    ) -> dict[str, Any]:
        """Return a cached or newly generated answer."""

        normalized_question = question.strip()

        if not normalized_question:
            raise ValueError("Question must not be empty")

        started_at = time.perf_counter()

        match, best_similarity = await asyncio.to_thread(
            self.cache.search,
            normalized_question,
        )

        if match is not None:
            latency_ms = (time.perf_counter() - started_at) * 1000

            print(
                "[CACHE] HIT "
                f"similarity={match.similarity:.4f} "
                f"query={normalized_question}",
                flush=True,
            )

            return {
                "question": normalized_question,
                "answer": match.answer,
                "cache_hit": True,
                "similarity": round(
                    match.similarity,
                    6,
                ),
                "threshold": self.threshold,
                "latency_ms": round(
                    latency_ms,
                    3,
                ),
                "source": "redis_semantic_cache",
                "matched_query": match.query,
                "cache_key": match.key,
                "data_version": match.data_version,
                "record_id": match.record_id,
                "correlation_id": None,
            }

        pipeline_result = await ask_hw8_pipeline(normalized_question)

        cache_key = await asyncio.to_thread(
            self.cache.put,
            query=normalized_question,
            answer=pipeline_result["answer"],
            data_version=data_version,
            record_id=record_id,
        )

        latency_ms = (time.perf_counter() - started_at) * 1000

        print(
            f"[CACHE] MISS best_similarity={best_similarity:.4f} stored={cache_key}",
            flush=True,
        )

        return {
            "question": normalized_question,
            "answer": pipeline_result["answer"],
            "cache_hit": False,
            "similarity": round(
                best_similarity,
                6,
            ),
            "threshold": self.threshold,
            "latency_ms": round(
                latency_ms,
                3,
            ),
            "source": "hw8_agent_pipeline",
            "matched_query": None,
            "cache_key": cache_key,
            "data_version": data_version,
            "record_id": record_id,
            "correlation_id": (pipeline_result["correlation_id"]),
        }

    def clear(self) -> int:
        """Clear only semantic response documents."""

        return self.cache.clear()

    def document_count(self) -> int:
        """Return the semantic document count."""

        return self.cache.document_count()

    def close(self) -> None:
        """Close the Redis cache connection."""

        self.cache.close()
