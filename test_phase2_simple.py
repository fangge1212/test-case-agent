#!/usr/bin/env python3
"""Simple test for Phase 2 Interactive Feedback functionality."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from interactive import FeedbackCollector
from graph import build_graph, AgentState


def test_feedback_collector_display():
    """Test that FeedbackCollector can display test cases."""
    print("\n" + "=" * 70)
    print("TEST 1: FeedbackCollector Display")
    print("=" * 70)

    collector = FeedbackCollector()

    # Create sample test cases
    test_cases = [
        {
            "id": "TC-PM-001",
            "category": "Functional",
            "priority": "P0",
            "title": "Verify parallel migration works",
            "description": "Basic parallel migration test",
        },
        {
            "id": "TC-PM-002",
            "category": "Boundary",
            "priority": "P1",
            "title": "Test max connections limit",
            "description": "Test with maximum parallel connections",
        },
        {
            "id": "TC-PM-003",
            "category": "Error",
            "priority": "P0",
            "title": "Handle connection failures",
            "description": "Test error handling during migration",
        },
    ]

    print("\nDisplaying test cases:")
    collector.display_test_cases(test_cases, start_idx=0)

    print("✓ Test cases displayed successfully")
    return True


def test_feedback_formatting():
    """Test that feedback is formatted correctly for prompt injection."""
    print("\n" + "=" * 70)
    print("TEST 2: Feedback Formatting")
    print("=" * 70)

    collector = FeedbackCollector()

    feedback_items = [
        {
            "test_case_id": "TC-PM-001",
            "test_case_number": 1,
            "issue": "Missing verification that connections are established in parallel",
        },
        {
            "test_case_id": "TC-PM-002",
            "test_case_number": 2,
            "issue": "Should test what happens at exactly max+1 connections",
        },
    ]

    prompt_text = collector.get_feedback_prompt(feedback_items)

    print("\nFormatted feedback for prompt:")
    print(prompt_text)

    assert "TC-PM-001" in prompt_text
    assert "TC-PM-002" in prompt_text
    assert "parallel" in prompt_text.lower()

    print("\n✓ Feedback formatted correctly")
    return True


def test_agent_state_fields():
    """Test that AgentState includes Phase 2 fields."""
    print("\n" + "=" * 70)
    print("TEST 3: AgentState Phase 2 Fields")
    print("=" * 70)

    from typing import get_type_hints

    hints = get_type_hints(AgentState)

    required_phase2_fields = [
        "interactive_mode",
        "current_round",
        "feedback_rounds",
        "human_approved",
    ]

    print("\nPhase 2 fields in AgentState:")
    for field in required_phase2_fields:
        if field in hints:
            print(f"  ✓ {field}: {hints[field]}")
        else:
            print(f"  ✗ {field}: MISSING")
            return False

    print("\n✓ All Phase 2 fields present in AgentState")
    return True


def test_graph_modes():
    """Test that graph can be built in different modes."""
    print("\n" + "=" * 70)
    print("TEST 4: Graph Build Modes")
    print("=" * 70)

    try:
        print("\nBuilding auto mode graph...")
        graph_auto = build_graph(feedback_path="", interactive=False)
        print("  ✓ Auto mode graph built")

        print("\nBuilding interactive mode graph...")
        graph_interactive = build_graph(feedback_path="", interactive=True)
        print("  ✓ Interactive mode graph built")

        print("\nBuilding batch mode graph...")
        graph_batch = build_graph(feedback_path="dummy.txt", interactive=False)
        print("  ✓ Batch mode graph built")

        print("\n✓ All three modes build successfully")
        return True

    except Exception as e:
        print(f"\n✗ Graph build failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_tests():
    """Run all Phase 2 simple tests."""
    print("\n" + "=" * 70)
    print("PHASE 2 SIMPLE TESTS")
    print("=" * 70)

    tests = [
        ("FeedbackCollector Display", test_feedback_collector_display),
        ("Feedback Formatting", test_feedback_formatting),
        ("AgentState Fields", test_agent_state_fields),
        ("Graph Build Modes", test_graph_modes),
    ]

    passed = 0
    failed = 0

    for name, test_func in tests:
        try:
            if test_func():
                passed += 1
            else:
                failed += 1
        except Exception as e:
            print(f"\n✗ {name} FAILED: {e}")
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
        print("\n🎉 ALL PHASE 2 TESTS PASSED!")
        return True
    else:
        print(f"\n❌ {failed} test(s) failed")
        return False


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
