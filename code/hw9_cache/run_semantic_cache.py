"""Run the HW9 Part 2 semantic-cache experiment."""

from __future__ import annotations

import asyncio
import json
import statistics
from pathlib import Path
from typing import Any

from hw9_cache.cache_service import (
    CachedAgentService,
)
from hw9_cache.config import (
    DEFAULT_SIMILARITY_THRESHOLD,
    SID4,
    STUDENT_NAME,
)

OUTPUT_PATH = Path("reports/hw09/raw/part2/semantic_cache_result.json")

QUERIES = [
    {
        "case": "delay_new",
        "question": (
            "What information should a dispatcher record for a Route 22 service delay?"
        ),
    },
    {
        "case": "delay_exact",
        "question": (
            "What information should a dispatcher record for a Route 22 service delay?"
        ),
    },
    {
        "case": "delay_paraphrase",
        "question": (
            "What details should the dispatcher "
            "document about the Route 22 service delay?"
        ),
    },
    {
        "case": "breakdown_new",
        "question": (
            "What should dispatch do first when a "
            "transit vehicle breaks down with passengers?"
        ),
    },
    {
        "case": "breakdown_exact",
        "question": (
            "What should dispatch do first when a "
            "transit vehicle breaks down with passengers?"
        ),
    },
    {
        "case": "breakdown_paraphrase",
        "question": (
            "When a transit vehicle carrying passengers "
            "breaks down, what is dispatch's first action?"
        ),
    },
    {
        "case": "lost_child_new",
        "question": (
            "What should transit staff record after a "
            "lost child is reported at a station?"
        ),
    },
    {
        "case": "lost_child_exact",
        "question": (
            "What should transit staff record after a "
            "lost child is reported at a station?"
        ),
    },
    {
        "case": "lost_child_paraphrase",
        "question": (
            "Which details should staff document when "
            "a child is reported missing at a station?"
        ),
    },
    {
        "case": "lost_child_repeat",
        "question": (
            "What should transit staff record after a "
            "lost child is reported at a station?"
        ),
    },
]


async def main() -> None:
    """Execute ten cache-first questions."""

    service = CachedAgentService(threshold=(DEFAULT_SIMILARITY_THRESHOLD))
    results: list[dict[str, Any]] = []

    try:
        removed = service.clear()

        print(f"Student: {STUDENT_NAME} | SID4: {SID4}")
        print("HOMEWORK 9 PART 2: SEMANTIC RESPONSE CACHE")
        print("=" * 72)
        print(
            "Threshold:",
            DEFAULT_SIMILARITY_THRESHOLD,
        )
        print(
            "Cleared documents:",
            removed,
        )
        print(
            "Queries:",
            len(QUERIES),
        )
        print("=" * 72)

        for number, item in enumerate(
            QUERIES,
            start=1,
        ):
            result = await service.ask(item["question"])
            result["case"] = item["case"]
            result["query_number"] = number
            results.append(result)

            status = "HIT" if result["cache_hit"] else "MISS"

            print(
                f"{number:02d}. {status:<4} "
                f"similarity="
                f"{result['similarity']:.4f} "
                f"latency_ms="
                f"{result['latency_ms']:.3f} "
                f"case={item['case']}"
            )

        hit_results = [result for result in results if result["cache_hit"]]
        miss_results = [result for result in results if not result["cache_hit"]]
        paraphrase_hits = [
            result for result in hit_results if "paraphrase" in result["case"]
        ]

        hit_count = len(hit_results)
        miss_count = len(miss_results)
        hit_rate = (hit_count / len(results)) * 100

        average_latency = statistics.mean(result["latency_ms"] for result in results)
        average_hit_latency = statistics.mean(
            result["latency_ms"] for result in hit_results
        )
        average_miss_latency = statistics.mean(
            result["latency_ms"] for result in miss_results
        )

        summary = {
            "student": STUDENT_NAME,
            "sid4": SID4,
            "threshold": (DEFAULT_SIMILARITY_THRESHOLD),
            "total_queries": len(results),
            "cache_hits": hit_count,
            "cache_misses": miss_count,
            "paraphrase_hits": len(paraphrase_hits),
            "hit_rate_percent": round(
                hit_rate,
                2,
            ),
            "average_latency_ms": round(
                average_latency,
                3,
            ),
            "average_hit_latency_ms": round(
                average_hit_latency,
                3,
            ),
            "average_miss_latency_ms": round(
                average_miss_latency,
                3,
            ),
            "cached_documents": (service.document_count()),
            "results": results,
        }

        OUTPUT_PATH.parent.mkdir(
            parents=True,
            exist_ok=True,
        )
        OUTPUT_PATH.write_text(
            json.dumps(
                summary,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

        print("=" * 72)
        print("FINAL CACHE METRICS")
        print(f"Cache hits:              {hit_count}")
        print(f"Cache misses:            {miss_count}")
        print(f"Paraphrase hits:         {len(paraphrase_hits)}")
        print(f"Hit rate:                {hit_rate:.2f}%")
        print(f"Average hit latency:     {average_hit_latency:.3f} ms")
        print(f"Average miss latency:    {average_miss_latency:.3f} ms")
        print(f"Cached documents:        {service.document_count()}")
        print("=" * 72)

        assert len(results) == 10
        assert hit_count >= 4
        assert miss_count >= 1
        assert len(paraphrase_hits) >= 1

        print("PASS: 10 QUERIES COMPLETED")
        print("PASS: CACHE HITS AND MISSES RECORDED")
        print("PASS: SEMANTIC PARAPHRASE HIT RECORDED")
        print(f"Saved: {OUTPUT_PATH}")
    finally:
        service.close()


if __name__ == "__main__":
    asyncio.run(main())
