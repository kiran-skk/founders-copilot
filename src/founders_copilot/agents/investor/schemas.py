from enum import StrEnum

from pydantic import BaseModel, Field

from founders_copilot.shared.agent_output import AgentOutput


class AlignmentLevel(StrEnum):
    """How closely Investor's independent read matches Founder Decision's
    commitment (ADR-023) — three-valued rather than a boolean so a partial
    alignment isn't forced into a false agree/disagree bit."""

    FULL = "full"
    PARTIAL = "partial"
    NONE = "none"


class InvestorFacts(BaseModel):
    capital_risks: list[str] = Field(default_factory=list)
    market_risks: list[str] = Field(default_factory=list)


class InvestorRecommendation(BaseModel):
    investment_read: str
    alignment: AlignmentLevel
    alignment_reasons: list[str] = Field(default_factory=list)


class InvestorOutput(AgentOutput):
    """Investor Agent's output (Phase 4, Milestone 8, ADR-023) — an
    independent investment-return read, not a ratification of Founder
    Decision's operating decision."""

    facts: InvestorFacts  # type: ignore[assignment]  # see agent_output.py
    recommendation: InvestorRecommendation  # type: ignore[assignment]
