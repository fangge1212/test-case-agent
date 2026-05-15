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
    learn_from_test_cases,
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
    # Phase 2: Interactive feedback
    interactive_mode: bool
    current_round: int
    feedback_rounds: list[dict]
    human_approved: bool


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


def build_graph(feedback_path: str = "", interactive: bool = False):
    """Build the test case generation graph.
    Args:
        feedback_path: Path to feedback file (.md or .txt) for batch feedback mode
        interactive: If True, enable interactive feedback mode
    """
    from nodes import collect_human_feedback, route_after_feedback as route_interactive

    workflow = StateGraph(AgentState)

    workflow.add_node("load_experience", load_experience)
    workflow.add_node("research_feature", research_feature)
    workflow.add_node("analyze_test_surface", analyze_test_surface)
    workflow.add_node("generate_test_cases", generate_test_cases)
    workflow.add_node("auto_review", auto_review)
    workflow.add_node("save_output", save_output)
    workflow.add_node("load_feedback", load_feedback)
    workflow.add_node("collect_human_feedback", collect_human_feedback)
    workflow.add_node("learn_from_test_cases", learn_from_test_cases)

    if feedback_path:
        # Batch mode: file-based feedback
        workflow.add_edge(START, "load_feedback")
        workflow.add_edge("load_feedback", "generate_test_cases")
        workflow.add_edge("generate_test_cases", "save_output")
        workflow.add_edge("save_output", END)

    elif interactive:
        # Interactive mode: human-in-the-loop feedback
        workflow.add_edge(START, "load_experience")
        workflow.add_edge("load_experience", "research_feature")
        workflow.add_edge("research_feature", "analyze_test_surface")
        workflow.add_edge("analyze_test_surface", "generate_test_cases")
        workflow.add_edge("generate_test_cases", "collect_human_feedback")
        workflow.add_conditional_edges(
            "collect_human_feedback",
            route_interactive,
            {
                "generate_test_cases": "generate_test_cases",
                "save_output": "save_output",
            },
        )
        workflow.add_edge("save_output", "learn_from_test_cases")
        workflow.add_edge("learn_from_test_cases", END)

    else:
        # Auto mode: auto-review without human feedback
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
        workflow.add_edge("save_output", "learn_from_test_cases")
        workflow.add_edge("learn_from_test_cases", END)

    return workflow.compile()
