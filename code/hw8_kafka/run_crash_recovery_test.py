"""Demonstrate manual-offset recovery after worker death."""

from __future__ import annotations

import asyncio
import json
import subprocess
import sys
import time
import uuid
from pathlib import Path

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from aiokafka.structs import TopicPartition

from hw8_kafka.config import (
    KAFKA_BOOTSTRAP_SERVERS,
    PREFIX,
)

TEST_TOPIC = f"{PREFIX}_reliability_test"

BASE_PATH = Path("reports/hw08/raw/part3")
READY_PATH = BASE_PATH / "crash_worker_ready.txt"
RECEIPT_PATH = BASE_PATH / "crash_worker_receipt.json"
WORKER_LOG_PATH = BASE_PATH / "crash_worker.log"
OUTPUT_PATH = BASE_PATH / "crash_recovery_result.json"


async def wait_for_file(
    path: Path,
    *,
    timeout: float,
) -> None:
    """Wait until a worker creates an evidence file."""

    started = time.monotonic()

    while not path.exists():
        if time.monotonic() - started > timeout:
            raise TimeoutError(f"Timed out waiting for {path}")

        await asyncio.sleep(0.1)


async def main() -> None:
    """Terminate a worker and recover its uncommitted message."""

    BASE_PATH.mkdir(
        parents=True,
        exist_ok=True,
    )

    for path in (
        READY_PATH,
        RECEIPT_PATH,
        WORKER_LOG_PATH,
        OUTPUT_PATH,
    ):
        path.unlink(missing_ok=True)

    correlation_id = f"crash-{uuid.uuid4()}"
    group_id = f"{PREFIX}_crash_{uuid.uuid4()}"

    log_file = WORKER_LOG_PATH.open(
        "w",
        encoding="utf-8",
    )

    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "hw8_kafka.crash_worker",
            "--topic",
            TEST_TOPIC,
            "--group-id",
            group_id,
            "--ready-path",
            str(READY_PATH),
            "--receipt-path",
            str(RECEIPT_PATH),
        ],
        stdout=log_file,
        stderr=subprocess.STDOUT,
    )

    producer = AIOKafkaProducer(
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
        value_serializer=lambda value: json.dumps(value).encode("utf-8"),
    )

    try:
        await wait_for_file(
            READY_PATH,
            timeout=30,
        )

        await producer.start()

        payload = {
            "correlation_id": correlation_id,
            "question": ("Worker-death recovery test"),
        }

        sent = await producer.send_and_wait(
            TEST_TOPIC,
            payload,
            key=correlation_id.encode("utf-8"),
        )

        await wait_for_file(
            RECEIPT_PATH,
            timeout=30,
        )

        first_receipt = json.loads(
            RECEIPT_PATH.read_text(
                encoding="utf-8",
            )
        )

        process.terminate()
        process.wait(timeout=15)
        log_file.flush()

        recovery_consumer = AIOKafkaConsumer(
            TEST_TOPIC,
            bootstrap_servers=(KAFKA_BOOTSTRAP_SERVERS),
            group_id=group_id,
            auto_offset_reset="earliest",
            enable_auto_commit=False,
            value_deserializer=lambda value: json.loads(value.decode("utf-8")),
        )

        await recovery_consumer.start()

        try:
            recovered = await asyncio.wait_for(
                recovery_consumer.getone(),
                timeout=60,
            )

            await recovery_consumer.commit()

            topic_partition = TopicPartition(
                recovered.topic,
                recovered.partition,
            )
            committed_position = await recovery_consumer.committed(topic_partition)
        finally:
            await recovery_consumer.stop()

        evidence = {
            "topic": TEST_TOPIC,
            "group_id": group_id,
            "correlation_id": correlation_id,
            "published_partition": (sent.partition),
            "published_offset": sent.offset,
            "first_worker": first_receipt,
            "worker_exit_code": (process.returncode),
            "recovered_partition": (recovered.partition),
            "recovered_offset": (recovered.offset),
            "recovered_correlation_id": (recovered.value["correlation_id"]),
            "committed_position": (committed_position),
            "redelivery_verified": (
                first_receipt["partition"] == recovered.partition
                and first_receipt["offset"] == recovered.offset
                and recovered.value["correlation_id"] == correlation_id
            ),
            "manual_commit_verified": (committed_position == recovered.offset + 1),
        }

        OUTPUT_PATH.write_text(
            json.dumps(
                evidence,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

        assert evidence["redelivery_verified"]
        assert evidence["manual_commit_verified"]

        print("HOMEWORK 8 PART 3: WORKER DEATH AND RECOVERY")
        print("=" * 60)
        print(f"Worker received offset:  {first_receipt['offset']}")
        print(f"Offset committed before death: {first_receipt['offset_committed']}")
        print("Worker terminated:       True")
        print(f"Recovered offset:        {recovered.offset}")
        print(f"Same correlation ID:     {evidence['redelivery_verified']}")
        print(f"Committed after recovery: {evidence['manual_commit_verified']}")
        print("=" * 60)
        print("PASS: UNCOMMITTED MESSAGE WAS REDELIVERED")
        print("PASS: RECOVERY WORKER COMMITTED AFTER PROCESSING")
        print(f"Saved: {OUTPUT_PATH}")
    finally:
        await producer.stop()

        if process.poll() is None:
            process.terminate()
            process.wait(timeout=15)

        log_file.close()


if __name__ == "__main__":
    asyncio.run(main())
