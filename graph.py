from typing import Annotated, TypedDict

from langchain_core.messages import AIMessage, BaseMessage
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages

from nodes import (
    load_experience,
    load_feedback,
    research_feature,
    analyze_test_surface,
    generate_test_cases,
    auto_review,
    route_after_review,
)
from tools import save_test_plan


class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    feature_name: str
    user_experience: str
    human_feedback: str
    feedback_path: str
    research_notes: str
    test_surface: dict
    test_cases: list[dict]
    review_notes: str
    iteration: int


def save_output(state):
    """Save generated test cases to output/ using the save_test_plan tool."""
    import json
    cases = state.get("test_cases", [])
    feature = state["feature_name"]
    summary = f"Test plan for {feature} — {len(cases)} test cases across multiple categories."
    result = save_test_plan.invoke({
        "feature_name": feature,
        "test_cases_json": json.dumps(cases),
        "summary": summary,
    })
    return {"messages": [AIMessage(content=str(result))]}


def build_graph(feedback_path: str = ""):
    """Build the test case generation graph.
    Args:
        feedback_path: Path to feedback file (.md or .txt). If set, load and skip to generation.
    """
    workflow = StateGraph(AgentState)

    workflow.add_node("load_experience", load_experience)
    workflow.add_node("research_feature", research_feature)
    workflow.add_node("analyze_test_surface", analyze_test_surface)
    workflow.add_node("generate_test_cases", generate_test_cases)
    workflow.add_node("auto_review", auto_review)
    workflow.add_node("save_output", save_output)
    workflow.add_node("load_feedback", load_feedback)

    if feedback_path:
        workflow.add_edge(START, "load_feedback")
        workflow.add_edge("load_feedback", "generate_test_cases")
        workflow.add_edge("generate_test_cases", "save_output")
        workflow.add_edge("save_output", END)
    else:
        workflow.add_edge(START, "load_experience")
        workflow.add_edge("load_experience", "research_feature")
        workflow.add_edge("research_feature", "analyze_test_surface")
        workflow.add_edge("analyze_test_surface", "generate_test_cases")
        workflow.add_edge("generate_test_cases", "auto_review")
        workflow.add_conditional_edges(
            "auto_review",
            route_after_review,
            {
                "generate_test_cases": "generate_test_cases",
                "save_output": "save_output",
            },
        )
        workflow.add_edge("save_output", END)

    return workflow.compile()
