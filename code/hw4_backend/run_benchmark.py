"""Run the 180-request HW4 N+1 benchmark."""

from __future__ import annotations

import getpass
import json
import time
from http.cookiejar import CookieJar
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import (
    HTTPCookieProcessor,
    Request,
    build_opener,
)

import numpy as np


API_BASE = "http://localhost:8682"
EMAIL = "srija.taduri@sjsu.edu"
RUNS_PER_CONFIGURATION = 30
PAGE_SIZES = (10, 50, 200)

VERSIONS = {
    "n_plus_one": "/api/hw4/benchmark/n-plus-one",
    "optimized": "/api/hw4/benchmark/optimized",
}

PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIRECTORY = PROJECT_ROOT / "reports" / "hw04" / "raw"
RAW_OUTPUT = OUTPUT_DIRECTORY / "nplus1_benchmark.json"
SUMMARY_OUTPUT = OUTPUT_DIRECTORY / "nplus1_summary.json"


def percentile(values: list[float], number: int) -> float:
    """Calculate a percentile and return four decimal places."""

    return round(float(np.percentile(values, number)), 4)


def send_json_request(
    opener,
    url: str,
    method: str = "GET",
    body: dict | None = None,
) -> tuple[dict, float]:
    """Send one JSON request and measure total HTTP latency."""

    encoded_body = None

    if body is not None:
        encoded_body = json.dumps(body).encode("utf-8")

    request = Request(
        url,
        data=encoded_body,
        method=method,
        headers={"Content-Type": "application/json"},
    )

    started = time.perf_counter()

    try:
        with opener.open(request, timeout=120) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        detail = error.read().decode("utf-8")
        raise RuntimeError(
            f"HTTP {error.code} from {url}: {detail}"
        ) from error
    except URLError as error:
        raise RuntimeError(
            "Could not connect to the FastAPI server at "
            f"{API_BASE}. Start it before running this script."
        ) from error

    request_latency_ms = (
        time.perf_counter() - started
    ) * 1000

    return result, round(request_latency_ms, 4)


def main() -> None:
    """Authenticate and run all benchmark configurations."""

    OUTPUT_DIRECTORY.mkdir(parents=True, exist_ok=True)

    password = getpass.getpass("HW4 login password: ")

    cookie_jar = CookieJar()
    opener = build_opener(HTTPCookieProcessor(cookie_jar))

    login_result, _ = send_json_request(
        opener,
        f"{API_BASE}/api/auth/login",
        method="POST",
        body={
            "email": EMAIL,
            "password": password,
        },
    )

    password = ""

    if not login_result.get("authenticated"):
        raise RuntimeError("Authentication was unsuccessful.")

    print(f"Authenticated as {login_result['user']['email']}")

    measurements: list[dict] = []

    for version, endpoint in VERSIONS.items():
        for page_size in PAGE_SIZES:
            print(
                f"Running {version}, page size {page_size}..."
            )

            for run_number in range(1, RUNS_PER_CONFIGURATION + 1):
                result, request_latency_ms = send_json_request(
                    opener,
                    (
                        f"{API_BASE}{endpoint}"
                        f"?page_size={page_size}"
                    ),
                )

                measurement = {
                    "version": version,
                    "page_size": page_size,
                    "run_number": run_number,
                    "record_count": result["record_count"],
                    "sql_statements": result["sql_statements"],
                    "database_latency_ms": result["latency_ms"],
                    "request_latency_ms": request_latency_ms,
                }

                measurements.append(measurement)

                print(
                    f"  run={run_number:02d} "
                    f"sql={result['sql_statements']} "
                    f"request_ms={request_latency_ms:.4f}"
                )

    summaries: list[dict] = []

    for version in VERSIONS:
        for page_size in PAGE_SIZES:
            matching = [
                item
                for item in measurements
                if item["version"] == version
                and item["page_size"] == page_size
            ]

            request_latencies = [
                item["request_latency_ms"]
                for item in matching
            ]

            database_latencies = [
                item["database_latency_ms"]
                for item in matching
            ]

            summaries.append(
                {
                    "version": version,
                    "page_size": page_size,
                    "request_count": len(matching),
                    "sql_statements_per_request": (
                        matching[0]["sql_statements"]
                    ),
                    "request_latency_ms": {
                        "p50": percentile(request_latencies, 50),
                        "p95": percentile(request_latencies, 95),
                        "p99": percentile(request_latencies, 99),
                    },
                    "database_latency_ms": {
                        "p50": percentile(database_latencies, 50),
                        "p95": percentile(database_latencies, 95),
                        "p99": percentile(database_latencies, 99),
                    },
                }
            )

    RAW_OUTPUT.write_text(
        json.dumps(
            {
                "seed": 6082,
                "total_requests": len(measurements),
                "measurements": measurements,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    SUMMARY_OUTPUT.write_text(
        json.dumps(
            {
                "seed": 6082,
                "total_requests": len(measurements),
                "summaries": summaries,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    print()
    print(f"Total measured requests: {len(measurements)}")
    print(f"Raw results: {RAW_OUTPUT}")
    print(f"Summary: {SUMMARY_OUTPUT}")

    for item in summaries:
        latency = item["request_latency_ms"]

        print(
            f"{item['version']:12} "
            f"page_size={item['page_size']:3} "
            f"sql={item['sql_statements_per_request']:3} "
            f"p50={latency['p50']:.4f} "
            f"p95={latency['p95']:.4f} "
            f"p99={latency['p99']:.4f}"
        )


if __name__ == "__main__":
    main()