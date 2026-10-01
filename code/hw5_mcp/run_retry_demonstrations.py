"""Demonstrate the three required HW5 retry outcomes."""

from __future__ import annotations

import asyncio
import json
from typing import Any

from hw5_mcp.retry_policy import (
    TemporaryOperationError,
    execute_with_retry,
)


async def success_first_attempt() -> dict[str, Any]:
    """Return successfully without requiring a retry."""

    async def operation() -> dict[str, str]:
        return {
            "status": "storage operation succeeded",
        }

    return await execute_with_retry(
        operation,
        operation_name="success_first_attempt",
    )


async def success_after_retry() -> dict[str, Any]:
    """Fail once and then succeed on the second attempt."""

    state = {
        "attempt": 0,
    }

    async def operation() -> dict[str, str]:
        state["attempt"] += 1

        if state["attempt"] == 1:
            raise TemporaryOperationError(
                "simulated temporary storage failure"
            )

        return {
            "status": "storage operation recovered",
        }

    return await execute_with_retry(
        operation,
        operation_name="success_after_retry",
    )


async def failure_after_all_retries() -> dict[str, Any]:
    """Fail on every attempt without crashing the process."""

    async def operation() -> dict[str, str]:
        raise TemporaryOperationError(
            "simulated persistent storage failure"
        )

    return await execute_with_retry(
        operation,
        operation_name="failure_after_all_retries",
    )


async def main() -> None:
    """Execute and validate all required retry outcomes."""

    first_attempt = await success_first_attempt()
    after_retry = await success_after_retry()
    all_failed = await failure_after_all_retries()

    assert first_attempt["ok"] is True
    assert first_attempt["data"]["attempts"] == 1

    assert after_retry["ok"] is True
    assert after_retry["data"]["attempts"] == 2

    assert all_failed["ok"] is False
    assert all_failed["data"]["attempts"] == 3

    results = {
        "success_on_first_attempt": first_attempt,
        "failure_then_success": after_retry,
        "failure_after_all_retries": all_failed,
    }

    print(json.dumps(results, indent=2))
    print()
    print(
        "PASS: Success on the first attempt "
        "used 1 attempt."
    )
    print(
        "PASS: Temporary failure recovered "
        "on attempt 2."
    )
    print(
        "PASS: Persistent failure returned "
        "a clean error after 3 attempts."
    )
    print("PASS: Retry demonstrations completed 3/3.")


if __name__ == "__main__":
    asyncio.run(main())