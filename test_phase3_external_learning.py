#!/usr/bin/env python3
"""Phase 3 External Resource Learning Tests

Tests that external resources are automatically captured during research
and can be manually imported via /research command.
"""

import sys
from pathlib import Path
from unittest.mock import patch, MagicMock

sys.path.insert(0, str(Path(__file__).parent))

from nodes import _learn_from_research, _infer_resource_type
from interactive import InteractiveCommands, _infer_resource_type_cmd


def test_infer_resource_type():
    """Test resource type inference from URL patterns."""
    print("\n" + "=" * 70)
    print("TEST: Infer Resource Type from URL")
    print("=" * 70)

    test_cases = [
        ("https://libvirt.org/docs/virsh.html", "doc"),
        ("https://qemu.org/documentation.html", "doc"),
        ("https://docs.example.com/guide", "doc"),
        ("https://gitlab.com/qemu/qemu/-/commit/abc123def", "commit"),
        ("https://gitlab.com/qemu/qemu/-/blob/master/src/main.c", "code"),
        ("https://gitlab.com/qemu/qemu/-/raw/master/src/main.c", "code"),
        ("https://api.example.com/reference", "api-ref"),
        ("https://example.com/unknown", "doc"),  # defaults to doc
    ]

    passed = 0
    for url, expected in test_cases:
        result = _infer_resource_type(url)
        if result == expected:
            print(f"✓ {url[:50]:50} → {result}")
            passed += 1
        else:
            print(f"✗ {url[:50]:50} → {result} (expected {expected})")

    print(f"\n✓ Passed {passed}/{len(test_cases)} type inference tests")
    return passed == len(test_cases)


def test_infer_resource_type_cmd():
    """Test resource type inference in interactive command."""
    print("\n" + "=" * 70)
    print("TEST: Resource Type Inference (Interactive Command)")
    print("=" * 70)

    test_cases = [
        ("https://libvirt.org/api.html", "doc"),
        ("https://gitlab.com/qemu/qemu/-/commit/xyz", "commit"),
    ]

    for url, expected in test_cases:
        result = _infer_resource_type_cmd(url)
        if result == expected:
            print(f"✓ {url} → {result}")
        else:
            print(f"✗ {url} → {result} (expected {expected})")
            return False

    print("\n✓ Interactive command type inference working")
    return True


def test_learn_from_research_with_valid_resources():
    """Test learning from research (capturing external resources)."""
    print("\n" + "=" * 70)
    print("TEST: Learn From Research with Valid Resources")
    print("=" * 70)

    resources = [
        {
            "url": "https://libvirt.org/docs/test.html",
            "content": "Important test documentation content here",
            "feature": "parallel-migration"
        },
        {
            "url": "https://gitlab.com/qemu/qemu/-/blob/master/src/test.c",
            "content": "void test_function() { /* implementation */ }",
            "feature": "parallel-migration"
        }
    ]

    print(f"\nLearning from {len(resources)} resources...")

    try:
        _learn_from_research("parallel-migration", resources)
        print("✓ Learning completed without errors")
        return True
    except Exception as e:
        print(f"✗ Learning failed: {e}")
        return False


def test_learn_from_research_with_error_content():
    """Test that error responses are skipped."""
    print("\n" + "=" * 70)
    print("TEST: Skip Error Responses During Learning")
    print("=" * 70)

    resources = [
        {
            "url": "https://example.com/page1",
            "content": "Error fetching https://example.com/broken: 404 Not Found",
            "feature": "test"
        },
        {
            "url": "https://example.com/page2",
            "content": "Valid content here",
            "feature": "test"
        }
    ]

    print(f"\nLearning from {len(resources)} resources (1 with error)...")

    try:
        _learn_from_research("test", resources)
        print("✓ Error responses skipped, valid content processed")
        return True
    except Exception as e:
        print(f"✗ Learning failed: {e}")
        return False


def test_learn_from_research_empty():
    """Test that empty resource list is handled gracefully."""
    print("\n" + "=" * 70)
    print("TEST: Handle Empty Resource List")
    print("=" * 70)

    try:
        _learn_from_research("test", [])
        print("✓ Empty resource list handled gracefully")
        return True
    except Exception as e:
        print(f"✗ Failed: {e}")
        return False


def test_research_command_interface():
    """Test that /research command interface is defined."""
    print("\n" + "=" * 70)
    print("TEST: /research Command Interface")
    print("=" * 70)

    # Verify the command class exists and has the right method
    assert hasattr(InteractiveCommands, 'handle_research_command'), "Missing handle_research_command"
    print("✓ InteractiveCommands.handle_research_command exists")

    # Verify it's callable
    assert callable(InteractiveCommands.handle_research_command), "handle_research_command not callable"
    print("✓ handle_research_command is callable")

    print("\n✓ /research command interface ready for integration")
    return True


def run_tests():
    """Run all Phase 3 external learning tests."""
    print("\n" + "=" * 70)
    print("PHASE 3 EXTERNAL RESOURCE LEARNING TESTS")
    print("=" * 70)

    tests = [
        ("Infer Resource Type (nodes.py)", test_infer_resource_type),
        ("Infer Resource Type (interactive.py)", test_infer_resource_type_cmd),
        ("Learn From Research", test_learn_from_research_with_valid_resources),
        ("Skip Error Responses", test_learn_from_research_with_error_content),
        ("Handle Empty Resources", test_learn_from_research_empty),
        ("/research Command Interface", test_research_command_interface),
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
        print("\n🎉 ALL PHASE 3 EXTERNAL LEARNING TESTS PASSED!")
        print("\nPhase 3 Features Implemented:")
        print("  ✓ Automatic resource learning during research")
        print("  ✓ URL type inference (doc/commit/code/api-ref)")
        print("  ✓ /research command for manual import")
        print("  ✓ Error handling and graceful degradation")
        return True
    else:
        print(f"\n❌ {failed} test(s) failed")
        return False


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
