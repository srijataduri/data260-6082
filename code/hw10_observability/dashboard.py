"""Streamlit operations dashboard for Homework 10."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from hw10_observability.config import (
    DOMAIN,
    PREFIX,
    REQUEST_METRICS_FILE,
    SID4,
    STUDENT_NAME,
    TRACE_FILE,
)

PART2_FILE = Path("reports/hw10/raw/part2/pipeline_evaluation.json")
PART3_FILE = Path("reports/hw10/raw/part3/judge_validation.json")
PART4_FILE = Path("reports/hw10/raw/part4/latency_experiment.json")
SMOKE_FILE = Path("reports/hw10/raw/part4/instrumented_smoke_result.json")
FAILURE_FILE = Path("reports/hw10/raw/part4/failed_trace_result.json")


@st.cache_data
def load_json(
    path_text: str,
    modified_time: float,
) -> dict[str, Any]:
    """Load one JSON document."""

    del modified_time
    path = Path(path_text)

    return json.loads(path.read_text(encoding="utf-8"))


@st.cache_data
def load_jsonl(
    path_text: str,
    modified_time: float,
) -> list[dict[str, Any]]:
    """Load valid objects from a JSONL file."""

    del modified_time
    path = Path(path_text)

    if not path.exists():
        return []

    rows: list[dict[str, Any]] = []

    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()

        if not stripped:
            continue

        try:
            payload = json.loads(stripped)
        except json.JSONDecodeError:
            continue

        if isinstance(payload, dict):
            rows.append(payload)

    return rows


def file_mtime(
    path: Path,
) -> float:
    """Return a file timestamp or zero."""

    if not path.exists():
        return 0.0

    return path.stat().st_mtime


def json_data(
    path: Path,
) -> dict[str, Any]:
    """Load JSON with cache invalidation."""

    return load_json(
        str(path),
        file_mtime(path),
    )


def jsonl_data(
    path: Path,
) -> list[dict[str, Any]]:
    """Load JSONL with cache invalidation."""

    return load_jsonl(
        str(path),
        file_mtime(path),
    )


def filter_metrics(
    rows: list[dict[str, Any]],
    window_label: str,
) -> pd.DataFrame:
    """Filter request metrics by selected window."""

    frame = pd.DataFrame(rows)

    if frame.empty:
        return frame

    frame["timestamp"] = pd.to_datetime(
        frame["timestamp"],
        utc=True,
        errors="coerce",
    )
    frame["latency_ms"] = pd.to_numeric(
        frame["latency_ms"],
        errors="coerce",
    )

    hours_by_label = {
        "Last 1 hour": 1,
        "Last 6 hours": 6,
        "Last 24 hours": 24,
    }

    if window_label in hours_by_label:
        cutoff = pd.Timestamp.now(tz="UTC") - pd.Timedelta(
            hours=hours_by_label[window_label]
        )
        frame = frame[frame["timestamp"] >= cutoff]

    return frame


def render_summary() -> None:
    """Render operational summary metrics."""

    st.header("Summary")

    window_label = st.selectbox(
        "Summary time window",
        (
            "Last 1 hour",
            "Last 6 hours",
            "Last 24 hours",
            "All recorded evidence",
        ),
        index=2,
    )

    rows = jsonl_data(REQUEST_METRICS_FILE)
    frame = filter_metrics(
        rows,
        window_label,
    )

    if frame.empty:
        st.warning("No request metrics were found for the selected time window.")
        st.caption(f"Data source: {REQUEST_METRICS_FILE}")
        return

    request_count = len(frame)
    hit_count = int((frame["cache_result"] == "hit").sum())
    miss_count = int((frame["cache_result"] == "miss").sum())
    error_count = int((frame["status"] == "error").sum())

    hit_rate = hit_count / request_count * 100.0
    error_rate = error_count / request_count * 100.0

    valid_latency = frame["latency_ms"].dropna()

    p50_latency = float(valid_latency.quantile(0.50))
    p95_latency = float(valid_latency.quantile(0.95))

    first_row = st.columns(4)
    first_row[0].metric(
        "Recent requests",
        request_count,
    )
    first_row[1].metric(
        "Cache hits",
        hit_count,
    )
    first_row[2].metric(
        "Cache misses",
        miss_count,
    )
    first_row[3].metric(
        "Semantic-cache hit rate",
        f"{hit_rate:.2f}%",
    )

    second_row = st.columns(4)
    second_row[0].metric(
        "Errors",
        error_count,
    )
    second_row[1].metric(
        "Error rate",
        f"{error_rate:.2f}%",
    )
    second_row[2].metric(
        "End-to-end p50",
        f"{p50_latency / 1000.0:.3f} s",
    )
    second_row[3].metric(
        "End-to-end p95",
        f"{p95_latency / 1000.0:.3f} s",
    )

    st.caption(
        f"Time window for every metric above: "
        f"{window_label}. Data source: "
        f"{REQUEST_METRICS_FILE}."
    )

    st.subheader("Cache paths")
    cache_table = pd.DataFrame(
        [
            {
                "Path": "Cache hit",
                "Requests": hit_count,
                "Percentage": (f"{hit_rate:.2f}%"),
                "Data source": str(REQUEST_METRICS_FILE),
                "Time window": window_label,
            },
            {
                "Path": "Cache miss",
                "Requests": miss_count,
                "Percentage": (f"{100.0 - hit_rate:.2f}%"),
                "Data source": str(REQUEST_METRICS_FILE),
                "Time window": window_label,
            },
        ]
    )
    st.dataframe(
        cache_table,
        use_container_width=True,
        hide_index=True,
    )

    latency = json_data(PART4_FILE)

    st.subheader("50-miss latency experiment")
    stage_frame = pd.DataFrame(latency["stage_metrics"]).rename(
        columns={
            "stage": "Stage",
            "p50_ms": "p50 (ms)",
            "p95_ms": "p95 (ms)",
            "mean_ms": "Mean (ms)",
            ("percent_of_miss_end_to_end"): "% of miss E2E",
        }
    )

    st.dataframe(
        stage_frame,
        use_container_width=True,
        hide_index=True,
    )

    dominant = latency["dominant_contributor"]
    st.info(
        "Dominant contributor: "
        f"{dominant['stage']} "
        f"({dominant['percent_of_miss_end_to_end']:.3f}%). "
        f"{dominant['optimization']}"
    )
    st.caption(f"Time window: fixed 50-request experiment. Data source: {PART4_FILE}.")


def render_evaluation() -> None:
    """Render pipeline and judge evaluations."""

    st.header("Evaluation")

    part2 = json_data(PART2_FILE)
    evaluation = part2["evaluation"]

    st.subheader("Pipeline evaluation")

    pipeline_rows = [
        {
            "Case": evaluation["trace_id"],
            "Pipeline stage": "Planner",
            "Criterion": "Plan Quality",
            "Score": evaluation["plan_quality"]["score"],
            "Scale": "1-5",
            "Reason": evaluation["plan_quality"]["reason"],
        },
        {
            "Case": evaluation["trace_id"],
            "Pipeline stage": "Writer",
            "Criterion": ("Writer Helpfulness"),
            "Score": evaluation["writer_helpfulness"]["score"],
            "Scale": "1-5",
            "Reason": evaluation["writer_helpfulness"]["reason"],
        },
        {
            "Case": evaluation["trace_id"],
            "Pipeline stage": "Reviewer",
            "Criterion": ("Final Answer Helpfulness"),
            "Score": evaluation["final_answer_helpfulness"]["score"],
            "Scale": "1-5",
            "Reason": evaluation["final_answer_helpfulness"]["reason"],
        },
    ]

    pipeline_frame = pd.DataFrame(pipeline_rows)
    st.dataframe(
        pipeline_frame,
        use_container_width=True,
        hide_index=True,
    )

    comparison = evaluation["final_vs_draft"]
    comparison_columns = st.columns(3)
    comparison_columns[0].metric(
        "Writer draft score",
        f"{comparison['draft_score']}/5",
    )
    comparison_columns[1].metric(
        "Reviewer final score",
        f"{comparison['final_score']}/5",
    )
    comparison_columns[2].metric(
        "Final − draft",
        comparison["difference"],
    )

    st.write(comparison["interpretation"])
    st.info(evaluation["coordination_interpretation"])
    st.caption(
        f"Data source: {PART2_FILE}. Case linkage uses correlation_id as trace_id."
    )

    st.subheader("Human-versus-judge validation")

    validation = json_data(PART3_FILE)
    primary = validation["primary_metrics"]
    repeatability = validation["repeatability"]
    trust = validation["trust_assessment"]

    validation_columns = st.columns(4)
    validation_columns[0].metric(
        "Spearman correlation",
        primary["spearman_correlation"],
    )
    validation_columns[1].metric(
        "Mean absolute difference",
        primary["mean_absolute_difference"],
    )
    validation_columns[2].metric(
        "Repeated score changes",
        (f"{repeatability['changed_comparisons']}/{repeatability['comparison_count']}"),
    )
    validation_columns[3].metric(
        "Change rate",
        (f"{repeatability['change_rate_percent']}%"),
    )

    case_rows = []

    for item in validation["per_case"]:
        case_rows.append(
            {
                "Case": item["case_id"],
                "Human": (item["human_label"]),
                "Judge run 1": (item["run_1"]["score"]),
                "Judge run 2": (item["run_2"]["score"]),
                "Judge run 3": (item["run_3"]["score"]),
                "Judge mean": (item["average_judge_score"]),
                "Absolute difference": (item["absolute_difference"]),
            }
        )

    st.dataframe(
        pd.DataFrame(case_rows),
        use_container_width=True,
        hide_index=True,
    )

    if trust["trusted_for_deployment_gating"]:
        st.success(trust["conclusion"])
    else:
        st.warning(trust["conclusion"])

    st.write(
        "Interpretation: the judge was "
        "repeatable, but its weak correlation "
        "and large mean difference show that "
        "repeatability alone is not enough for "
        "deployment gating. Human review is "
        "still required."
    )
    st.caption(
        f"Data source: {PART3_FILE}. Evaluation set: 20 frozen cases, three judge runs."
    )


def render_trace_lookup() -> None:
    """Render a trace lookup interface."""

    st.header("Trace Lookup")

    smoke = json_data(SMOKE_FILE)
    failure = json_data(FAILURE_FILE)

    examples = {
        "Successful cache miss": (smoke["cache_miss"]["trace_id"]),
        "Cache hit": (smoke["cache_hit"]["trace_id"]),
        "Controlled failure": (failure["trace_id"]),
    }

    st.write("Example trace IDs")
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "Trace type": name,
                    "trace_id": trace_id,
                }
                for name, trace_id in examples.items()
            ]
        ),
        use_container_width=True,
        hide_index=True,
    )

    trace_id = st.text_input(
        "Enter trace_id",
        value=examples["Successful cache miss"],
    ).strip()

    spans = jsonl_data(TRACE_FILE)

    matching = [span for span in spans if str(span.get("trace_id")) == trace_id]

    stage_order = {
        stage: position
        for position, stage in enumerate(
            (
                "cache_lookup",
                "inbox",
                "planner",
                "tasks",
                "writer",
                "drafts",
                "reviewer",
                "final",
                "evaluation",
            )
        )
    }

    matching.sort(
        key=lambda span: stage_order.get(
            str(span.get("stage")),
            999,
        )
    )

    if not trace_id:
        st.info("Enter a trace ID to inspect.")
        return

    if not matching:
        st.error("No trace was found for this ID.")
        st.caption(f"Data source: {TRACE_FILE}.")
        return

    cache_span = next(
        (span for span in matching if span.get("stage") == "cache_lookup"),
        None,
    )

    cache_result = "unknown"

    if cache_span:
        cache_result = str(
            cache_span.get(
                "metadata",
                {},
            ).get(
                "cache_result",
                "unknown",
            )
        )

    has_error = any(span.get("status") == "error" for span in matching)

    if has_error:
        st.error("Failed trace: an error stopped the request journey.")
    elif cache_result == "hit":
        st.success("Cache-hit path: the request ended after semantic-cache lookup.")
    else:
        st.info(
            "Cache-miss path: the request "
            "continued through Kafka agents "
            "and evaluation when available."
        )

    path_columns = st.columns(4)
    path_columns[0].metric(
        "Trace stages",
        len(matching),
    )
    path_columns[1].metric(
        "Cache result",
        cache_result,
    )
    path_columns[2].metric(
        "Errors",
        sum(span.get("status") == "error" for span in matching),
    )
    path_columns[3].metric(
        "Total traced duration",
        (f"{sum(float(span['duration_ms']) for span in matching):.3f} ms"),
    )

    journey_rows = []

    for span in matching:
        journey_rows.append(
            {
                "Stage": span["stage"],
                "Start time": (span["start_time"]),
                "End time": span["end_time"],
                "Duration (ms)": (span["duration_ms"]),
                "Status": span["status"],
                "Error": (span.get("error") or ""),
            }
        )

    st.subheader("Full request journey")
    st.dataframe(
        pd.DataFrame(journey_rows),
        use_container_width=True,
        hide_index=True,
    )

    st.caption(
        f"Data source: {TRACE_FILE}. Stages are displayed in required request order."
    )


def main() -> None:
    """Render the selected dashboard page."""

    st.set_page_config(
        page_title=("HW10 Transit Observability"),
        page_icon="🚌",
        layout="wide",
    )

    st.title("Municipal Transit Agent Observability")
    st.caption(
        f"Student: {STUDENT_NAME} | SID4: {SID4} | Prefix: {PREFIX} | Domain: {DOMAIN}"
    )

    page = st.sidebar.radio(
        "Dashboard page",
        (
            "Summary",
            "Evaluation",
            "Trace Lookup",
        ),
    )

    st.sidebar.markdown("---")
    st.sidebar.caption("DATA 260 Homework 10")

    if page == "Summary":
        render_summary()
    elif page == "Evaluation":
        render_evaluation()
    else:
        render_trace_lookup()


if __name__ == "__main__":
    main()
