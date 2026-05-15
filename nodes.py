import json
import os
from typing import Literal

from langchain.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.graph import MessagesState

from config import get_research_model, get_generator_model, get_reviewer_model, get_knowledge_store
from prompts import RESEARCH_PROMPT, ANALYZE_PROMPT, GENERATE_PROMPT, REVIEW_PROMPT
from tools import RESEARCH_TOOLS

EXPERIENCE_DIR = os.path.join(os.path.dirname(__file__), "experience")


def load_experience(state):
    """Load relevant domain expertise using RAG retrieval from Chroma.

    Falls back to file concatenation if RAG is unavailable.
    """
    feature = state["feature_name"]

    try:
        store = get_knowledge_store()

        # Retrieve relevant knowledge for this feature
        relevant_chunks = store.retrieve_for_context(
            feature=feature,
            context="general",
            k=10
        )

        if relevant_chunks:
            chunk_count = len([l for l in relevant_chunks.split('\n') if l.startswith('###')])
            print(f"  Retrieved {chunk_count} relevant knowledge chunks via RAG")
            return {"user_experience": relevant_chunks}
        else:
            print("  No RAG knowledge found, falling back to file concatenation")
            return _load_experience_from_files()

    except Exception as e:
        print(f"  RAG retrieval failed ({e}), falling back to file concatenation")
        return _load_experience_from_files()


def _load_experience_from_files():
    """Fallback: original file concatenation method."""
    merged = []
    if os.path.isdir(EXPERIENCE_DIR):
        for fname in sorted(os.listdir(EXPERIENCE_DIR)):
            if fname.endswith(".md"):
                path = os.path.join(EXPERIENCE_DIR, fname)
                with open(path) as f:
                    merged.append(f.read())
    experience = "\n\n".join(merged) if merged else "No domain expertise provided."
    return {"user_experience": experience}


def load_feedback(state):
    """Load human feedback from the path specified in state."""
    path = state.get("feedback_path", "")
    feedback = ""
    if path and os.path.isfile(path):
        with open(path) as f:
            feedback = f.read()
    return {"human_feedback": feedback}


def research_feature(state):
    """Research the feature using LLM with tool-calling loop + knowledge retention."""
    feature = state["feature_name"]
    experience = state.get("user_experience", "")

    prompt = RESEARCH_PROMPT.format(feature_name=feature, user_experience=experience)
    model = get_research_model().bind_tools(RESEARCH_TOOLS)
    messages = [HumanMessage(content=prompt)]

    # Track fetched resources for learning
    fetched_resources = []

    for _ in range(5):
        response = model.invoke(messages)
        if not response.tool_calls:
            # Research complete, now learn from fetched resources
            _learn_from_research(feature, fetched_resources)
            return {"research_notes": response.content, "messages": [response]}

        messages.append(response)
        for tc in response.tool_calls:
            tool_name = tc["name"]
            tool_args = tc["args"]
            tool_fn = {t.name: t for t in RESEARCH_TOOLS}[tool_name]
            result = tool_fn.invoke(tool_args)
            messages.append(ToolMessage(content=str(result), tool_call_id=tc["id"]))

            # Track fetched URL for knowledge retention
            if tool_name == "fetch_url":
                fetched_resources.append({
                    "url": tool_args["url"],
                    "content": result,
                    "feature": feature
                })

    final = model.invoke(messages)
    _learn_from_research(feature, fetched_resources)
    return {"research_notes": final.content, "messages": [final]}


def analyze_test_surface(state):
    """Analyze the test surface from research notes with context-specific RAG."""
    feature = state["feature_name"]
    notes = state.get("research_notes", "")
    experience = state.get("user_experience", "")

    # Phase 4: Pull context-specific knowledge for focused analysis
    try:
        store = get_knowledge_store()
        boundary_knowledge = store.retrieve_for_context(feature, "boundary", k=3)
        error_knowledge = store.retrieve_for_context(feature, "error", k=3)
        perf_knowledge = store.retrieve_for_context(feature, "performance", k=3)

        context_parts = []
        if boundary_knowledge:
            context_parts.append(f"## Boundary Testing Guidance:\n{boundary_knowledge}")
        if error_knowledge:
            context_parts.append(f"## Error Testing Guidance:\n{error_knowledge}")
        if perf_knowledge:
            context_parts.append(f"## Performance Testing Guidance:\n{perf_knowledge}")

        if context_parts:
            context_guidance = "\n\n---\n\n".join(context_parts)
            experience = f"{experience}\n\n---\n\n# Context-Specific Guidance\n\n{context_guidance}"
            print(f"  Retrieved context-specific knowledge: boundary, error, performance")
    except Exception:
        pass  # Graceful fallback: use existing experience as-is

    prompt = ANALYZE_PROMPT.format(
        feature_name=feature, research_notes=notes, user_experience=experience
    )
    json_prompt = prompt + (
        "\n\nRespond with ONLY valid JSON in this exact structure: "
        '{"parameters": [...], "states": [...], "interactions": [...], '
        '"error_conditions": [...], "performance_dimensions": [...]}'
    )
    response = get_generator_model().invoke([HumanMessage(content=json_prompt)])
    try:
        surface = _parse_json_response(response.content)
    except (json.JSONDecodeError, KeyError):
        surface = {
            "parameters": [],
            "states": [],
            "interactions": [],
            "error_conditions": [],
            "performance_dimensions": [],
        }
    return {"test_surface": surface}


