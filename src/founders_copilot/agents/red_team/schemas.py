from typing import Literal

from pydantic import BaseModel, Field

from founders_copilot.shared.agent_output import AgentOutput
from founders_copilot.shared.enums import IssueSeverity


class Issue(BaseModel):
    target_region: str
    target_field: Literal["facts", "reasoning", "recommendation"]
    severity: IssueSeverity
    evidence: str
    suggested_reruns: list[str] = Field(default_factory=list)


class RedTeamFacts(BaseModel):
    issues_found: list[Issue] = Field(default_factory=list)


class RedTeamRecommendation(BaseModel):
    overall_verdict: str
    proceed_to_report: bool


class RedTeamOutput(AgentOutput):
    """Red Team Agent's output (Phase 4, Milestone 9, ADR-024/ADR-025) — findings
    only, never a revised output for another region."""

    facts: RedTeamFacts  # type: ignore[assignment]  # see agent_output.py
    recommendation: RedTeamRecommendation  # type: ignore[assignment]
