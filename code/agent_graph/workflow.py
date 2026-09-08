from langgraph.graph import END, START, StateGraph

from .nodes import planner_node, reviewer_node, supervisor_node
from .router import router_logic
from .state import AgentState


def build_workflow():
    """Build and compile the Planner-to-Reviewer workflow."""

    workflow = StateGraph(AgentState)

    workflow.add_node("supervisor", supervisor_node)
    workflow.add_node("planner", planner_node)
    workflow.add_node("reviewer", reviewer_node)

    workflow.add_edge(START, "supervisor")

    workflow.add_conditional_edges(
        "supervisor",
        router_logic,
        {
            "planner": "planner",
            "reviewer": "reviewer",
            "end": END,
        },
    )

    workflow.add_edge("planner", "supervisor")
    workflow.add_edge("reviewer", "supervisor")

    return workflow.compile()