def _parse_json_response(content: str) -> dict:
    """Parse JSON from LLM response, handling markdown code blocks and common issues."""
    text = content.strip()
    # Remove markdown code fences
    if "```json" in text:
        text = text.split("```json", 1)[1].split("```", 1)[0]
    elif "```" in text:
        text = text.split("```", 1)[1].split("```", 1)[0]
    # Find outermost JSON object
    start = text.find("{")
    end = text.rfind("}") + 1
    if start != -1 and end > start:
        text = text[start:end]
    # Try strict parse first
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    # Fallback: fix trailing commas (common LLM mistake)
    import re
    fixed = re.sub(r",(\s*[}\]])", r"\1", text)
    return json.loads(fixed)


CATEGORIES = [
    ("Functional", "basic feature works correctly"),
    ("Boundary", "parameter boundaries and edge values"),
    ("Config", "feature combined with compression, post-copy, non-shared storage, etc."),
    ("Error", "failure modes and error handling"),
    ("Perf", "throughput, scaling, overhead"),
    ("Compat", "version, platform, mixed-version environments"),
    ("Integration", "with bandwidth limits, auto-converge, TLS, RDMA"),
]


def _generate_category(feature: str, category: str, category_desc: str,
                       surface_json: str, experience: str, feedback: str,
                       start_id: int) -> list[dict]:
    """Generate test cases for a single category."""
    cat_prompt = (
        f"Feature: {feature}\n"
        f"Test surface: {surface_json}\n"
        f"Domain expertise: {experience}\n"
        f"Human feedback: {feedback}\n\n"
        f"Generate 4-6 {category} test cases for the '{category_desc}' category.\n"
        "Respond with ONLY a JSON array, no surrounding text:\n"
        "["
        f'{{"id": "TC-{start_id:03d}", "category": "{category}", "title": "...", "priority": "P0|P1|P2", '
        '"description": "...", "preconditions": [...], "steps": [...], '
        '"expected": [...], "cleanup": [...], "automation_notes": "..."}}, ...]'
    )
    response = get_generator_model().invoke([HumanMessage(content=cat_prompt)])
    try:
        cases = _parse_json_response(f'{{"cases":{response.content}}}')["cases"]
        if isinstance(cases, list):
            return cases
    except (json.JSONDecodeError, KeyError, TypeError):
        pass
    # Try parsing as bare array
    try:
        text = response.content.strip()
        start = text.find("[")
        end = text.rfind("]") + 1
        if start != -1 and end > start:
            return json.loads(text[start:end])
    except json.JSONDecodeError:
        pass
    return []


def generate_test_cases(state):
    """Generate test cases from test surface analysis, one category at a time."""
    feature = state["feature_name"]
    surface = state.get("test_surface", {})
    experience = state.get("user_experience", "")
    feedback = state.get("human_feedback", "No human feedback provided yet.")

    surface_json = json.dumps(surface, indent=2)
    all_cases = []
    idx = 1

    for cat_name, cat_desc in CATEGORIES:
        print(f"  Generating {cat_name} cases...")
        cases = _generate_category(
            feature, cat_name, cat_desc, surface_json, experience, feedback, idx
        )
        for tc in cases:
            tc["id"] = f"TC-{feature[:2].upper()}-{idx:03d}"
            tc["category"] = cat_name
            idx += 1
        all_cases.extend(cases)
        print(f"    got {len(cases)} cases")

    print(f"\n  Total: {len(all_cases)} test cases generated")
    return {
        "test_cases": all_cases,
        "messages": [AIMessage(content=f"Generated {len(all_cases)} test cases across {len(CATEGORIES)} categories.")],
    }


