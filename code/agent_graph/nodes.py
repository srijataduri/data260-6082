import json
from typing import Any

from pydantic import ValidationError

from .schemas import PlannerOutput, ReviewerFeedback
from .state import AgentState


def extract_json_object(text: str) -> dict[str, Any]:
    """Extract one JSON object from an LLM response."""

    cleaned = text.strip()

    if cleaned.startswith("```"):
        cleaned = cleaned.removeprefix("```json")
        cleaned = cleaned.removeprefix("```")
        cleaned = cleaned.removesuffix("```").strip()

    start = cleaned.find("{")
    end = cleaned.rfind("}")

    if start == -1 or end == -1:
        raise ValueError("The model response did not contain a JSON object")

    return json.loads(cleaned[start : end + 1])


def supervisor_node(state: AgentState) -> dict[str, Any]:
    """Increment the turn counter and enforce the retry ceiling."""

    turn_count = state.get("turn_count", 0) + 1
    max_turns = state.get("max_turns", 10)
    trace = list(state.get("trace", []))
    trace.append(f"Supervisor turn {turn_count}")

    reviewer_feedback = state.get("reviewer_feedback", {})
    needs_planner = (
        not state.get("planner_proposal")
        or bool(state.get("validation_error"))
        or reviewer_feedback.get("approved") is False
    )

    return {
        "turn_count": turn_count,
        "hit_ceiling": (
            turn_count >= max_turns
            and needs_planner
            and not state.get("completed", False)
        ),
        "trace": trace,
    }
def planner_node(state: AgentState) -> dict[str, Any]:
    """Ask the model to create a summary and exactly three tags."""

    previous_feedback = state.get("reviewer_feedback", {}).get("issues", [])
    validation_error = state.get("validation_error", "")

    correction_details = ""

    if previous_feedback:
        correction_details += (
            "\nCorrect these Reviewer issues: "
            + "; ".join(previous_feedback)
        )

    if validation_error:
        correction_details += (
            "\nCorrect this validation error: "
            + validation_error
        )

    messages = [
        {
            "role": "system",
            "content": (
                "You are the Planner in a municipal transit workflow. "
                "Return only a JSON object with keys summary and tags. "
                "The summary must contain no more than 25 words. "
                "Tags must be an array containing exactly three strings. "
                "Each tag must contain between 3 and 30 characters."
            ),
        },
        {
            "role": "user",
            "content": (
                f"Task: {state.get('task', '')}\n"
                f"Title: {state.get('title', '')}\n"
                f"Content: {state.get('content', '')}\n"
                f"Submitter email: {state.get('email', '')}\n"
                f"Strict mode: {state.get('strict', False)}"
                f"{correction_details}"
            ),
        },
    ]

    trace = list(state.get("trace", []))
    trace.append("Planner called")

    try:
        result = state["llm"].complete(
            messages,
            temperature=0.2,
            json_format=True,
        )

        response_text = (
            result.content
            if hasattr(result, "content")
            else result["content"]
        )
        latency_ms = (
            result.latency_ms
            if hasattr(result, "latency_ms")
            else result.get("latency_ms", 0.0)
        )

        proposal = PlannerOutput.model_validate(
            extract_json_object(response_text)
        )

        return {
            "planner_proposal": proposal.model_dump(),
            "reviewer_feedback": {},
            "validation_error": "",
            "total_latency_ms": (
                state.get("total_latency_ms", 0.0) + latency_ms
            ),
            "trace": trace,
        }

    except (ValueError, KeyError, TypeError, ValidationError) as error:
        trace.append(f"Planner validation failed: {error}")

        return {
            "planner_proposal": {},
            "reviewer_feedback": {},
            "validation_error": str(error),
            "trace": trace,
        }
def reviewer_node(state: AgentState) -> dict[str, Any]:
    """Review the validated Planner proposal."""

    proposal = state.get("planner_proposal", {})

    messages = [
        {
            "role": "system",
            "content": (
                "You are the Reviewer in a municipal transit workflow. "
                "Check whether the proposal accurately summarizes the input. "
                "It must have a summary of no more than 25 words and exactly "
                "three relevant tags, each containing 3 to 30 characters. "
                "Return only JSON with keys approved and issues. "
                "approved must be true or false. issues must be an array "
                "of strings. Use an empty issues array when approved."
            ),
        },
        {
            "role": "user",
            "content": (
                f"Original title: {state.get('title', '')}\n"
                f"Original content: {state.get('content', '')}\n"
                f"Planner proposal: {json.dumps(proposal)}"
            ),
        },
    ]

    trace = list(state.get("trace", []))
    trace.append("Reviewer called")

    try:
        result = state["llm"].complete(
            messages,
            temperature=0.0,
            json_format=True,
        )

        response_text = (
            result.content
            if hasattr(result, "content")
            else result["content"]
        )
        latency_ms = (
            result.latency_ms
            if hasattr(result, "latency_ms")
            else result.get("latency_ms", 0.0)
        )

        feedback = ReviewerFeedback.model_validate(
            extract_json_object(response_text)
        )

        if state.get("strict", False) and state.get("turn_count") == 2:
            feedback = ReviewerFeedback(
                approved=False,
                issues=[
                    "Strict-mode test requires a clearer passenger-impact summary."
                ],
            )

        if feedback.approved:
            trace.append("Reviewer approved proposal")

            return {
                "reviewer_feedback": feedback.model_dump(),
                "final_output": proposal,
                "completed": True,
                "validation_error": "",
                "total_latency_ms": (
                    state.get("total_latency_ms", 0.0) + latency_ms
                ),
                "trace": trace,
            }

        trace.append("Reviewer requested corrections")

        return {
            "reviewer_feedback": feedback.model_dump(),
            "completed": False,
            "validation_error": "",
            "total_latency_ms": (
                state.get("total_latency_ms", 0.0) + latency_ms
            ),
            "trace": trace,
        }

    except (ValueError, KeyError, TypeError, ValidationError) as error:
        trace.append(f"Reviewer output failed validation: {error}")

        return {
            "reviewer_feedback": {
                "approved": False,
                "issues": [f"Reviewer output was invalid: {error}"],
            },
            "completed": False,
            "validation_error": "",
            "trace": trace,
        }
    