from typing import Literal

from .state import AgentState


def router_logic(
    state: AgentState,
) -> Literal["planner", "reviewer", "end"]:
    """Choose the next workflow step."""

    if state.get("completed", False):
        return "end"

    if state.get("hit_ceiling", False):
        return "end"

    if not state.get("planner_proposal"):
        return "planner"

    if state.get("validation_error"):
        return "planner"

    reviewer_feedback = state.get("reviewer_feedback", {})

    if reviewer_feedback.get("approved") is False:
        return "planner"

    return "reviewer"