def auto_review(state):
    """Review generated test cases. Returns updated state with review decision."""
    feature = state["feature_name"]
    cases = state.get("test_cases", [])
    iteration = state.get("iteration", 0) + 1

    cases_json = json.dumps(cases, indent=2)
    prompt = REVIEW_PROMPT.format(feature_name=feature, test_cases=cases_json)
    response = get_reviewer_model().invoke([HumanMessage(content=prompt)])

    approved = "APPROVED" in response.content
    return {
        "review_notes": response.content,
        "iteration": iteration,
        "messages": [response],
    }


def route_after_review(state) -> Literal["generate_test_cases", "save_output"]:
    """Route to save if approved or max iterations reached, else regenerate."""
    notes = state.get("review_notes", "")
    iteration = state.get("iteration", 0)
    if "APPROVED" in notes or iteration >= 3:
        return "save_output"
    return "generate_test_cases"


def collect_human_feedback(state):
    """Interactive feedback collection node for Phase 2.

    Displays test cases and collects structured feedback from user.
    Returns control to regenerate test cases or save if approved.
    """
    # Skip if not in interactive mode
    if not state.get("interactive_mode", False):
        return {}

    from interactive import FeedbackCollector

    collector = FeedbackCollector(cases_per_page=10)
    test_cases = state.get("test_cases", [])
    round_num = state.get("current_round", 0) + 1
    max_rounds = 5

    print(f"\n{'='*80}")
    print(f"Feedback Round {round_num}/{max_rounds}")
    print(f"{'='*80}\n")

    if not test_cases:
        print("No test cases to display.")
        return {"human_approved": True, "current_round": round_num}

    # Show initial batch of test cases
    collector.display_test_cases(test_cases, start_idx=0)

    feedback_items = []

    # Main feedback loop
    while True:
        action_result = collector.prompt_for_action(test_cases)
        action = action_result.get("action")
        data = action_result.get("data", {})

        if action == "approve":
            print("\n✓ All test cases approved.")
            return {
                "human_approved": True,
                "current_round": round_num,
                "messages": [AIMessage(content="User approved all test cases.")],
            }

        elif action == "feedback":
            tc_id = data.get("test_case_id")
            tc_number = data.get("test_case_number")
            issue = data.get("issue")
            feedback_items.append({"test_case_id": tc_id, "issue": issue})
            print(f"\n✓ Feedback recorded for {tc_id}\n")

        elif action == "next":
            offset = data.get("offset", 0)
            collector.display_test_cases(test_cases, start_idx=offset)

        elif action == "prev":
            offset = data.get("offset", 0)
            collector.display_test_cases(test_cases, start_idx=offset)

        elif action == "quit":
            print("\nExiting without saving.")
            return {"human_approved": False, "messages": [AIMessage(content="User quit.")]}

        elif action == "summary":
            collector.show_summary(state.get("feedback_rounds", []))

    # Convert feedback items to string for prompt injection
    if feedback_items:
        feedback_text = collector.get_feedback_prompt(feedback_items)

        return {
            "human_feedback": feedback_text,
            "current_round": round_num,
            "feedback_rounds": state.get("feedback_rounds", [])
            + [{"round": round_num, "items": feedback_items}],
            "messages": [AIMessage(content=f"Collected {len(feedback_items)} feedback items.")],
        }
    else:
        # No feedback given, show again
        collector.display_test_cases(test_cases)
        return {}


def route_after_feedback(state) -> Literal["generate_test_cases", "save_output"]:
    """Route based on user approval or max feedback rounds."""
    if state.get("human_approved", False):
        return "save_output"

    current_round = state.get("current_round", 0)
    max_rounds = 5

    if current_round >= max_rounds:
        print(f"\n⚠ Max feedback rounds ({max_rounds}) reached. Saving current version.")
        return "save_output"

    return "generate_test_cases"


def _learn_from_research(feature: str, resources: list[dict]):
    """Add fetched external resources to knowledge store (Phase 3 - External Learning)."""
    if not resources:
        return

    try:
        from knowledge_store import KnowledgeStore
        from datetime import datetime
    except ImportError:
        # Knowledge store not available, skip learning
        return

    store = KnowledgeStore()
    learned_count = 0

    for res in resources:
        url = res["url"]
        content = res.get("content", "")

        # Skip error responses
        if "Error" in content or "error" in content.lower():
            continue

        # Infer resource type from URL
        resource_type = _infer_resource_type(url)

        metadata = {
            "source_type": "external_resource",
            "url": url,
            "resource_type": resource_type,
            "feature_tags": [feature],
            "date_added": datetime.now().isoformat()
        }

        try:
            store.add_from_external_resource(url, content, resource_type, metadata)
            learned_count += 1
        except Exception as e:
            # Silently skip if learning fails, don't block research
            pass

    if learned_count > 0:
        print(f"  ✓ Learned from {learned_count} external resources")


