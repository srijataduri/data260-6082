"""Run cache-hit and cache-miss trace checks."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

from hw10_observability.observability_service import (
    ObservedAgentService,
)
from hw10_observability.trace_store import (
    TraceStore,
)

OUTPUT_PATH = Path("reports/hw10/raw/part4/instrumented_smoke_result.json")

QUESTION = (
    "A depot radio console reports duplicate "
    "operator IDs after a firmware restart. "
    "What should the transit controller verify "
    "and record?"
)


async def main() -> None:
    """Run one miss followed by one exact hit."""

    trace_store = TraceStore()
    trace_store.clear()

    service = ObservedAgentService(
        trace_store=trace_store,
    )
    service.clear_metrics()

    try:
        existing_match, _ = await asyncio.to_thread(
            service.cache.search,
            QUESTION,
        )

        if existing_match is not None and existing_match.query == QUESTION:
            deleted = await asyncio.to_thread(
                service.cache.redis_client.delete,
                existing_match.key,
            )

            print(f"Removed prior smoke-test cache entry: {deleted}")

        miss = await service.ask(
            QUESTION,
            require_cache_miss=True,
            store_miss=True,
        )

        hit = await service.ask(
            QUESTION,
        )

        miss_trace = trace_store.get_trace(miss["trace_id"])
        hit_trace = trace_store.get_trace(hit["trace_id"])

        payload = {
            "student": "Srija Taduri",
            "sid4": 6082,
            "question": QUESTION,
            "cache_miss": miss,
            "cache_hit": hit,
            "miss_trace": miss_trace,
            "hit_trace": hit_trace,
        }

        OUTPUT_PATH.parent.mkdir(
            parents=True,
            exist_ok=True,
        )
        OUTPUT_PATH.write_text(
            json.dumps(
                payload,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

        print("Student: Srija Taduri | SID4: 6082")
        print("HOMEWORK 10 INSTRUMENTED PIPELINE CHECK")
        print("=" * 72)
        print(
            "Miss trace ID:",
            miss["trace_id"],
        )
        print(
            "Miss result:  ",
            miss["cache_result"],
        )
        print(
            "Miss stages:  ",
            [span["stage"] for span in miss_trace],
        )
        print(
            "Miss latency: ",
            miss["latency_ms"],
            "ms",
        )
        print("-" * 72)
        print(
            "Hit trace ID: ",
            hit["trace_id"],
        )
        print(
            "Hit result:   ",
            hit["cache_result"],
        )
        print(
            "Hit stages:   ",
            [span["stage"] for span in hit_trace],
        )
        print(
            "Hit latency:  ",
            hit["latency_ms"],
            "ms",
        )
        print("=" * 72)

        expected_miss_stages = [
            "cache_lookup",
            "inbox",
            "planner",
            "tasks",
            "writer",
            "drafts",
            "reviewer",
            "final",
        ]

        assert miss["cache_hit"] is False
        assert hit["cache_hit"] is True
        assert [span["stage"] for span in miss_trace] == expected_miss_stages
        assert [span["stage"] for span in hit_trace] == ["cache_lookup"]
        assert miss["correlation_id"] == miss["trace_id"]
        assert hit["correlation_id"] == hit["trace_id"]
        assert miss["plan"]
        assert miss["draft"]
        assert miss["answer"]

        print("PASS: CACHE MISS COMPLETED PLANNER-WRITER-REVIEWER")
        print("PASS: CACHE HIT SKIPPED THE AGENT PIPELINE")
        print("PASS: CORRELATION ID REUSED AS TRACE ID")
        print("PASS: PLAN, DRAFT, AND FINAL ANSWER CAPTURED")
        print(f"Saved: {OUTPUT_PATH}")
    finally:
        service.close()


if __name__ == "__main__":
    asyncio.run(main())
