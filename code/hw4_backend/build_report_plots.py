"""Create DATA 260 HW4 report plots from saved JSON results."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np


ROOT_DIR = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT_DIR / "reports" / "hw04" / "raw"
OUTPUT_DIR = ROOT_DIR / "reports" / "hw04" / "screenshots"

COLORS = {
    "n_plus_one": "#c2415d",
    "optimized": "#315fc4",
    "A_no_rag": "#b45353",
    "B_basic_rag": "#3b82b8",
    "C_engineered_rag": "#4c9a6a",
}


def load_json(path: Path) -> dict:
    """Load a JSON file."""

    return json.loads(path.read_text(encoding="utf-8"))


def finish_plot(path: Path) -> None:
    """Save and close the current Matplotlib figure."""

    plt.tight_layout()
    plt.savefig(
        path,
        dpi=200,
        bbox_inches="tight",
        facecolor="white",
    )
    plt.close()
    print(f"Created {path.relative_to(ROOT_DIR)}")


def benchmark_lookup(
    summaries: list[dict],
    version: str,
    page_size: int,
) -> dict:
    """Return one benchmark summary configuration."""

    return next(
        item
        for item in summaries
        if (
            item["version"] == version
            and item["page_size"] == page_size
        )
    )


def plot_request_latency(summaries: list[dict]) -> None:
    """Plot p50 and p95 HTTP request latency."""

    page_sizes = [10, 50, 200]

    plt.figure(figsize=(9, 5.5))

    for version, label in [
        ("n_plus_one", "N+1"),
        ("optimized", "Optimized"),
    ]:
        p50 = [
            benchmark_lookup(
                summaries,
                version,
                size,
            )["request_latency_ms"]["p50"]
            for size in page_sizes
        ]
        p95 = [
            benchmark_lookup(
                summaries,
                version,
                size,
            )["request_latency_ms"]["p95"]
            for size in page_sizes
        ]

        color = COLORS[version]

        plt.plot(
            page_sizes,
            p50,
            marker="o",
            linewidth=2.5,
            color=color,
            label=f"{label} p50",
        )
        plt.plot(
            page_sizes,
            p95,
            marker="s",
            linewidth=2,
            linestyle="--",
            color=color,
            alpha=0.75,
            label=f"{label} p95",
        )

    plt.title("N+1 vs. Optimized Request Latency")
    plt.xlabel("Page size")
    plt.ylabel("Request latency (ms)")
    plt.xticks(page_sizes)
    plt.grid(axis="y", alpha=0.25)
    plt.legend()

    finish_plot(
        OUTPUT_DIR / "01_nplus1_request_latency.png"
    )


def plot_sql_statements(summaries: list[dict]) -> None:
    """Plot SQL statements per request."""

    page_sizes = [10, 50, 200]
    positions = np.arange(len(page_sizes))
    width = 0.36

    n_plus_one = [
        benchmark_lookup(
            summaries,
            "n_plus_one",
            size,
        )["sql_statements_per_request"]
        for size in page_sizes
    ]
    optimized = [
        benchmark_lookup(
            summaries,
            "optimized",
            size,
        )["sql_statements_per_request"]
        for size in page_sizes
    ]

    plt.figure(figsize=(9, 5.5))

    bars_one = plt.bar(
        positions - width / 2,
        n_plus_one,
        width,
        color=COLORS["n_plus_one"],
        label="N+1",
    )
    bars_two = plt.bar(
        positions + width / 2,
        optimized,
        width,
        color=COLORS["optimized"],
        label="Optimized",
    )

    plt.bar_label(bars_one, padding=3)
    plt.bar_label(bars_two, padding=3)

    plt.title("SQL Statements per Request")
    plt.xlabel("Page size")
    plt.ylabel("SQL statement count")
    plt.xticks(positions, page_sizes)
    plt.grid(axis="y", alpha=0.25)
    plt.legend()

    finish_plot(
        OUTPUT_DIR / "02_sql_statement_comparison.png"
    )


def metric_rate(item: dict, metric: str) -> float:
    """Return a metric rate as a percentage."""

    rate = item[metric]["rate"]

    if rate is None:
        return np.nan

    return rate * 100


def plot_rag_variants(variant_data: dict) -> None:
    """Compare quality metrics for the three RAG variants."""

    variants = [
        "A_no_rag",
        "B_basic_rag",
        "C_engineered_rag",
    ]
    labels = ["A: No RAG", "B: Basic RAG", "C: Engineered RAG"]
    metrics = [
        ("answer_accuracy", "Answer accuracy"),
        ("grounded_rate", "Grounded rate"),
        ("refusal_accuracy", "Refusal accuracy"),
    ]

    positions = np.arange(len(variants))
    width = 0.23

    plt.figure(figsize=(10, 5.8))

    for offset, (metric, label) in enumerate(metrics):
        values = [
            metric_rate(variant_data[variant], metric)
            for variant in variants
        ]

        bars = plt.bar(
            positions + (offset - 1) * width,
            values,
            width,
            label=label,
        )

        for bar, value in zip(bars, values):
            if not np.isnan(value):
                plt.text(
                    bar.get_x() + bar.get_width() / 2,
                    value + 1.5,
                    f"{value:.1f}%",
                    ha="center",
                    va="bottom",
                    fontsize=8,
                )

    plt.title("RAG Variant Quality at top_k = 3")
    plt.ylabel("Score (%)")
    plt.ylim(0, 112)
    plt.xticks(positions, labels)
    plt.grid(axis="y", alpha=0.25)
    plt.legend(loc="upper left")

    finish_plot(
        OUTPUT_DIR / "03_rag_variant_quality.png"
    )


def plot_top_k_tradeoff(top_k_data: dict) -> None:
    """Plot engineered-RAG quality and cost by top_k."""

    top_k_values = [1, 3, 5]
    labels = [str(value) for value in top_k_values]

    answer_accuracy = [
        metric_rate(top_k_data[label], "answer_accuracy")
        for label in labels
    ]
    grounded_rate = [
        metric_rate(top_k_data[label], "grounded_rate")
        for label in labels
    ]
    source_recall = [
        metric_rate(top_k_data[label], "source_recall")
        for label in labels
    ]
    latency_seconds = [
        top_k_data[label]["mean_model_latency_ms"] / 1000
        for label in labels
    ]
    token_counts = [
        top_k_data[label]["mean_total_tokens"]
        for label in labels
    ]

    figure, axes = plt.subplots(
        1,
        2,
        figsize=(12, 5.5),
    )

    axes[0].plot(
        top_k_values,
        answer_accuracy,
        marker="o",
        linewidth=2.2,
        label="Answer accuracy",
    )
    axes[0].plot(
        top_k_values,
        grounded_rate,
        marker="s",
        linewidth=2.2,
        label="Grounded rate",
    )
    axes[0].plot(
        top_k_values,
        source_recall,
        marker="^",
        linewidth=2.2,
        label="Source recall",
    )
    axes[0].set_title("Quality")
    axes[0].set_xlabel("top_k")
    axes[0].set_ylabel("Score (%)")
    axes[0].set_xticks(top_k_values)
    axes[0].set_ylim(70, 105)
    axes[0].grid(axis="y", alpha=0.25)
    axes[0].legend()

    axes[1].plot(
        top_k_values,
        latency_seconds,
        marker="o",
        linewidth=2.2,
        color="#8b5fbf",
        label="Mean latency (seconds)",
    )
    axes[1].set_title("Generation Cost")
    axes[1].set_xlabel("top_k")
    axes[1].set_ylabel(
        "Mean model latency (seconds)",
        color="#8b5fbf",
    )
    axes[1].tick_params(
        axis="y",
        labelcolor="#8b5fbf",
    )
    axes[1].set_xticks(top_k_values)
    axes[1].grid(axis="y", alpha=0.25)

    token_axis = axes[1].twinx()
    token_axis.plot(
        top_k_values,
        token_counts,
        marker="s",
        linestyle="--",
        linewidth=2.2,
        color="#d17a22",
        label="Mean tokens",
    )
    token_axis.set_ylabel(
        "Mean total tokens",
        color="#d17a22",
    )
    token_axis.tick_params(
        axis="y",
        labelcolor="#d17a22",
    )

    handles_one, labels_one = axes[1].get_legend_handles_labels()
    handles_two, labels_two = (
        token_axis.get_legend_handles_labels()
    )
    axes[1].legend(
        handles_one + handles_two,
        labels_one + labels_two,
        loc="upper left",
    )

    figure.suptitle(
        "Engineered RAG top_k Quality-Cost Trade-off",
        fontsize=14,
    )

    finish_plot(
        OUTPUT_DIR / "04_rag_top_k_tradeoff.png"
    )


def main() -> None:
    """Create all report plots."""

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    benchmark = load_json(
        RAW_DIR / "nplus1_summary.json"
    )
    rag = load_json(
        RAW_DIR / "rag_evaluation_summary.json"
    )

    summaries = benchmark["summaries"]
    rag_summary = rag["summary"]

    plot_request_latency(summaries)
    plot_sql_statements(summaries)
    plot_rag_variants(
        rag_summary["variant_comparison_at_k3"]
    )
    plot_top_k_tradeoff(
        rag_summary["engineered_rag_top_k_sweep"]
    )

    print("Report plots created: 4")


if __name__ == "__main__":
    main()