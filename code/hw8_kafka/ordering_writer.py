"""Writer process used by the HW8 ordering experiment."""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer

from hw8_kafka.config import (
    KAFKA_BOOTSTRAP_SERVERS,
    PREFIX,
)

INPUT_TOPIC = f"{PREFIX}_reliability_test"
OUTPUT_TOPIC = f"{PREFIX}_ordering_results"


async def run(
    *,
    worker_name: str,
    group_id: str,
    run_id: str,
    ready_path: Path,
    delay_mode: str,
) -> None:
    """Consume ordering tasks and publish completion events."""

    consumer = AIOKafkaConsumer(
        INPUT_TOPIC,
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
        group_id=group_id,
        auto_offset_reset="latest",
        enable_auto_commit=False,
        session_timeout_ms=45000,
        heartbeat_interval_ms=3000,
        max_poll_interval_ms=900000,
        value_deserializer=lambda value: json.loads(value.decode("utf-8")),
    )
    producer = AIOKafkaProducer(
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
        value_serializer=lambda value: json.dumps(value).encode("utf-8"),
    )

    await consumer.start()
    await producer.start()

    try:
        await asyncio.sleep(2)
        await consumer.getmany(timeout_ms=1000)
        await consumer.commit()

        ready_path.write_text(
            "ready\n",
            encoding="utf-8",
        )

        print(
            f"[{worker_name}] READY group={group_id}",
            flush=True,
        )

        async for message in consumer:
            payload = message.value

            if payload.get("run_id") != run_id:
                await consumer.commit()
                continue

            sequence = int(payload["sequence"])

            if delay_mode == "split" and sequence % 2 == 0:
                await asyncio.sleep(0.15)

            completion = {
                "run_id": run_id,
                "worker": worker_name,
                "sequence": sequence,
                "input_partition": (message.partition),
                "input_offset": (message.offset),
            }

            metadata = await producer.send_and_wait(
                OUTPUT_TOPIC,
                completion,
                key=run_id.encode("utf-8"),
            )

            print(
                f"[{worker_name}] COMPLETED "
                f"sequence={sequence} "
                f"input_partition="
                f"{message.partition} "
                f"result_offset="
                f"{metadata.offset}",
                flush=True,
            )

            await consumer.commit()
    finally:
        await producer.stop()
        await consumer.stop()


def main() -> None:
    """Parse arguments and run one Writer process."""

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--worker-name",
        required=True,
    )
    parser.add_argument(
        "--group-id",
        required=True,
    )
    parser.add_argument(
        "--run-id",
        required=True,
    )
    parser.add_argument(
        "--ready-path",
        required=True,
        type=Path,
    )
    parser.add_argument(
        "--delay-mode",
        choices=["none", "split"],
        required=True,
    )
    arguments = parser.parse_args()

    asyncio.run(
        run(
            worker_name=(arguments.worker_name),
            group_id=arguments.group_id,
            run_id=arguments.run_id,
            ready_path=(arguments.ready_path),
            delay_mode=(arguments.delay_mode),
        )
    )


if __name__ == "__main__":
    main()
