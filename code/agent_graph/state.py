from typing import Any, TypedDict

class AgentState(TypedDict, total=False):
    """Information shared by the LangGraph nodes."""

    title: str
    content: str
    email: str
    strict: bool
    task: str
    llm: Any

    planner_proposal: dict[str, Any]
    reviewer_feedback: dict[str, Any]
    validation_error: str
    final_output: dict[str, Any]

    turn_count: int
    max_turns: int
    completed: bool
    hit_ceiling: bool
    total_latency_ms: float
    trace: list[str]