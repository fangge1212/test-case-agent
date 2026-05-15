"""Interactive Feedback Collection for Test Case Generation

Handles user interaction in interactive mode:
- Display test cases in terminal
- Collect feedback on specific test cases
- Show feedback history
- Process user actions (approve, next, quit, etc.)
"""

from typing import Dict, List, Tuple
from dataclasses import dataclass


@dataclass
class TestCaseDisplay:
    """Simple display info for a test case."""
    number: int
    id: str
    category: str
    priority: str
    title: str


class FeedbackCollector:
    """Handles interactive feedback collection in CLI."""

    PRIORITY_ORDER = {"P0": 1, "P1": 2, "P2": 3}
    PRIORITY_NAMES = {"P0": "CRITICAL", "P1": "IMPORTANT", "P2": "NICE-TO-HAVE"}

    def __init__(self, cases_per_page: int = 10):
        """Initialize feedback collector.

        Args:
            cases_per_page: Number of test cases to show at once
        """
        self.cases_per_page = cases_per_page
        self.current_page = 0

    def display_test_cases(self, test_cases: List[Dict], start_idx: int = 0):
        """Display test cases in formatted terminal output.

        Args:
            test_cases: List of test case dicts
            start_idx: Starting index in the list
        """
        if not test_cases:
            print("No test cases to display.")
            return

        end_idx = min(start_idx + self.cases_per_page, len(test_cases))
        cases_to_show = test_cases[start_idx:end_idx]

        print("\n" + "─" * 100)
        print(
            f"{'#':<4} {'ID':<15} {'Category':<15} {'Priority':<12} {'Title':<50}".ljust(100)
        )
        print("─" * 100)

        for i, tc in enumerate(cases_to_show, start=start_idx + 1):
            tc_id = tc.get("id", "N/A")[:15]
            category = tc.get("category", "N/A")[:15]
            priority = tc.get("priority", "N/A")[:12]
            title = tc.get("title", "N/A")[:50]

            print(f"{i:<4} {tc_id:<15} {category:<15} {priority:<12} {title:<50}".ljust(100))

        print("─" * 100)

        # Show pagination info
        if len(test_cases) > end_idx:
            print(f"\nShowing {start_idx + 1}-{end_idx} of {len(test_cases)} test cases")
        else:
            print(f"\nShowing {start_idx + 1}-{end_idx} of {len(test_cases)} test cases (end)")

    def prompt_for_action(self, test_cases: List[Dict]) -> Dict:
        """Prompt user for feedback action.

        Args:
            test_cases: List of test cases for context

        Returns:
            Dict with action and data: {"action": str, "data": {...}}
        """
        print("\nActions:")
        print("  f <num>  - Give feedback on test case (by number)")
        print("  a        - Approve all and save")
        print("  n        - Show next batch of test cases")
        print("  p        - Show previous batch")
        print("  s        - Show feedback summary")
        print("  q        - Quit without saving")
        print()

        while True:
            user_input = input("Enter action: ").strip().lower()

            if not user_input:
                print("Please enter an action.")
                continue

            parts = user_input.split()
            command = parts[0]

            if command == "a":
                return {"action": "approve", "data": {}}

            elif command == "n":
                self.current_page += 1
                # Check if page is valid
                start_idx = self.current_page * self.cases_per_page
                if start_idx >= len(test_cases):
                    self.current_page -= 1
                    print("Already at the last batch.")
                    continue
                return {"action": "next", "data": {"offset": start_idx}}

            elif command == "p":
                if self.current_page == 0:
                    print("Already at the first batch.")
                    continue
                self.current_page -= 1
                start_idx = self.current_page * self.cases_per_page
                return {"action": "prev", "data": {"offset": start_idx}}

            elif command == "q":
                confirm = input("Quit without saving? (yes/no): ").strip().lower()
                if confirm == "yes" or confirm == "y":
                    return {"action": "quit", "data": {}}
                continue

            elif command == "s":
                return {"action": "summary", "data": {}}

            elif command == "f":
                if len(parts) < 2:
                    print("Usage: f <number>")
                    continue

                try:
                    tc_num = int(parts[1])
                    if tc_num < 1 or tc_num > len(test_cases):
                        print(f"Test case number must be between 1 and {len(test_cases)}")
                        continue

                    tc = test_cases[tc_num - 1]
                    feedback = self.collect_feedback(tc_num, tc)

                    if feedback:
                        return {"action": "feedback", "data": feedback}
                    # If user cancels feedback, go back to action prompt
                    continue

                except ValueError:
                    print("Please enter a valid number.")
                    continue

            else:
                print(f"Unknown action: {command}")
                continue

    def collect_feedback(self, tc_number: int, test_case: Dict) -> Dict:
        """Collect feedback for a specific test case.

        Args:
            tc_number: Display number of test case (1-based)
            test_case: Test case dict

        Returns:
            Dict with feedback or empty dict if cancelled
        """
        print("\n" + "─" * 80)
        print(f"Test Case #{tc_number}: {test_case['id']} - {test_case['title']}")
        print("─" * 80)

        print(f"\nCategory:      {test_case['category']}")
        print(f"Priority:      {test_case['priority']}")
        print(f"Description:   {test_case['description'][:100]}...")

        print("\nFeedback (or 'cancel' to go back):")
        issue = input("> ").strip()

        if issue.lower() == "cancel":
            return {}

        if not issue:
            print("No feedback provided.")
            return {}

        return {
            "test_case_id": test_case["id"],
            "test_case_number": tc_number,
            "issue": issue,
        }

    def show_summary(self, feedback_rounds: List[Dict]):
        """Display summary of all feedback rounds.

        Args:
            feedback_rounds: List of feedback round dicts
        """
        if not feedback_rounds:
            print("\nNo feedback collected yet.")
            return

        print("\n" + "=" * 80)
        print("FEEDBACK SUMMARY")
        print("=" * 80)

        for round_info in feedback_rounds:
            round_num = round_info.get("round", "?")
            items = round_info.get("items", [])

            print(f"\nRound {round_num}: {len(items)} feedback item(s)")
            print("─" * 80)

            for item in items:
                tc_id = item.get("test_case_id", "unknown")
                issue = item.get("issue", "")
                print(f"  {tc_id}:")
                print(f"    {issue}")

        print("\n" + "=" * 80)

    def get_feedback_prompt(self, feedback_items: List[Dict]) -> str:
        """Format feedback items as a string for LLM prompt.

        Args:
            feedback_items: List of feedback dicts from user

        Returns:
            Formatted feedback string for prompt injection
        """
        if not feedback_items:
            return ""

        lines = ["Human feedback on generated test cases:\n"]
        for item in feedback_items:
            tc_id = item.get("test_case_id", "unknown")
            issue = item.get("issue", "")
            lines.append(f"- {tc_id}: {issue}")

        return "\n".join(lines)


