from pydantic import BaseModel, Field

from founders_copilot.shared.agent_output import AgentOutput


class Competitor(BaseModel):
    name: str
    positioning: str
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)


class CompetitiveIntelFacts(BaseModel):
    competitors: list[Competitor] = Field(default_factory=list)


class CompetitiveIntelRecommendation(BaseModel):
    market_gaps: list[str] = Field(default_factory=list)


class CompetitiveIntelOutput(AgentOutput):
    """Competitive Intelligence Agent's output (Phase 4)."""

    facts: CompetitiveIntelFacts  # type: ignore[assignment]  # see agent_output.py
    recommendation: CompetitiveIntelRecommendation  # type: ignore[assignment]
