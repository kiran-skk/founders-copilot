from pydantic import BaseModel, Field

from founders_copilot.shared.agent_output import AgentOutput

DIMENSIONS: tuple[str, ...] = (
    "pain_intensity",
    "product_fit",
    "market_accessibility",
    "competitive_whitespace",
    "willingness_to_pay_proxy",
)


class DimensionScore(BaseModel):
    """A single dimension judgment. Raw score and rationale only — no arithmetic
    is ever asked of the model (ADR-021)."""

    raw_score: int = Field(ge=0, le=100)
    rationale: str


class SegmentScoreInput(BaseModel):
    """One segment's raw per-dimension judgments — what the LLM actually produces."""

    segment_name: str
    pain_intensity: DimensionScore
    product_fit: DimensionScore
    market_accessibility: DimensionScore
    competitive_whitespace: DimensionScore
    willingness_to_pay_proxy: DimensionScore


class ICPRawFacts(BaseModel):
    segments: list[SegmentScoreInput] = Field(default_factory=list)


class ICPRawOutput(AgentOutput):
    """The LLM's actual output (Layer 2 in docs/icp_scoring.md): per-segment raw
    dimension judgments only. `recommendation` is unused — primary ICP selection
    is entirely deterministic (see `transform.py`), never the model's call.
    """

    facts: ICPRawFacts  # type: ignore[assignment]  # see agent_output.py


class ScoreBreakdownEntry(BaseModel):
    """A fully computed breakdown line. `weight` and `weighted_contribution` are
    code-computed (ADR-021) — never present in what the LLM produces."""

    dimension: str
    raw_score: int
    weight: float
    weighted_contribution: float
    rationale: str


class ScoredSegment(BaseModel):
    segment_name: str
    total_score: float
    breakdown: list[ScoreBreakdownEntry] = Field(default_factory=list)


class ICPFacts(BaseModel):
    scored_segments: list[ScoredSegment] = Field(default_factory=list)


class ICPRecommendation(BaseModel):
    primary_icp: str | None = None
    tie_break_triggered: bool = False
    rationale: str = ""


class ICPOutput(AgentOutput):
    """The final, persisted ICP Scoring output (Layer 1's result folded back into
    the standard AgentOutput shape) — docs/icp_scoring.md §8."""

    facts: ICPFacts  # type: ignore[assignment]  # see agent_output.py
    recommendation: ICPRecommendation  # type: ignore[assignment]
