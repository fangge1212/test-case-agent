"""Test Case Design Agent — generates comprehensive test plans for libvirt features.

Usage:
    python main.py --feature "parallel-migration"
    python main.py --feature "parallel-migration" --feedback feedback.md
"""

import argparse

from config import setup_env
from graph import build_graph


def run(feature: str, feedback_path: str = "", interactive: bool = False):
    setup_env()
    print(f"\n{'='*60}")
    print(f"Test Case Design Agent — {feature}")
    print(f"{'='*60}\n")

    if feedback_path:
        mode = "Feedback (file-based)"
    elif interactive:
        mode = "Interactive (human-in-the-loop)"
    else:
        mode = "Auto (generate + auto-review)"

    print(f"Mode: {mode}\n")

    # Phase 4: Pre-run command loop for knowledge management
    if interactive:
        from interactive import InteractiveCommands
        print("Commands: /teach (add knowledge), /research (fetch & learn), /start (begin)\n")
        while True:
            cmd = input("> ").strip()
            if cmd == "/teach":
                InteractiveCommands.handle_teach_command(feature)
            elif cmd == "/research":
                InteractiveCommands.handle_research_command(feature)
            elif cmd == "/start":
                break
            elif cmd == "/help":
                print("  /teach    - Add your knowledge to the agent")
                print("  /research - Fetch and learn from an external URL")
                print("  /start    - Begin test case generation")
                print("  /help     - Show this help")
            else:
                print("Unknown command. Type /help for options.")
            print()

    graph = build_graph(feedback_path=feedback_path, interactive=interactive)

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
        # Phase 2: Interactive feedback
        "interactive_mode": interactive,
        "current_round": 0,
        "feedback_rounds": [],
        "human_approved": False,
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
    parser.add_argument(
        "--interactive", "-i",
        action="store_true",
        help="Enable interactive feedback mode (pause after generation to collect feedback)",
    )
    args = parser.parse_args()

    run(args.feature, args.feedback, args.interactive)
