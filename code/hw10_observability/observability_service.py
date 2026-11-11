"""Cache-aware traced request service for Homework 10."""

from __future__ import annotations

import asyncio
import fcntl
import json
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from aiokafka import (
    AIOKafkaConsumer,
    AIOKafkaProducer,
)
from hw9_cache.semantic_cache import (
    SemanticResponseCache,
)

from hw10_observability.config import (
    FINAL_TOPIC,
    INBOX_TOPIC,
    KAFKA_BOOTSTRAP_SERVERS,
    PIPELINE_TIMEOUT_SECONDS,
    PREFIX,
    REQUEST_METRICS_FILE,
    SEMANTIC_THRESHOLD,
)
from hw10_observability.trace_store import (
    SpanTimer,
    TraceSpan,
    TraceStore,
    utc_now,
)


def _append_json(
    path: Path,
    payload: dict[str, Any],
) -> None:
    """Append one locked JSON line."""

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with path.open(
        "a",
        encoding="utf-8",
    ) as handle:
        fcntl.flock(
            handle.fileno(),
            fcntl.LOCK_EX,
        )
        handle.write(
            json.dumps(
                payload,
                sort_keys=True,
            )
            + "\n"
        )
        handle.flush()
        fcntl.flock(
            handle.fileno(),
            fcntl.LOCK_UN,
        )


def _duration_between(
    start_time: str,
    end_time: str,
) -> float:
    """Return milliseconds between timestamps."""

    try:
        started = datetime.fromisoformat(start_time)
        ended = datetime.fromisoformat(end_time)
    except ValueError:
        return 0.0

    return max(
        0.0,
        (ended - started).total_seconds() * 1000.0,
    )


