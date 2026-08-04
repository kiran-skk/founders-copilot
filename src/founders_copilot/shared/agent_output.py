from typing import Any

from pydantic import BaseModel, Field

from founders_copilot.shared.enums import AgentStatus


class ReasoningStep(BaseModel):
    """One inferential step. Kept granular so Red Team can attack a single step
    rather than a whole paragraph (Phase 6 refinement to ADR-009)."""

    statement: str
    evidence: list[str] = Field(default_factory=list)
    confidence: int = Field(ge=0, le=100)


class AgentOutput(BaseModel):
    """Base contract every agent's output extends (Phase 4/5, ADR-009, ADR-011).

    Concrete agents (from Milestone 3 onward) narrow `facts` and `recommendation`
    to their own typed models by overriding the field with a `BaseModel` subclass
    and a `# type: ignore[assignment]` — mypy's invariant-attribute check doesn't
    special-case this (correct and standard) Pydantic pattern. See
    `agents/research/schemas.py` for the reference example.
    """

    status: AgentStatus
    confidence: int = Field(ge=0, le=100)
    confidence_reason: str
    assumptions: list[str] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)
    source_versions: dict[str, int] = Field(default_factory=dict)

    facts: dict[str, Any] = Field(default_factory=dict)
    reasoning: list[ReasoningStep] = Field(default_factory=list)
    recommendation: dict[str, Any] = Field(default_factory=dict)
