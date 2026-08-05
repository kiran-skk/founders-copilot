from typing import Protocol


class ScoringPolicy(Protocol):
    """How one segment's raw dimension scores combine into a total (docs/icp_scoring.md).

    `WeightedAveragePolicy` is the only implementation today. Named as its own
    abstraction so a future strategy (Bayesian, industry-specific weighting) can
    be swapped in without the Planner, the Agent Runner, or `ScoreCalculator`
    changing — no second implementation exists yet, this is not built ahead of need.
    """

    def calculate(
        self, dimension_scores: dict[str, int]
    ) -> tuple[float, dict[str, float]]:
        """Returns (total_score, weighted_contribution_per_dimension)."""
        ...


class WeightedAveragePolicy:
    """Current (only) ScoringPolicy: total = sum(raw_score * weight)."""

    def __init__(self, weights: dict[str, float]) -> None:
        self._weights = weights

    def calculate(self, dimension_scores: dict[str, int]) -> tuple[float, dict[str, float]]:
        contributions = {
            dimension: raw_score * self._weights[dimension]
            for dimension, raw_score in dimension_scores.items()
        }
        total = sum(contributions.values())
        return total, contributions