class InteractiveCommands:
    """Handlers for special commands like /research and /teach (Phase 3)."""

    @staticmethod
    def handle_research_command(feature: str = ""):
        """Manual command to fetch and learn from external resource.

        Args:
            feature: Feature context (optional) for better metadata tagging
        """
        print("\n" + "=" * 80)
        print("/research - Add knowledge from external resource")
        print("=" * 80)
        print("\nSupported sources:")
        print("  - libvirt docs: https://libvirt.org/...")
        print("  - QEMU docs: https://qemu.org/...")
        print("  - GitLab commits: https://gitlab.com/.../commit/...")
        print("  - GitLab source: https://gitlab.com/.../blob/... or .../raw/...")
        print("  - API reference: Any documentation URL\n")

        url = input("Enter URL (or 'cancel' to skip): ").strip()

        if not url or url.lower() == "cancel":
            print("Cancelled.")
            return False

        # Fetch content
        from tools import fetch_url
        print("\nFetching content...")
        content = fetch_url.invoke({"url": url})

        if "Error" in content:
            print(f"❌ Failed to fetch: {content}")
            return False

        print(f"✓ Fetched {len(content)} characters")

        # Prompt for metadata
        if not feature:
            feature = input("Feature tag (e.g. 'migration', 'snapshot'): ").strip()
        else:
            print(f"\nFeature: {feature}")

        resource_type = input("Type [doc/commit/code/api-ref] (default: doc): ").strip() or "doc"

        # Add to knowledge store
        try:
            from knowledge_store import KnowledgeStore
            from datetime import datetime

            store = KnowledgeStore()
            _infer_type = _infer_resource_type_cmd
            resource_type = _infer_type(url) if not resource_type else resource_type

            metadata = {
                "source_type": "external_resource",
                "url": url,
                "resource_type": resource_type,
                "feature_tags": [feature] if feature else [],
                "date_added": datetime.now().isoformat()
            }

            store.add_from_external_resource(url, content, resource_type, metadata)
            print(f"\n✓ Added knowledge from {url}")
            return True

        except ImportError:
            print("❌ Knowledge store not available. Please install chromadb.")
            return False
        except Exception as e:
            print(f"❌ Error adding knowledge: {e}")
            return False

    @staticmethod
    def handle_teach_command(feature: str = ""):
        """Collect user-taught knowledge and add to knowledge store.

        Args:
            feature: Feature context (optional) for better metadata tagging
        """
        print("\n" + "=" * 80)
        print("Teaching Mode - Add your knowledge to the agent")
        print("=" * 80)
        print("\nEnter your knowledge (supports markdown).")
        print("Type 'END' on a line by itself to finish, or 'cancel' to abort.\n")

        lines = []
        while True:
            line = input()
            if line.strip() == "END":
                break
            if line.strip().lower() == "cancel":
                print("Cancelled.")
                return False
            lines.append(line)

        content = "\n".join(lines).strip()
        if not content:
            print("No content provided. Cancelled.")
            return False

        print(f"\n✓ Collected {len(content)} characters of knowledge")

        # Collect metadata
        print("\nMetadata:")
        title = input("  Title: ").strip()
        if not title:
            print("Title is required. Cancelled.")
            return False

        knowledge_type = input("  Type [verification/pitfall/config/performance] (default: expert_guidance): ").strip()
        knowledge_type = knowledge_type or "expert_guidance"

        if not feature:
            feature_tags_input = input("  Feature tags (comma-separated, e.g. 'checkpoint,snapshot'): ").strip()
            feature_tags = [t.strip() for t in feature_tags_input.split(",") if t.strip()] if feature_tags_input else []
        else:
            print(f"  Feature tags: {feature}")
            feature_tags = [feature]

        # Add to knowledge store
        try:
            from knowledge_store import KnowledgeStore
            from datetime import datetime

            store = KnowledgeStore()

            metadata = {
                "source_type": "user_taught",
                "section_title": title,
                "knowledge_type": knowledge_type,
                "feature_tags": feature_tags,
                "date_added": datetime.now().isoformat(),
            }

            # Chunk content and add
            chunks = store._chunk_text(content, chunk_size=300)
            for i, chunk in enumerate(chunks):
                chunk_metadata = {
                    **metadata,
                    "chunk_index": i,
                    "total_chunks": len(chunks),
                }
                store.add_text_chunk(chunk, chunk_metadata)

            print(f"\n✓ Added {len(chunks)} knowledge chunk(s) to the store")
            print(f"  Title: {title}")
            print(f"  Type: {knowledge_type}")
            print(f"  Features: {', '.join(feature_tags) if feature_tags else 'none'}")
            return True

        except ImportError:
            print("❌ Knowledge store not available. Please install chromadb.")
            return False
        except Exception as e:
            print(f"❌ Error adding knowledge: {e}")
            return False


def _infer_resource_type_cmd(url: str) -> str:
    """Infer resource type from URL pattern (for /research command).

    Args:
        url: URL to analyze

    Returns:
        Resource type: 'doc', 'commit', 'code', or 'api-ref'
    """
    url_lower = url.lower()

    # Check libvirt/qemu first (highest priority - they have /api/ subpages but are docs)
    if any(d in url_lower for d in ["libvirt.org", "qemu.org"]):
        return "doc"
    elif "gitlab.com" in url_lower and "/commit/" in url_lower:
        return "commit"
    elif "gitlab.com" in url_lower and ("/blob/" in url_lower or "/raw/" in url_lower):
        return "code"
    elif any(p in url_lower for p in ["/api/", "/apidoc", "api-reference", "api."]):
        return "api-ref"
    elif "/docs/" in url_lower:
        return "doc"
    else:
        return "doc"
