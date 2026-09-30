"""Timeout and bounded exponential-backoff utilities for HW5."""

from __future__ import annotations

import asyncio
import logging
import sys
from collections.abc import Awaitable, Callable
from time import perf_counter
from typing import Any, TypeVar


VERIFY_SEED = 266082

MAX_ATTEMPTS = 3
TIMEOUT_SECONDS = 0.25
BASE_DELAY_SECONDS = 0.01
MAX_DELAY_SECONDS = 0.04


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    stream=sys.stderr,
)

logger = logging.getLogger(__name__)

ResultType = TypeVar("ResultType")


class TemporaryOperationError(RuntimeError):
    """Represent a temporary API or storage failure."""


async def execute_with_retry(
    operation: Callable[[], Awaitable[ResultType]],
    *,
    operation_name: str,
    max_attempts: int = MAX_ATTEMPTS,
    timeout_seconds: float = TIMEOUT_SECONDS,
    base_delay_seconds: float = BASE_DELAY_SECONDS,
    max_delay_seconds: float = MAX_DELAY_SECONDS,
) -> dict[str, Any]:
    """Execute an async operation with timeout and bounded backoff."""

    if max_attempts < 1:
        return {
            "ok": False,
            "data": {},
            "error": "max_attempts must be at least 1",
        }

    if timeout_seconds <= 0:
        return {
            "ok": False,
            "data": {},
            "error": "timeout_seconds must be positive",
        }

    started = perf_counter()
    errors: list[str] = []

    for attempt in range(1, max_attempts + 1):
        try:
            value = await asyncio.wait_for(
                operation(),
                timeout=timeout_seconds,
            )

            latency_ms = (
                perf_counter() - started
            ) * 1000

            logger.info(
                "%s succeeded on attempt %s",
                operation_name,
                attempt,
            )

            return {
                "ok": True,
                "data": {
                    "value": value,
                    "attempts": attempt,
                    "latency_ms": round(latency_ms, 3),
                },
                "error": None,
            }

        except asyncio.TimeoutError:
            message = (
                f"attempt {attempt} timed out after "
                f"{timeout_seconds:.3f} seconds"
            )
            errors.append(message)

        except TemporaryOperationError as exc:
            message = f"attempt {attempt} failed: {exc}"
            errors.append(message)

        except Exception as exc:
            latency_ms = (
                perf_counter() - started
            ) * 1000

            logger.exception(
                "%s encountered a non-retryable error",
                operation_name,
            )

            return {
                "ok": False,
                "data": {
                    "attempts": attempt,
                    "latency_ms": round(latency_ms, 3),
                },
                "error": (
                    f"Non-retryable error in "
                    f"{operation_name}: {exc}"
                ),
            }

        logger.warning(
            "%s attempt %s failed: %s",
            operation_name,
            attempt,
            errors[-1],
        )

        if attempt < max_attempts:
            delay = min(
                base_delay_seconds
                * (2 ** (attempt - 1)),
                max_delay_seconds,
            )

            logger.info(
                "%s retrying after %.3f seconds",
                operation_name,
                delay,
            )

            await asyncio.sleep(delay)

    latency_ms = (
        perf_counter() - started
    ) * 1000

    return {
        "ok": False,
        "data": {
            "attempts": max_attempts,
            "latency_ms": round(latency_ms, 3),
        },
        "error": (
            f"{operation_name} failed after "
            f"{max_attempts} attempts: "
            + "; ".join(errors)
        ),
    }