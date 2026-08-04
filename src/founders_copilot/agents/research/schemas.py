from pydantic import BaseModel, Field

from founders_copilot.shared.agent_output import AgentOutput


class ResearchFacts(BaseModel):
    market_summary: str
    key_trends: list[str] = Field(default_factory=list)
    sources: list[str] = Field(default_factory=list)


class ResearchRecommendation(BaseModel):
    areas_to_investigate_further: list[str] = Field(default_factory=list)


class ResearchOutput(AgentOutput):
    """Research Agent's output — narrows the base's untyped facts/recommendation
    to this agent's specific shape (Phase 4, ADR-009)."""

    facts: ResearchFacts  # type: ignore[assignment]  # intentional narrowing, see agent_output.py
    recommendation: ResearchRecommendation = Field(  # type: ignore[assignment]
        default_factory=ResearchRecommendation
    )
