from pydantic import BaseModel, Field

from founders_copilot.shared.agent_output import AgentOutput


class FounderDecisionFacts(BaseModel):
    required_capabilities: list[str] = Field(default_factory=list)


class FounderDecisionRecommendation(BaseModel):
    decision: str
    why: list[str] = Field(default_factory=list)
    expected_upside: str
    expected_downside: str
    decision_horizon: str
    revisit_if: list[str] = Field(default_factory=list)


class FounderDecisionOutput(AgentOutput):
    """Founder Decision Agent's output (Phase 4, Milestone 8, ADR-023) — an
    operating decision record, not a hedge: what to commit to, why, and what
    would trigger revisiting it."""

    facts: FounderDecisionFacts  # type: ignore[assignment]  # see agent_output.py
    recommendation: FounderDecisionRecommendation  # type: ignore[assignment]
