"""Compare unkeyed and keyed Kafka ordering with two Writers."""

from __future__ import annotations

import asyncio
import json
import random
import subprocess
import sys
import time
import uuid
from pathlib import Path
from typing import Any

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer

from hw8_kafka.config import (
    KAFKA_BOOTSTRAP_SERVERS,
    PREFIX,
    VERIFY_SEED,
)

INPUT_TOPIC = f"{PREFIX}_reliability_test"
OUTPUT_TOPIC = f"{PREFIX}_ordering_results"
MESSAGE_COUNT = 20

BASE_PATH = Path("reports/hw08/raw/part3")
OUTPUT_PATH = BASE_PATH / "ordering_result.json"


async def wait_for_files(
    paths: list[Path],
    *,
    timeout: float,
) -> None:
    """Wait until all Writer readiness files exist."""

    started = time.monotonic()

    while not all(path.exists() for path in paths):
        if time.monotonic() - started > timeout:
            raise TimeoutError("Writer readiness timed out")

        await asyncio.sleep(0.1)


def stop_processes(
    processes: list[subprocess.Popen[Any]],
) -> None:
    """Terminate the two Writer processes."""

    for process in processes:
        if process.poll() is None:
            process.terminate()

    for process in processes:
        try:
            process.wait(timeout=15)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=10)


async def run_experiment(
    *,
    label: str,
    keyed: bool,
) -> dict[str, Any]:
    """Run one 20-message ordering experiment."""

    run_id = f"{label}-{uuid.uuid4()}"
    group_id = f"{PREFIX}_ordering_{label}_{uuid.uuid4()}"

    ready_paths = [
        BASE_PATH / f"{label}_writer_1.ready",
        BASE_PATH / f"{label}_writer_2.ready",
    ]
    log_paths = [
        BASE_PATH / f"{label}_writer_1.log",
        BASE_PATH / f"{label}_writer_2.log",
    ]

    for path in ready_paths + log_paths:
        path.unlink(missing_ok=True)

    log_files = [
        path.open(
            "w",
            encoding="utf-8",
        )
        for path in log_paths
    ]
    processes = []

    for index in range(2):
        process = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "hw8_kafka.ordering_writer",
                "--worker-name",
                f"WRITER-{index + 1}",
                "--group-id",
                group_id,
                "--run-id",
                run_id,
                "--ready-path",
                str(ready_paths[index]),
                "--delay-mode",
                ("none" if keyed else "split"),
            ],
            stdout=log_files[index],
            stderr=subprocess.STDOUT,
        )
        processes.append(process)

    result_consumer = AIOKafkaConsumer(
        OUTPUT_TOPIC,
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
        group_id=(f"{PREFIX}_result_{label}_{uuid.uuid4()}"),
        auto_offset_reset="latest",
        enable_auto_commit=False,
        value_deserializer=lambda value: json.loads(value.decode("utf-8")),
    )
    producer = AIOKafkaProducer(
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
        value_serializer=lambda value: json.dumps(value).encode("utf-8"),
    )

    try:
        await wait_for_files(
            ready_paths,
            timeout=45,
        )

        await result_consumer.start()
        await producer.start()

        await result_consumer.getmany(timeout_ms=1000)

        generator = random.Random(VERIFY_SEED)
        published = []

        for sequence in range(MESSAGE_COUNT):
            payload = {
                "run_id": run_id,
                "sequence": sequence,
                "seeded_value": (
                    generator.randint(
                        1000,
                        9999,
                    )
                ),
            }

            if keyed:
                metadata = await producer.send_and_wait(
                    INPUT_TOPIC,
                    payload,
                    key=(f"{PREFIX}-{VERIFY_SEED}").encode(),
                )
            else:
                metadata = await producer.send_and_wait(
                    INPUT_TOPIC,
                    payload,
                    key=None,
                    partition=(sequence % 2),
                )

            published.append(
                {
                    "sequence": sequence,
                    "partition": (metadata.partition),
                    "offset": (metadata.offset),
                }
            )

        completed = []

        while len(completed) < MESSAGE_COUNT:
            message = await asyncio.wait_for(
                result_consumer.getone(),
                timeout=60,
            )

            if message.value.get("run_id") != run_id:
                continue

            completed.append(message.value)

        await result_consumer.commit()

        completion_order = [item["sequence"] for item in completed]
        partitions = sorted({item["partition"] for item in published})
        workers_used = sorted({item["worker"] for item in completed})

        return {
            "label": label,
            "keyed": keyed,
            "run_id": run_id,
            "message_count": MESSAGE_COUNT,
            "verify_seed": VERIFY_SEED,
            "input_order": list(range(MESSAGE_COUNT)),
            "completion_order": (completion_order),
            "partitions_used": partitions,
            "workers_used": workers_used,
            "published": published,
            "completed": completed,
            "order_preserved": (completion_order == list(range(MESSAGE_COUNT))),
        }
    finally:
        await producer.stop()
        await result_consumer.stop()
        stop_processes(processes)

        for log_file in log_files:
            log_file.close()


async def main() -> None:
    """Run unkeyed and keyed ordering tests."""

    BASE_PATH.mkdir(
        parents=True,
        exist_ok=True,
    )

    unkeyed = await run_experiment(
        label="unkeyed",
        keyed=False,
    )
    keyed = await run_experiment(
        label="keyed",
        keyed=True,
    )

    evidence = {
        "message_count_per_run": (MESSAGE_COUNT),
        "verify_seed": VERIFY_SEED,
        "writer_processes": 2,
        "unkeyed": unkeyed,
        "keyed": keyed,
        "comparison_passed": (
            not unkeyed["order_preserved"]
            and len(unkeyed["partitions_used"]) == 2
            and keyed["order_preserved"]
            and len(keyed["partitions_used"]) == 1
        ),
    }

    OUTPUT_PATH.write_text(
        json.dumps(
            evidence,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    assert evidence["comparison_passed"]

    print("HOMEWORK 8 PART 3: ORDERING WITH TWO WRITERS")
    print("=" * 68)
    print(f"Messages per run:          {MESSAGE_COUNT}")
    print("Writer processes:          2")
    print(f"VERIFY_SEED:               {VERIFY_SEED}")
    print("-" * 68)
    print(f"Unkeyed partitions:        {unkeyed['partitions_used']}")
    print(f"Unkeyed workers:           {unkeyed['workers_used']}")
    print(f"Unkeyed order preserved:   {unkeyed['order_preserved']}")
    print(f"Unkeyed completion order:  {unkeyed['completion_order']}")
    print("-" * 68)
    print(f"Keyed partitions:          {keyed['partitions_used']}")
    print(f"Keyed workers used:        {keyed['workers_used']}")
    print(f"Keyed order preserved:     {keyed['order_preserved']}")
    print(f"Keyed completion order:    {keyed['completion_order']}")
    print("=" * 68)
    print("PASS: UNKEYED RUN SHOWED CROSS-PARTITION REORDERING")
    print("PASS: SAME KEY PRESERVED ALL 20 MESSAGE POSITIONS")
    print(f"Saved: {OUTPUT_PATH}")


if __name__ == "__main__":
    asyncio.run(main())