class ObservedAgentService:
    """Run cache lookup and traced Kafka pipeline."""

    def __init__(
        self,
        *,
        threshold: float = SEMANTIC_THRESHOLD,
        trace_store: TraceStore | None = None,
        metrics_file: Path = REQUEST_METRICS_FILE,
    ) -> None:
        self.threshold = threshold
        self.cache = SemanticResponseCache(
            threshold=threshold,
        )
        self.trace_store = trace_store or TraceStore()
        self.metrics_file = metrics_file

    def _record_metric(
        self,
        *,
        trace_id: str,
        question: str,
        cache_hit: bool,
        status: str,
        latency_ms: float,
        similarity: float,
        error: str | None,
    ) -> None:
        """Write one request-level metric."""

        _append_json(
            self.metrics_file,
            {
                "timestamp": utc_now(),
                "trace_id": trace_id,
                "question": question,
                "cache_hit": cache_hit,
                "cache_result": ("hit" if cache_hit else "miss"),
                "status": status,
                "latency_ms": round(
                    latency_ms,
                    3,
                ),
                "similarity": round(
                    similarity,
                    6,
                ),
                "error": error,
                "source": (
                    "redis_semantic_cache" if cache_hit else "kafka_agent_pipeline"
                ),
            },
        )

    async def _run_pipeline(
        self,
        *,
        trace_id: str,
        question: str,
        force_error_stage: str | None,
        timeout_seconds: float,
    ) -> dict[str, Any]:
        """Send one miss through the agent pipeline."""

        consumer = AIOKafkaConsumer(
            FINAL_TOPIC,
            bootstrap_servers=(KAFKA_BOOTSTRAP_SERVERS),
            group_id=(f"{PREFIX}_hw10_ingress_{trace_id}"),
            auto_offset_reset="latest",
            enable_auto_commit=False,
            session_timeout_ms=45000,
            heartbeat_interval_ms=3000,
            max_poll_interval_ms=900000,
            value_deserializer=lambda value: json.loads(value.decode("utf-8")),
        )

        producer = AIOKafkaProducer(
            bootstrap_servers=(KAFKA_BOOTSTRAP_SERVERS),
            value_serializer=lambda value: json.dumps(value).encode("utf-8"),
        )

        consumer_started = False
        producer_started = False

        try:
            await consumer.start()
            consumer_started = True

            await producer.start()
            producer_started = True

            request = {
                "correlation_id": trace_id,
                "question": question,
                "force_error_stage": (force_error_stage),
                "_emitted_at": utc_now(),
            }

            metadata = await producer.send_and_wait(
                INBOX_TOPIC,
                request,
                key=trace_id.encode("utf-8"),
            )

            print(
                "[HW10] CACHE MISS - "
                "sent to instrumented pipeline "
                f"partition={metadata.partition} "
                f"offset={metadata.offset} "
                f"trace_id={trace_id}",
                flush=True,
            )

            async def wait_for_match(
                *,
                trace: str = trace_id,
            ) -> dict[str, Any]:
                async for message in consumer:
                    payload = message.value

                    if payload.get("correlation_id") != trace:
                        continue

                    await consumer.commit()
                    return payload

                raise RuntimeError("Final-topic consumer stopped")

            result = await asyncio.wait_for(
                wait_for_match(),
                timeout=timeout_seconds,
            )

            end_time = utc_now()
            emitted_at = result.get("_emitted_at")

            if not isinstance(
                emitted_at,
                str,
            ):
                emitted_at = end_time

            self.trace_store.write(
                TraceSpan(
                    trace_id=trace_id,
                    stage="final",
                    start_time=emitted_at,
                    end_time=end_time,
                    duration_ms=round(
                        _duration_between(
                            emitted_at,
                            end_time,
                        ),
                        3,
                    ),
                    status="ok",
                    metadata={
                        "topic": FINAL_TOPIC,
                    },
                )
            )

            if result.get("status") != "approved":
                raise ValueError("Pipeline did not approve the answer")

            if not result.get("answer"):
                raise ValueError("Pipeline returned no answer")

            return result
        finally:
            if producer_started:
                await producer.stop()

            if consumer_started:
                await consumer.stop()

    async def ask(
        self,
        question: str,
        *,
        data_version: str = "1",
        record_id: str = ("incident-6082-001"),
        force_error_stage: str | None = None,
        timeout_seconds: float = (PIPELINE_TIMEOUT_SECONDS),
        require_cache_miss: bool = False,
        store_miss: bool = True,
    ) -> dict[str, Any]:
        """Return a traced cache hit or miss."""

        normalized_question = question.strip()

        if not normalized_question:
            raise ValueError("Question must not be empty")

        trace_id = str(uuid.uuid4())
        request_started = time.perf_counter()
        cache_metadata: dict[str, Any] = {
            "threshold": self.threshold,
        }
        best_similarity = 0.0
        cache_hit = False

        try:
            with SpanTimer(
                self.trace_store,
                trace_id,
                "cache_lookup",
                metadata=cache_metadata,
            ):
                match, best_similarity = await asyncio.to_thread(
                    self.cache.search,
                    normalized_question,
                )

                cache_hit = match is not None
                cache_metadata.update(
                    {
                        "cache_result": ("hit" if cache_hit else "miss"),
                        "similarity": round(
                            (match.similarity if match else best_similarity),
                            6,
                        ),
                    }
                )

                if require_cache_miss and cache_hit:
                    raise RuntimeError("Request was expected to be a cache miss")

            if match is not None:
                latency_ms = (time.perf_counter() - request_started) * 1000.0

                self._record_metric(
                    trace_id=trace_id,
                    question=(normalized_question),
                    cache_hit=True,
                    status="ok",
                    latency_ms=latency_ms,
                    similarity=(match.similarity),
                    error=None,
                )

                return {
                    "trace_id": trace_id,
                    "correlation_id": (trace_id),
                    "question": (normalized_question),
                    "answer": match.answer,
                    "cache_hit": True,
                    "cache_result": "hit",
                    "similarity": round(
                        match.similarity,
                        6,
                    ),
                    "threshold": (self.threshold),
                    "latency_ms": round(
                        latency_ms,
                        3,
                    ),
                    "source": ("redis_semantic_cache"),
                    "matched_query": (match.query),
                    "cache_key": match.key,
                    "data_version": (match.data_version),
                    "record_id": (match.record_id),
                }

            pipeline_result = await self._run_pipeline(
                trace_id=trace_id,
                question=(normalized_question),
                force_error_stage=(force_error_stage),
                timeout_seconds=(timeout_seconds),
            )

            cache_key = None

            if store_miss:
                cache_key = await asyncio.to_thread(
                    self.cache.put,
                    query=(normalized_question),
                    answer=(pipeline_result["answer"]),
                    data_version=(data_version),
                    record_id=record_id,
                )

            latency_ms = (time.perf_counter() - request_started) * 1000.0

            self._record_metric(
                trace_id=trace_id,
                question=(normalized_question),
                cache_hit=False,
                status="ok",
                latency_ms=latency_ms,
                similarity=(best_similarity),
                error=None,
            )

            return {
                "trace_id": trace_id,
                "correlation_id": trace_id,
                "question": (normalized_question),
                "plan": pipeline_result["plan"],
                "draft": pipeline_result["draft"],
                "answer": pipeline_result["answer"],
                "review": pipeline_result["review"],
                "cache_hit": False,
                "cache_result": "miss",
                "similarity": round(
                    best_similarity,
                    6,
                ),
                "threshold": self.threshold,
                "latency_ms": round(
                    latency_ms,
                    3,
                ),
                "source": ("kafka_agent_pipeline"),
                "matched_query": None,
                "cache_key": cache_key,
                "data_version": (data_version),
                "record_id": record_id,
            }
        except Exception as error:
            latency_ms = (time.perf_counter() - request_started) * 1000.0

            self._record_metric(
                trace_id=trace_id,
                question=(normalized_question),
                cache_hit=cache_hit,
                status="error",
                latency_ms=latency_ms,
                similarity=(best_similarity),
                error=str(error),
            )
            raise

    def clear_metrics(
        self,
    ) -> None:
        """Clear only HW10 request metrics."""

        if self.metrics_file.exists():
            self.metrics_file.unlink()

    def close(
        self,
    ) -> None:
        """Close the semantic cache."""

        self.cache.close()
