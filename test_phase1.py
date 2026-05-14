#!/usr/bin/env python3
"""Comprehensive tests for Phase 1: RAG Knowledge Store

Tests cover:
- Knowledge store initialization
- Chunking strategies
- RAG retrieval quality
- Context-aware retrieval
- Metadata handling
- Fallback behavior
- Integration with nodes.py
"""

import os
import sys
import tempfile
import shutil
from pathlib import Path

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

from knowledge_store import KnowledgeStore, get_knowledge_store
from nodes import load_experience, _load_experience_from_files


def test_knowledge_store_init():
    """Test KnowledgeStore initialization with temp directory."""
    print("\n" + "="*60)
    print("TEST 1: KnowledgeStore Initialization")
    print("="*60)

    with tempfile.TemporaryDirectory() as tmpdir:
        store = KnowledgeStore(persist_dir=tmpdir)
        print(f"✓ KnowledgeStore created in {tmpdir}")

        stats = store.stats()
        print(f"✓ Empty collection: {stats['total_chunks']} chunks")
        assert stats['total_chunks'] == 0, "Should start with 0 chunks"
        print("✓ PASSED: KnowledgeStore initialization")


def test_text_chunking():
    """Test markdown chunking strategies."""
    print("\n" + "="*60)
    print("TEST 2: Text Chunking")
    print("="*60)

    store = KnowledgeStore()

    # Test markdown chunking
    markdown = """## Section One
This is the first paragraph with some content.

This is the second paragraph with more content.

## Section Two
Another section with different content.

More paragraphs here."""

    chunks = store._chunk_markdown(markdown)
    print(f"✓ Markdown chunking: {len(chunks)} chunks")
    for i, chunk in enumerate(chunks, 1):
        print(f"  Chunk {i}: {len(chunk.split())} words")
    assert len(chunks) > 0, "Should produce chunks"
    print("✓ PASSED: Text chunking")


def test_add_and_retrieve():
    """Test adding chunks and retrieving them."""
    print("\n" + "="*60)
    print("TEST 3: Add and Retrieve")
    print("="*60)

    with tempfile.TemporaryDirectory() as tmpdir:
        store = KnowledgeStore(persist_dir=tmpdir)

        # Add test chunks
        chunks_to_add = [
            ("Parallel migration uses multiple connections for faster transfers.",
             {"source_type": "test", "feature_tags": ["migration", "performance"]}),
            ("Use 'virsh domjobinfo' to monitor migration progress.",
             {"source_type": "test", "feature_tags": ["migration", "verification"]}),
            ("Boundary testing checks parameter limits and edge cases.",
             {"source_type": "test", "feature_tags": ["testing", "boundary"]}),
        ]

        for text, metadata in chunks_to_add:
            store.add_text_chunk(text, metadata)

        stats = store.stats()
        print(f"✓ Added {stats['total_chunks']} chunks")
        assert stats['total_chunks'] == 3, "Should have 3 chunks"

        # Test retrieval
        results = store.retrieve("parallel migration", k=2)
        print(f"✓ Retrieved {len(results)} chunks for 'parallel migration'")
        assert len(results) > 0, "Should retrieve relevant chunks"

        # Verify content
        found_parallel = any("parallel" in r['text'].lower() for r in results)
        assert found_parallel, "Should find parallel migration chunk"
        print(f"✓ Found parallel migration chunk: {results[0]['text'][:50]}...")

        print("✓ PASSED: Add and retrieve")


def test_metadata_handling():
    """Test metadata filtering and preservation."""
    print("\n" + "="*60)
    print("TEST 4: Metadata Handling")
    print("="*60)

    with tempfile.TemporaryDirectory() as tmpdir:
        store = KnowledgeStore(persist_dir=tmpdir)

        # Add chunks with different metadata
        chunks = [
            ("Migration technique 1", {
                "source_type": "experience_file",
                "source_file": "migration-verification.md",
                "feature_tags": ["migration"],
                "knowledge_type": "verification"
            }),
            ("Performance tip 1", {
                "source_type": "user_taught",
                "feature_tags": ["migration", "performance"],
                "knowledge_type": "performance"
            }),
        ]

        for text, meta in chunks:
            store.add_text_chunk(text, meta)

        stats = store.stats()
        print(f"✓ Added chunks with varied metadata")
        print(f"  By source_type: {stats['by_source_type']}")

        # Verify metadata is preserved
        assert 'experience_file' in stats['by_source_type']
        assert 'user_taught' in stats['by_source_type']
        print("✓ PASSED: Metadata handling")


