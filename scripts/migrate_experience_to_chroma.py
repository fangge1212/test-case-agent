#!/usr/bin/env python3
"""Migrate existing experience/*.md files to Chroma vector database.

This one-time migration populates the RAG knowledge store with all existing
domain expertise files, making them available for semantic retrieval.

Usage:
    python scripts/migrate_experience_to_chroma.py
"""

import os
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from knowledge_store import KnowledgeStore


def main():
    """Migrate all experience/*.md files to Chroma."""
    print("\n" + "=" * 60)
    print("Migrating experience files to Chroma vector database")
    print("=" * 60 + "\n")

    # Locate experience directory
    script_dir = Path(__file__).parent
    project_dir = script_dir.parent
    experience_dir = project_dir / "experience"

    if not experience_dir.is_dir():
        print(f"Error: experience directory not found at {experience_dir}")
        return False

    # Initialize knowledge store
    store = KnowledgeStore()

    # Migrate each markdown file
    md_files = list(experience_dir.glob("*.md"))
    if not md_files:
        print(f"No markdown files found in {experience_dir}")
        return False

    print(f"Found {len(md_files)} experience files:\n")

    for md_file in sorted(md_files):
        print(f"Migrating: {md_file.name}")

        # Infer metadata from filename and content
        base_name = md_file.stem  # filename without extension
        with open(md_file, 'r') as f:
            content = f.read()

        # Extract feature tags from filename and first heading
        feature_tags = []
        if "migration" in base_name.lower():
            feature_tags.append("migration")
        if "verification" in base_name.lower():
            feature_tags.append("verification")

        # Infer knowledge type
        knowledge_type = "expert_guidance"
        if "verification" in base_name.lower():
            knowledge_type = "verification"
        elif "pitfall" in base_name.lower():
            knowledge_type = "pitfall"
        elif "performance" in base_name.lower():
            knowledge_type = "performance"

        metadata = {
            "source_type": "experience_file",
            "source_file": md_file.name,
            "knowledge_type": knowledge_type,
            "feature_tags": feature_tags if feature_tags else ["general"],
            "date_added": "migrated"
        }

        try:
            store.add_from_markdown(str(md_file), metadata)
        except Exception as e:
            print(f"  Error: {e}")
            return False

    # Show stats
    print()
    stats = store.stats()
    print(f"Migration complete!")
    print(f"  Total chunks: {stats['total_chunks']}")
    print(f"  By source type: {stats['by_source_type']}")
    print(f"  Database: {stats['persist_dir']}")
    print()

    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