def _infer_resource_type(url: str) -> str:
    """Infer resource type from URL pattern."""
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


def learn_from_test_cases(state):
    """Extract reusable patterns from approved test cases and add to knowledge store.

    Only learns from approved test cases (human_approved=True) to ensure quality.
    Extracts: verification commands, preconditions, and cleanup steps.
    """
    test_cases = state.get("test_cases", [])
    if not test_cases:
        return {}

    feature = state["feature_name"]

    try:
        from knowledge_store import KnowledgeStore
        from datetime import datetime
    except ImportError:
        return {}

    store = KnowledgeStore()
    patterns_learned = 0

    for tc in test_cases:
        # Extract verification commands from steps and expected results
        verification_cmds = _extract_verification_commands(tc)
        for cmd in verification_cmds:
            metadata = {
                "source_type": "test_pattern",
                "pattern_type": "verification_cmd",
                "source_test_id": tc.get("id", "unknown"),
                "category": tc.get("category", "unknown"),
                "feature_tags": [feature],
                "date_added": datetime.now().isoformat(),
            }
            chunk_text = f"Verification command for {feature}: {cmd}\n"
            chunk_text += f"Context: {tc.get('title', '')}"
            store.add_text_chunk(chunk_text, metadata)
            patterns_learned += 1

        # Extract preconditions as reusable setup patterns
        preconditions = tc.get("preconditions", [])
        if preconditions:
            precond_text = "\n".join(preconditions)
            metadata = {
                "source_type": "test_pattern",
                "pattern_type": "precondition",
                "source_test_id": tc.get("id", "unknown"),
                "category": tc.get("category", "unknown"),
                "feature_tags": [feature],
                "date_added": datetime.now().isoformat(),
            }
            chunk_text = (
                f"Preconditions for {tc.get('category', '')} testing of {feature}:\n"
                f"{precond_text}"
            )
            store.add_text_chunk(chunk_text, metadata)
            patterns_learned += 1

        # Extract cleanup steps as reusable patterns
        cleanup = tc.get("cleanup", [])
        if cleanup:
            cleanup_text = "\n".join(cleanup)
            metadata = {
                "source_type": "test_pattern",
                "pattern_type": "cleanup",
                "source_test_id": tc.get("id", "unknown"),
                "category": tc.get("category", "unknown"),
                "feature_tags": [feature],
                "date_added": datetime.now().isoformat(),
            }
            chunk_text = (
                f"Cleanup steps for {tc.get('category', '')} testing of {feature}:\n"
                f"{cleanup_text}"
            )
            store.add_text_chunk(chunk_text, metadata)
            patterns_learned += 1

    if patterns_learned > 0:
        print(f"  ✓ Learned {patterns_learned} patterns from {len(test_cases)} test cases")

    return {
        "messages": [AIMessage(content=f"Learned {patterns_learned} patterns from approved test cases.")],
    }


def _extract_verification_commands(test_case: dict) -> list[str]:
    """Extract shell commands used for verification from test steps and expected results.

    Args:
        test_case: Test case dict with steps and expected fields

    Returns:
        Deduplicated list of verification commands found
    """
    import re

    commands = []
    all_text = " ".join(
        test_case.get("steps", []) + test_case.get("expected", [])
    )

    # Look for backtick-wrapped commands
    backtick_cmds = re.findall(r"`([^`]+)`", all_text)
    commands.extend(cmd.strip() for cmd in backtick_cmds if len(cmd.strip()) > 2)

    # Look for common libvirt/QEMU CLI tools (limit to 60 chars to avoid over-match)
    cmd_patterns = [
        r"\b(virsh\s+\S+(?:\s+\S+){0,6})",
        r"\b(ss\s+-[a-zA-Z]+(?:\s+\S+){0,3})",
        r"\b(netstat\s+-[a-zA-Z]+(?:\s+\S+){0,3})",
        r"\b(qemu-[a-zA-Z]+\s+\S+(?:\s+\S+){0,4})",
        r"\b(systemctl\s+\S+\s+\S+)",
    ]

    for pattern in cmd_patterns:
        matches = re.findall(pattern, all_text, re.IGNORECASE)
        for m in matches:
            m_clean = m.strip().rstrip("`")
            if len(m_clean) < 100:  # Skip overly long matches (likely cross-backtick)
                commands.append(m_clean)

    # Deduplicate, keep only reasonable-length commands
    return list(set(c for c in commands if 3 < len(c) < 100))[:10]
