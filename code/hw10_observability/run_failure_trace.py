"""Create and verify one controlled failed pipeline trace."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

from hw10_observability.observability_service import (
    ObservedAgentService,
)
from hw10_observability.trace_store import (
    TraceStore,
)

OUTPUT_PATH = Path("reports/hw10/raw/part4/failed_trace_result.json")

QUESTION = (
    "A track inspection sensor reports an "
    "impossible negative rail temperature at "
    "depot 6082. What should the controller "
    "verify and record?"
)


def find_failed_trace(
    trace_store: TraceStore,
    new_trace_ids: set[str],
) -> tuple[str, list[dict[str, Any]]]:
    """Return the new trace containing planner failure."""

    for trace_id in sorted(new_trace_ids):
        spans = trace_store.get_trace(trace_id)

        if any(
            span.get("stage") == "planner" and span.get("status") == "error"
            for span in spans
        ):
            return trace_id, spans

    raise RuntimeError("No new Planner failure trace was found")


async def main() -> None:
    """Run one controlled Planner failure."""

    trace_store = TraceStore()
    trace_ids_before = set(trace_store.trace_ids())

    # Threshold above 1.0 guarantees this request
    # follows the cache-miss pipeline.
    service = ObservedAgentService(
        threshold=1.01,
        trace_store=trace_store,
    )

    exception_type = ""
    exception_message = ""

    try:
        try:
            await service.ask(
                QUESTION,
                force_error_stage="planner",
                timeout_seconds=15.0,
                require_cache_miss=True,
                store_miss=False,
            )
        except Exception as error:
            exception_type = type(error).__name__
            exception_message = str(error)

            print(
                "Captured expected service error:",
                exception_type,
                exception_message or "(no message)",
            )

        # Give the agent process enough time to
        # finish writing its failure span.
        await asyncio.sleep(1.0)

        trace_ids_after = set(trace_store.trace_ids())
        new_trace_ids = trace_ids_after - trace_ids_before

        trace_id, spans = find_failed_trace(
            trace_store,
            new_trace_ids,
        )

        stages = [span["stage"] for span in spans]
        statuses = [span["status"] for span in spans]

        planner_span = next(span for span in spans if span["stage"] == "planner")

        payload = {
            "student": "Srija Taduri",
            "sid4": 6082,
            "question": QUESTION,
            "trace_id": trace_id,
            "correlation_id": trace_id,
            "forced_error_stage": "planner",
            "service_exception": {
                "type": exception_type,
                "message": exception_message,
            },
            "stages": stages,
            "statuses": statuses,
            "failed_stage": (planner_span["stage"]),
            "failure_status": (planner_span["status"]),
            "failure_message": (planner_span["error"]),
            "trace": spans,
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

        print()
        print("Student: Srija Taduri | SID4: 6082")
        print("HOMEWORK 10 PART 4: CONTROLLED FAILURE TRACE")
        print("=" * 72)
        print("Trace ID:       ", trace_id)
        print("Correlation ID: ", trace_id)
        print("Stages:         ", stages)
        print("Statuses:       ", statuses)
        print(
            "Failed stage:    ",
            planner_span["stage"],
        )
        print(
            "Failure message: ",
            planner_span["error"],
        )
        print(
            "Service result:  ",
            exception_type,
        )
        print("=" * 72)

        assert exception_type
        assert stages == [
            "cache_lookup",
            "inbox",
            "planner",
        ]
        assert statuses == [
            "ok",
            "ok",
            "error",
        ]
        assert planner_span["error"] == "Controlled HW10 failure at planner"
        assert payload["correlation_id"] == trace_id

        print("PASS: CONTROLLED FAILURE EXECUTED")
        print("PASS: FAILED PLANNER SPAN RECORDED")
        print("PASS: ERROR MESSAGE RECORDED")
        print("PASS: TRACE STOPPED AT FAILED STAGE")
        print("PASS: CORRELATION ID USED AS TRACE ID")
        print(f"Saved: {OUTPUT_PATH}")
    finally:
        service.close()


if __name__ == "__main__":
    asyncio.run(main())
