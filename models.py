from pydantic import BaseModel, Field


class TestCase(BaseModel):
    id: str = Field(description="Unique test case ID, e.g. TC-PM-001")
    category: str = Field(
        description="Category: Functional | Boundary | Config | Error | Perf | Compat | Integration"
    )
    title: str = Field(description="One-line summary of the test case")
    priority: str = Field(description="P0 (critical) | P1 (important) | P2 (nice-to-have)")
    description: str = Field(description="What is being tested and why")
    preconditions: list[str] = Field(description="Required setup before running the test")
    steps: list[str] = Field(description="Ordered test steps to execute")
    expected: list[str] = Field(description="Expected outcomes for each step")
    cleanup: list[str] = Field(description="Post-test cleanup steps")
    automation_notes: str = Field(description="Guidance for automating this test")


class FeatureAnalysis(BaseModel):
    parameters: list[str] = Field(description="Configurable parameters and their ranges")
    states: list[str] = Field(description="State transitions during the operation")
    interactions: list[str] = Field(description="Features that interact with this feature")
    error_conditions: list[str] = Field(description="Known error and edge conditions")
    performance_dimensions: list[str] = Field(description="Performance aspects to test")


class TestPlan(BaseModel):
    feature: str = Field(description="Feature name being tested")
    test_cases: list[TestCase] = Field(description="Generated test cases")
    summary: str = Field(description="Brief summary of test coverage")