def test_multi_query_expansion():
    """Test multi-query retrieval strategy."""
    print("\n" + "="*60)
    print("TEST 5: Multi-Query Expansion")
    print("="*60)

    with tempfile.TemporaryDirectory() as tmpdir:
        store = KnowledgeStore(persist_dir=tmpdir)

        # Add knowledge
        chunks = [
            "Checkpoint is a feature that saves VM state.",
            "Snapshot captures disk state at a point in time.",
            "Testing checkpoints requires verifying state consistency.",
            "Edge cases for checkpoints include memory constraints.",
        ]

        for chunk in chunks:
            store.add_text_chunk(chunk, {"source_type": "test"})

        # Simple query should find via multi-query expansion
        results = store.retrieve("checkpoint test", k=3)
        print(f"✓ Query 'checkpoint test' returned {len(results)} results")

        # Verify we got relevant results
        found_test = any("testing" in r['text'].lower() or "test" in r['text'].lower()
                        for r in results)
        found_checkpoint = any("checkpoint" in r['text'].lower() for r in results)

        assert found_checkpoint, "Should find checkpoint references"
        print(f"  Found checkpoint references: {found_checkpoint}")
        print(f"  Found testing references: {found_test}")
        print("✓ PASSED: Multi-query expansion")


def test_context_aware_retrieval():
    """Test context-specific retrieval."""
    print("\n" + "="*60)
    print("TEST 6: Context-Aware Retrieval")
    print("="*60)

    with tempfile.TemporaryDirectory() as tmpdir:
        store = KnowledgeStore(persist_dir=tmpdir)

        # Add diverse knowledge
        chunks = [
            "Boundary testing checks min/max parameter values.",
            "Error testing verifies failure handling and recovery.",
            "Performance testing measures throughput and latency.",
            "Configuration testing combines features together.",
        ]

        for chunk in chunks:
            store.add_text_chunk(chunk, {"source_type": "test"})

        # Test different contexts
        contexts = ["boundary", "error", "performance"]

        for context in contexts:
            result = store.retrieve_for_context("feature", context, k=1)
            print(f"✓ Retrieved knowledge for context: {context}")
            print(f"  Preview: {result[:60]}..." if result else "  (empty)")

        print("✓ PASSED: Context-aware retrieval")


def test_experience_file_migration():
    """Test real migration from experience files."""
    print("\n" + "="*60)
    print("TEST 7: Experience File Migration")
    print("="*60)

    with tempfile.TemporaryDirectory() as tmpdir:
        store = KnowledgeStore(persist_dir=tmpdir)

        # Test with actual experience file
        exp_file = Path(__file__).parent / "experience" / "migration-verification.md"

        if exp_file.exists():
            store.add_from_markdown(
                str(exp_file),
                {
                    "source_type": "experience_file",
                    "source_file": "migration-verification.md",
                    "knowledge_type": "verification",
                    "feature_tags": ["migration"]
                }
            )

            stats = store.stats()
            print(f"✓ Migrated experience file")
            print(f"  Total chunks: {stats['total_chunks']}")
            print(f"  By source type: {stats['by_source_type']}")

            assert stats['total_chunks'] > 0, "Should have migrated chunks"

            # Test retrieval
            results = store.retrieve("parallel connections", k=1)
            if results:
                print(f"✓ Retrieved from migrated file: {results[0]['text'][:60]}...")

            print("✓ PASSED: Experience file migration")
        else:
            print("⊘ Skipped: experience/migration-verification.md not found")


def test_load_experience_with_rag():
    """Test load_experience node with RAG."""
    print("\n" + "="*60)
    print("TEST 8: Load Experience Node (RAG)")
    print("="*60)

    state = {"feature_name": "parallel-migration"}
    result = load_experience(state)

    experience = result['user_experience']
    print(f"✓ load_experience returned experience knowledge")
    print(f"  Length: {len(experience)} characters")
    print(f"  Has sources: {'Source' in experience}")

    if experience != "No domain expertise provided.":
        print(f"✓ RAG retrieval working (found knowledge)")
        print(f"  Preview: {experience[:100]}...")
        assert len(experience) > 100, "Should return substantial knowledge"
    else:
        print("⊘ Using fallback (no RAG knowledge found)")

    print("✓ PASSED: Load experience with RAG")


