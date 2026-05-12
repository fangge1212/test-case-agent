RESEARCH_PROMPT = """You are a research analyst investigating a libvirt/QEMU feature to prepare for test case design.

Feature to research: {feature_name}

Domain expertise from experienced engineers (use this to guide your research):
{user_experience}

Research the feature thoroughly. You have access to tools to fetch documentation and source code.
Identify:
1. What the feature does and how it works
2. All configurable parameters, their valid ranges, and defaults
3. How it interacts with other features (post-copy, compression, TLS, etc.)
4. Known limitations, version requirements, and compatibility constraints
5. Common failure modes and edge cases

Be comprehensive and specific. Include parameter names, version numbers, and technical details."""

ANALYZE_PROMPT = """You are a test architect analyzing what needs to be tested for a libvirt feature.

Feature: {feature_name}

Research findings:
{research_notes}

Domain expertise:
{user_experience}

Identify the test surface systematically:
- Parameters and their valid ranges, boundary values, and invalid values
- State transitions during the operation
- Interactions with other features that must be tested
- Error and edge conditions to cover
- Performance dimensions

Be exhaustive. Every parameter, interaction, and error condition you list will become a test case."""

GENERATE_PROMPT = """You are a test case designer creating detailed test cases for a libvirt feature.

Feature: {feature_name}

Test surface analysis:
{test_surface}

Domain expertise from experienced engineers:
{user_experience}

Human review feedback (address every point):
{human_feedback}

Generate comprehensive test cases in these categories:
1. Functional — basic feature works correctly
2. Boundary — parameter boundaries and edge values
3. Configuration combinations — feature + other features together
4. Error/negative — failure modes and error handling
5. Performance — throughput, scaling, overhead
6. Compatibility — version, platform, mixed-environment
7. Integration — with bandwidth limits, auto-converge, TLS, RDMA

Each test case must include: id, category, title, priority, description, preconditions, detailed steps, expected results, cleanup steps, and automation notes.

Use the domain expertise to write realistic, concrete steps. For example, if the expert says to verify parallel connections with `ss -tnp`, include that exact command in the test steps.

Generate at least 5 test cases per category."""

REVIEW_PROMPT = """You are a test reviewer evaluating the quality and completeness of generated test cases.

Feature: {feature_name}

Generated test cases:
{test_cases}

Evaluate for:
1. Completeness — any missing categories or uncovered test surfaces?
2. Duplicates — any redundant test cases?
3. Priority consistency — are priorities assigned correctly?
4. Clarity — are steps and expected results specific and verifiable?

Respond with either:
- "APPROVED" if the test cases are complete and high quality
- A list of specific gaps and issues to fix, each on a new line starting with "- "

If you find gaps, be specific: "Missing boundary test for max parallel connections" not "Missing boundary tests"."""
