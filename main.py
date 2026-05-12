"""Test Case Design Agent — generates comprehensive test plans for libvirt features.

Usage:
    python main.py --feature "parallel-migration"
    python main.py --feature "parallel-migration" --feedback feedback.md
"""

import argparse

from config import setup_env
from graph import build_graph


def run(feature: str, feedback_path: str = ""):
    setup_env()
    print(f"\n{'='*60}")
    print(f"Test Case Design Agent — {feature}")
    print(f"{'='*60}\n")

    if feedback_path:
        print(f"Mode: Feedback (loading from {feedback_path}, regenerating test cases)\n")
    else:
        print("Mode: Generate (research + analyze + generate)\n")

    graph = build_graph(feedback_path=feedback_path)

    initial_state = {
        "feature_name": feature,
        "user_experience": "",
        "human_feedback": "",
        "feedback_path": feedback_path,
        "research_notes": "",
        "test_surface": {},
        "test_cases": [],
        "review_notes": "",
        "iteration": 0,
    }

    for chunk in graph.stream(initial_state):
        for node, update in chunk.items():
            print(f"[{node}]")
            msgs = update.get("messages", [])
            for m in msgs:
                content = getattr(m, "content", str(m))
                if content:
                    print(f"  {content[:300]}")
            print()

    print(f"{'='*60}")
    print("Done. Check output/ for the generated test plan.")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Test Case Design Agent for libvirt features")
    parser.add_argument(
        "--feature", "-f",
        required=True,
        help="Feature name to design test cases for (e.g. 'parallel-migration')",
    )
    parser.add_argument(
        "--feedback",
        default="",
        help="Path to feedback file (.md or .txt) with human review comments",
    )
    args = parser.parse_args()

    run(args.feature, args.feedback)
