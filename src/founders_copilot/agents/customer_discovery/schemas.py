from pydantic import BaseModel, Field

from founders_copilot.shared.agent_output import AgentOutput


class CustomerSegment(BaseModel):
    name: str
    pain_points: list[str] = Field(default_factory=list)
    jobs_to_be_done: list[str] = Field(default_factory=list)
    evidence_strength: int = Field(ge=0, le=100)


class CustomerDiscoveryFacts(BaseModel):
    segments: list[CustomerSegment] = Field(default_factory=list)


class CustomerDiscoveryRecommendation(BaseModel):
    most_promising_segment: str | None = None
    rationale: str = ""


class CustomerDiscoveryOutput(AgentOutput):
    """Customer Discovery Agent's output (Phase 4)."""

    facts: CustomerDiscoveryFacts  # type: ignore[assignment]  # see agent_output.py
    recommendation: CustomerDiscoveryRecommendation  # type: ignore[assignment]
