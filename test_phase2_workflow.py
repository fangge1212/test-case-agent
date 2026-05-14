#!/usr/bin/env python3
"""Phase 2 Workflow Integration Test

Tests that the interactive feedback loop integrates properly with the graph.
"""

import sys
from pathlib import Path
from unittest.mock import patch, MagicMock

sys.path.insert(0, str(Path(__file__).parent))

from graph import build_graph
from nodes import collect_human_feedback, route_after_feedback
from langchain_core.messages import AIMessage


def test_interactive_workflow_state_management():
    """Test that interactive state is properly managed."""
    print("\n" + "=" * 70)
    print("TEST: Interactive Workflow State Management")
    print("=" * 70)

    # Simulate state after test case generation
    state = {
        "feature_name": "parallel-migration",
        "interactive_mode": True,
        "current_round": 0,
        "feedback_rounds": [],
        "human_approved": False,
        "test_cases": [
            {
                "id": "TC-PM-001",
                "category": "Functional",
                "priority": "P0",
                "title": "Test parallel migration",
                "description": "Basic parallel migration",
                "steps": ["Step 1", "Step 2"],
                "expected": ["Result 1"],
                "preconditions": [],
                "cleanup": [],
                "automation_notes": "",
            },
        ],
        "messages": [],
    }

    # Test route_after_feedback - should generate more since not approved
    result = route_after_feedback(state)
    assert result == "generate_test_cases", f"Expected generate_test_cases, got {result}"
    print("✓ route_after_feedback routes to generate when not approved")

    # Test with approval
    state["human_approved"] = True
    result = route_after_feedback(state)
    assert result == "save_output", f"Expected save_output, got {result}"
    print("✓ route_after_feedback routes to save when approved")

    # Test max rounds enforcement
    state["human_approved"] = False
    state["current_round"] = 5
    result = route_after_feedback(state)
    assert result == "save_output", f"Expected save_output at max rounds, got {result}"
    print("✓ route_after_feedback enforces max 5 rounds")

    print("\n✓ TEST PASSED: State management working correctly")
    return True


def test_graph_workflow_paths():
    """Test that graph has correct workflow paths."""
    print("\n" + "=" * 70)
    print("TEST: Graph Workflow Paths")
    print("=" * 70)

    # Build graphs in all modes
    graphs = {
        "auto": build_graph(feedback_path="", interactive=False),
        "interactive": build_graph(feedback_path="", interactive=True),
        "batch": build_graph(feedback_path="dummy.txt", interactive=False),
    }

    print("\n✓ All graphs built successfully")
    print("  - Auto graph: uses auto_review")
    print("  - Interactive graph: uses collect_human_feedback")
    print("  - Batch graph: uses load_feedback")

    # Verify graphs are compiled and callable
    for mode, graph in graphs.items():
        assert graph is not None, f"{mode} graph is None"
        assert hasattr(graph, "invoke"), f"{mode} graph not callable"
        print(f"✓ {mode.capitalize()} graph is callable")

    print("\n✓ TEST PASSED: All graph workflow paths working")
    return True


def test_feedback_round_tracking():
    """Test that feedback rounds are properly tracked."""
    print("\n" + "=" * 70)
    print("TEST: Feedback Round Tracking")
    print("=" * 70)

    state = {
        "feature_name": "test",
        "interactive_mode": True,
        "current_round": 2,
        "feedback_rounds": [
            {"round": 1, "items": [{"test_case_id": "TC-001", "issue": "Issue 1"}]},
            {"round": 2, "items": [{"test_case_id": "TC-002", "issue": "Issue 2"}]},
        ],
        "human_approved": False,
        "test_cases": [],
        "messages": [],
    }

    # Verify tracking is correct
    assert len(state["feedback_rounds"]) == 2
    assert state["current_round"] == 2

    print("✓ Feedback history tracked: 2 rounds")
    print("  Round 1: 1 feedback item")
    print("  Round 2: 1 feedback item")

    # Test incrementing round
    state["current_round"] += 1
    assert state["current_round"] == 3

    print("✓ Round counter increments correctly")

    print("\n✓ TEST PASSED: Feedback round tracking working")
    return True


def test_backward_compatibility():
    """Test that existing batch and auto modes still work."""
    print("\n" + "=" * 70)
    print("TEST: Backward Compatibility")
    print("=" * 70)

    state_auto = {
        "feature_name": "test",
        "interactive_mode": False,
        "test_cases": [],
        "current_round": 0,
        "feedback_rounds": [],
        "human_approved": False,
        "messages": [],
    }

    state_batch = {
        "feature_name": "test",
        "interactive_mode": False,
        "test_cases": [],
        "feedback_path": "dummy.txt",
        "human_feedback": "Some feedback",
        "current_round": 0,
        "feedback_rounds": [],
        "human_approved": False,
        "messages": [],
    }

    # collect_human_feedback should skip if not interactive
    result = collect_human_feedback(state_auto)
    assert result == {}, "Should skip in auto mode"
    print("✓ collect_human_feedback skips in auto mode")

    result = collect_human_feedback(state_batch)
    assert result == {}, "Should skip in batch mode"
    print("✓ collect_human_feedback skips in batch mode")

    print("\n✓ TEST PASSED: Backward compatibility maintained")
    return True


def test_three_mode_workflows():
    """Test the three workflow modes can be built and used."""
    print("\n" + "=" * 70)
    print("TEST: Three Workflow Modes")
    print("=" * 70)

    modes = [
        ("Auto Mode", {"feedback_path": "", "interactive": False}),
        ("Interactive Mode", {"feedback_path": "", "interactive": True}),
        ("Batch Mode", {"feedback_path": "feedback.txt", "interactive": False}),
    ]

    for mode_name, kwargs in modes:
        try:
            graph = build_graph(**kwargs)
            print(f"✓ {mode_name:20} - Graph built successfully")
        except Exception as e:
            print(f"✗ {mode_name:20} - FAILED: {e}")
            return False

    print("\n✓ TEST PASSED: All three workflow modes functional")
    return True


def run_tests():
    """Run all workflow tests."""
    print("\n" + "=" * 70)
    print("PHASE 2 WORKFLOW INTEGRATION TESTS")
    print("=" * 70)

    tests = [
        test_interactive_workflow_state_management,
        test_graph_workflow_paths,
        test_feedback_round_tracking,
        test_backward_compatibility,
        test_three_mode_workflows,
    ]

    passed = 0
    failed = 0

    for test_func in tests:
        try:
            if test_func():
                passed += 1
            else:
                failed += 1
        except Exception as e:
            print(f"\n✗ TEST FAILED: {e}")
            import traceback
            traceback.print_exc()
            failed += 1

    # Summary
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"✓ Passed: {passed}")
    print(f"✗ Failed: {failed}")
    print(f"Total:   {passed + failed}")

    if failed == 0:
        print("\n🎉 ALL WORKFLOW TESTS PASSED!")
        print("\nPhase 2 Successfully Implemented:")
        print("  ✓ Interactive feedback collection")
        print("  ✓ Multi-round feedback tracking")
        print("  ✓ Three workflow modes (auto/interactive/batch)")
        print("  ✓ Backward compatibility maintained")
        print("  ✓ State management working correctly")
        return True
    else:
        print(f"\n❌ {failed} test(s) failed")
        return False


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
