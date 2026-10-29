"""Worker intentionally terminated before its Kafka offset commit."""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

from aiokafka import AIOKafkaConsumer

from hw8_kafka.config import (
    KAFKA_BOOTSTRAP_SERVERS,
)


async def run(
    *,
    topic: str,
    group_id: str,
    ready_path: Path,
    receipt_path: Path,
) -> None:
    """Receive one message and wait without committing."""

    consumer = AIOKafkaConsumer(
        topic,
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
        group_id=group_id,
        auto_offset_reset="latest",
        enable_auto_commit=False,
        value_deserializer=lambda value: json.loads(value.decode("utf-8")),
    )

    await consumer.start()

    try:
        await consumer.getmany(timeout_ms=1000)

        await consumer.commit()

        print(
            "[CRASH-WORKER] BASELINE OFFSETS COMMITTED",
            flush=True,
        )

        ready_path.write_text(
            "ready\n",
            encoding="utf-8",
        )
        print(
            "[CRASH-WORKER] READY",
            flush=True,
        )

        message = await consumer.getone()

        receipt = {
            "topic": message.topic,
            "partition": message.partition,
            "offset": message.offset,
            "correlation_id": (message.value.get("correlation_id")),
            "offset_committed": False,
        }

        receipt_path.write_text(
            json.dumps(
                receipt,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

        print(
            "[CRASH-WORKER] RECEIVED "
            f"partition={message.partition} "
            f"offset={message.offset}",
            flush=True,
        )
        print(
            "[CRASH-WORKER] WAITING WITHOUT OFFSET COMMIT",
            flush=True,
        )

        await asyncio.sleep(600)
    finally:
        await consumer.stop()


def main() -> None:
    """Parse arguments and start the crash worker."""

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--topic",
        required=True,
    )
    parser.add_argument(
        "--group-id",
        required=True,
    )
    parser.add_argument(
        "--ready-path",
        required=True,
        type=Path,
    )
    parser.add_argument(
        "--receipt-path",
        required=True,
        type=Path,
    )
    arguments = parser.parse_args()

    asyncio.run(
        run(
            topic=arguments.topic,
            group_id=arguments.group_id,
            ready_path=arguments.ready_path,
            receipt_path=(arguments.receipt_path),
        )
    )


if __name__ == "__main__":
    main()
