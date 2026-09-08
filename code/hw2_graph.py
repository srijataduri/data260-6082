import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]

if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from agent_graph.workflow import build_workflow
from src.model_client import ModelClient


def create_initial_state(args: argparse.Namespace) -> dict[str, Any]:
    """Create the initial information passed into LangGraph."""

    return {
        "title": args.title,
        "content": args.content,
        "email": args.email,
        "strict": args.strict,
        "task": "Summarize and classify a municipal transit incident.",
        "llm": ModelClient(model="qwen3:8b"),
        "planner_proposal": {},
        "reviewer_feedback": {},
        "validation_error": "",
        "final_output": {},
        "turn_count": 0,
        "max_turns": args.max_turns,
        "completed": False,
        "hit_ceiling": False,
        "total_latency_ms": 0.0,
        "trace": [],
    }


def run_workflow(args: argparse.Namespace) -> dict[str, Any]:
    """Stream the graph and return its final state."""

    graph = build_workflow()
    final_state = create_initial_state(args)

    print("\nLANGGRAPH STREAM")
    print("=" * 60)

    for step_number, state in enumerate(
        graph.stream(
            final_state,
            config={"recursion_limit": args.max_turns * 3 + 5},
            stream_mode="values",
        ),
        start=1,
    ):
        final_state = state
        latest_trace = (state.get("trace") or ["Initial state"])[-1]
        print(f"Step {step_number}: {latest_trace}")

    return final_state


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the HW2 Planner-to-Reviewer LangGraph workflow."
    )
    parser.add_argument(
        "--title",
        default="Route 22 Downtown Service Delay",
    )
    parser.add_argument(
        "--content",
        default=(
            "Route 22 buses are delayed by road construction near downtown. "
            "Passengers should expect an additional twenty minutes of travel."
        ),
    )
    parser.add_argument(
        "--email",
        default="srija.taduri@sjsu.edu",
    )
    parser.add_argument(
        "--max-turns",
        type=int,
        default=10,
    )
    parser.add_argument(
        "--strict",
        action="store_true",
    )
    args = parser.parse_args()

    final_state = run_workflow(args)

    result = {
        "completed": final_state.get("completed", False),
        "hit_ceiling": final_state.get("hit_ceiling", False),
        "turn_count": final_state.get("turn_count", 0),
        "final_output": final_state.get("final_output", {}),
        "reviewer_feedback": final_state.get("reviewer_feedback", {}),
        "validation_error": final_state.get("validation_error", ""),
        "total_latency_ms": final_state.get("total_latency_ms", 0.0),
        "trace": final_state.get("trace", []),
    }

    print("\nFINAL RESULT")
    print("=" * 60)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()