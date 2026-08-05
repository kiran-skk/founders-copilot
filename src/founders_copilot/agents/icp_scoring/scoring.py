from dataclasses import dataclass
from typing import Final

from founders_copilot.agents.icp_scoring.scoring_policy import ScoringPolicy

# docs/icp_scoring.md §6. Segments within this margin are considered tied — no
# primary_icp is forced. Starting heuristic, tunable once real runs exist.
TIE_BREAK_MARGIN: Final[float] = 5.0


@dataclass(frozen=True)
class ScoredSegmentResult:
    segment_name: str
    total_score: float
    contributions: dict[str, float]


class ScoreCalculator:
    """The deterministic engine behind ICP Scoring (ADR-021, docs/icp_scoring.md).

    Pure Python, no LLM/Anthropic dependency — trivially unit-testable, and
    exercised with zero LLM code before the agent that calls it is ever written.
    """

    def __init__(self, policy: ScoringPolicy) -> None:
        self._policy = policy

    def score_segments(
        self, segments: dict[str, dict[str, int]]
    ) -> list[ScoredSegmentResult]:
        """Scores every segment and returns them ranked highest-first."""
        results = [
            ScoredSegmentResult(name, *self._policy.calculate(dimension_scores))
            for name, dimension_scores in segments.items()
        ]
        return sorted(results, key=lambda r: r.total_score, reverse=True)

    def detect_tie(self, ranked: list[ScoredSegmentResult]) -> bool:
        """True if the top two ranked segments are within TIE_BREAK_MARGIN."""
        if len(ranked) < 2:
            return False
        return (ranked[0].total_score - ranked[1].total_score) < TIE_BREAK_MARGIN

    def select_primary_icp(self, ranked: list[ScoredSegmentResult]) -> str | None:
        """None when there's nothing to rank, or when the top two are tied —
        callers should treat None as "no confident winner", not "first place"."""
        if not ranked or self.detect_tie(ranked):
            return None
        return ranked[0].segment_name

    def apply_confidence_ceiling(self, own_estimate: int, source_confidences: list[int]) -> int:
        """ICP's confidence can never exceed the lowest confidence among the
        source records it read (docs/icp_scoring.md §7) — synthesizing across
        uncertain inputs cannot manufacture certainty that wasn't there.
        """
        if not source_confidences:
            return own_estimate
        return min(own_estimate, min(source_confidences))
