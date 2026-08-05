from pydantic import BaseModel, Field

from founders_copilot.shared.agent_output import AgentOutput


class GTMStrategyFacts(BaseModel):
    gtm_motion: str
    key_channels: list[str] = Field(default_factory=list)


class GTMStrategyRecommendation(BaseModel):
    gtm_summary: str
    first_90_days: list[str] = Field(default_factory=list)


class GTMStrategyOutput(AgentOutput):
    """GTM Strategy Agent's output (Phase 4) — synthesizes ICP Scoring, Pricing,
    and Messaging into a single go-to-market plan; does not re-derive any of
    their underlying facts."""

    facts: GTMStrategyFacts  # type: ignore[assignment]  # see agent_output.py
    recommendation: GTMStrategyRecommendation  # type: ignore[assignment]
