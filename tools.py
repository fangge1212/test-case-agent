import json
import os
import re
from urllib.request import urlopen, Request
from urllib.error import URLError

from langchain.tools import tool

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "output")


@tool
def fetch_url(url: str) -> str:
    """Fetch text content from a URL. Use for libvirt docs, QEMU wiki, or git repositories."""
    try:
        req = Request(url, headers={"User-Agent": "test-case-agent/1.0"})
        with urlopen(req, timeout=15) as resp:
            content = resp.read().decode("utf-8", errors="replace")
            text = re.sub(r"<[^>]+>", " ", content)
            text = re.sub(r"\s+", " ", text)
            if len(text) > 8000:
                text = text[:8000] + "... [truncated]"
            return text
    except URLError as e:
        return f"Error fetching {url}: {e}"
    except Exception as e:
        return f"Unexpected error: {e}"


@tool
def save_test_plan(feature_name: str, test_cases_json: str, summary: str) -> str:
    """Save generated test cases to output/ as JSON and Markdown files.
    Args:
        feature_name: e.g. 'parallel-migration'
        test_cases_json: JSON string of test case list
        summary: brief summary of test coverage
    """
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    try:
        cases = json.loads(test_cases_json)
    except json.JSONDecodeError:
        return "Error: invalid JSON"

    safe_name = feature_name.lower().replace(" ", "-")
    json_path = os.path.join(OUTPUT_DIR, f"{safe_name}-test-plan.json")
    md_path = os.path.join(OUTPUT_DIR, f"{safe_name}-test-plan.md")

    with open(json_path, "w") as f:
        json.dump({"feature": feature_name, "summary": summary, "test_cases": cases}, f, indent=2)

    lines = [
        f"# Test Plan: {feature_name}",
        "",
        f"**Summary:** {summary}",
        "",
        "---",
        "",
    ]
    for tc in cases:
        lines.append(f"## {tc['id']}: {tc['title']}")
        lines.append("")
        lines.append(f"- **Category:** {tc['category']}")
        lines.append(f"- **Priority:** {tc['priority']}")
        lines.append(f"- **Description:** {tc['description']}")
        lines.append("")
        lines.append("**Preconditions:**")
        for p in tc.get("preconditions", []):
            lines.append(f"- {p}")
        lines.append("")
        lines.append("**Steps:**")
        for i, s in enumerate(tc.get("steps", []), 1):
            lines.append(f"{i}. {s}")
        lines.append("")
        lines.append("**Expected Results:**")
        for e in tc.get("expected", []):
            lines.append(f"- {e}")
        lines.append("")
        lines.append("**Cleanup:**")
        for c in tc.get("cleanup", []):
            lines.append(f"- {c}")
        lines.append("")
        lines.append(f"**Automation Notes:** {tc.get('automation_notes', '')}")
        lines.append("")
        lines.append("---")
        lines.append("")

    with open(md_path, "w") as f:
        f.write("\n".join(lines))

    return f"Saved {len(cases)} test cases to {json_path} and {md_path}"


RESEARCH_TOOLS = [fetch_url]
SAVE_TOOL = [save_test_plan]
