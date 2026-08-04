from pydantic import BaseModel, Field

from founders_copilot.shared.agent_output import AgentOutput


class ProductFacts(BaseModel):
    product_summary: str
    core_features: list[str] = Field(default_factory=list)
    category: str


class ProductRecommendation(BaseModel):
    value_proposition: str
    differentiators: list[str] = Field(default_factory=list)


class ProductOutput(AgentOutput):
    """Product Agent's output (Phase 4). `facts` is what the product objectively
    is; `recommendation` is the more interpretive value-proposition framing —
    same facts/reasoning/recommendation split as Research (ADR-009)."""

    facts: ProductFacts  # type: ignore[assignment]  # intentional narrowing, see agent_output.py
    recommendation: ProductRecommendation  # type: ignore[assignment]