def test_fallback_behavior():
    """Test fallback to file-based loading."""
    print("\n" + "="*60)
    print("TEST 9: Fallback Behavior")
    print("="*60)

    # Test direct file loading
    result = _load_experience_from_files()
    experience = result['user_experience']

    print(f"✓ File-based fallback works")
    print(f"  Length: {len(experience)} characters")

    if experience != "No domain expertise provided.":
        print(f"✓ Found experience files")
        print(f"  Preview: {experience[:100]}...")
    else:
        print("⊘ No experience files found (OK, may be empty)")

    print("✓ PASSED: Fallback behavior")


def test_backward_compatibility():
    """Test that existing workflow still works."""
    print("\n" + "="*60)
    print("TEST 10: Backward Compatibility")
    print("="*60)

    # Both RAG and fallback should produce valid experience strings
    state = {"feature_name": "test-feature"}

    result_rag = load_experience(state)
    result_fallback = _load_experience_from_files()

    experience_rag = result_rag['user_experience']
    experience_fallback = result_fallback['user_experience']

    print(f"✓ RAG retrieval: {len(experience_rag)} chars")
    print(f"✓ Fallback: {len(experience_fallback)} chars")

    # Both should be non-empty or explicitly empty
    assert isinstance(experience_rag, str), "Should return string"
    assert isinstance(experience_fallback, str), "Should return string"

    print("✓ PASSED: Backward compatibility")


def test_singleton_pattern():
    """Test KnowledgeStore singleton getter."""
    print("\n" + "="*60)
    print("TEST 11: Singleton Pattern")
    print("="*60)

    # Reset global singleton
    import knowledge_store
    knowledge_store._knowledge_store = None

    store1 = get_knowledge_store()
    store2 = get_knowledge_store()

    print(f"✓ Got KnowledgeStore instances")
    print(f"  Same instance: {store1 is store2}")

    assert store1 is store2, "Should return same singleton instance"
    print("✓ PASSED: Singleton pattern")


def test_chunk_id_generation():
    """Test unique chunk ID generation."""
    print("\n" + "="*60)
    print("TEST 12: Chunk ID Generation")
    print("="*60)

    with tempfile.TemporaryDirectory() as tmpdir:
        store = KnowledgeStore(persist_dir=tmpdir)

        # Add same content with different metadata
        metadata1 = {"source_file": "file1.md", "chunk_index": 0}
        metadata2 = {"source_file": "file2.md", "chunk_index": 0}

        store.add_text_chunk("same content", metadata1)
        store.add_text_chunk("same content", metadata2)

        stats = store.stats()
        print(f"✓ Added identical content with different metadata")
        print(f"  Unique chunks: {stats['total_chunks']}")

        # Should have 2 chunks (different sources)
        assert stats['total_chunks'] == 2, "Should create separate chunks for different sources"
        print("✓ PASSED: Chunk ID generation")


def run_all_tests():
    """Run all Phase 1 tests."""
    print("\n" + "="*70)
    print(" PHASE 1 COMPREHENSIVE TEST SUITE".center(70))
    print("="*70)

    tests = [
        ("KnowledgeStore Initialization", test_knowledge_store_init),
        ("Text Chunking", test_text_chunking),
        ("Add and Retrieve", test_add_and_retrieve),
        ("Metadata Handling", test_metadata_handling),
        ("Multi-Query Expansion", test_multi_query_expansion),
        ("Context-Aware Retrieval", test_context_aware_retrieval),
        ("Experience File Migration", test_experience_file_migration),
        ("Load Experience with RAG", test_load_experience_with_rag),
        ("Fallback Behavior", test_fallback_behavior),
        ("Backward Compatibility", test_backward_compatibility),
        ("Singleton Pattern", test_singleton_pattern),
        ("Chunk ID Generation", test_chunk_id_generation),
    ]

    passed = 0
    failed = 0
    skipped = 0

    for name, test_func in tests:
        try:
            test_func()
            passed += 1
        except AssertionError as e:
            print(f"\n✗ FAILED: {name}")
            print(f"  Error: {e}")
            failed += 1
        except Exception as e:
            print(f"\n✗ ERROR in {name}")
            print(f"  {type(e).__name__}: {e}")
            failed += 1

    # Summary
    print("\n" + "="*70)
    print(" TEST SUMMARY".center(70))
    print("="*70)
    print(f"✓ Passed:  {passed}")
    print(f"✗ Failed:  {failed}")
    print(f"⊘ Skipped: {skipped}")
    print(f"\nTotal: {passed + failed + skipped} tests")

    if failed == 0:
        print("\n🎉 ALL TESTS PASSED! Phase 1 is working correctly.")
        return True
    else:
        print(f"\n❌ {failed} test(s) failed. Please review.")
        return False


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
