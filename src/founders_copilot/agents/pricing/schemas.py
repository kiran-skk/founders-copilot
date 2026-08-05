from pydantic import BaseModel, Field

from founders_copilot.shared.agent_output import AgentOutput


class PricingFacts(BaseModel):
    pricing_model: str
    comparable_price_points: list[str] = Field(default_factory=list)


class PricingRecommendation(BaseModel):
    recommended_price_point: str
    pricing_rationale: str


class PricingOutput(AgentOutput):
    """Pricing Agent's output (Phase 4)."""

    facts: PricingFacts  # type: ignore[assignment]  # see agent_output.py
    recommendation: PricingRecommendation  # type: ignore[assignment]
