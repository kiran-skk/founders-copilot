from founders_copilot.agents.icp_scoring.scoring import ScoreCalculator
from founders_copilot.agents.icp_scoring.scoring_policy import WeightedAveragePolicy
from founders_copilot.agents.icp_scoring.weights import ICP_WEIGHTS

# Golden dataset (docs/icp_scoring.md-style regression fixture). Segment A's total
# is computed by hand against ICP_WEIGHTS (30/25/20/15/10):
#   90*.30 + 80*.25 + 60*.20 + 70*.15 + 50*.10 = 27 + 20 + 12 + 10.5 + 5 = 74.5
_SEGMENT_A = {
    "pain_intensity": 90,
    "product_fit": 80,
    "market_accessibility": 60,
    "competitive_whitespace": 70,
    "willingness_to_pay_proxy": 50,
}
# 50*.30 + 40*.25 + 40*.20 + 30*.15 + 30*.10 = 15 + 10 + 8 + 4.5 + 3 = 40.5
_SEGMENT_B = {
    "pain_intensity": 50,
    "product_fit": 40,
    "market_accessibility": 40,
    "competitive_whitespace": 30,
    "willingness_to_pay_proxy": 30,
}


def _calculator() -> ScoreCalculator:
    return ScoreCalculator(WeightedAveragePolicy(ICP_WEIGHTS))


def test_golden_dataset_total_and_winner() -> None:
    calc = _calculator()
    ranked = calc.score_segments({"Segment A": _SEGMENT_A, "Segment B": _SEGMENT_B})

    assert ranked[0].segment_name == "Segment A"
    assert ranked[0].total_score == 74.5
    assert ranked[1].total_score == 40.5
    assert calc.select_primary_icp(ranked) == "Segment A"


def test_weighted_contributions_match_manual_calculation() -> None:
    calc = _calculator()
    ranked = calc.score_segments({"Segment A": _SEGMENT_A})
    contributions = ranked[0].contributions

    assert contributions["pain_intensity"] == 27.0
    assert contributions["product_fit"] == 20.0
    assert contributions["market_accessibility"] == 12.0
    assert contributions["competitive_whitespace"] == 10.5
    assert contributions["willingness_to_pay_proxy"] == 5.0


def test_changing_weights_changes_score() -> None:
    default_total = _calculator().score_segments({"A": _SEGMENT_A})[0].total_score

    heavier_wtp_weights = dict(ICP_WEIGHTS)
    heavier_wtp_weights["willingness_to_pay_proxy"] = 0.50
    heavier_wtp_weights["pain_intensity"] = 0.10
    reweighted_calc = ScoreCalculator(WeightedAveragePolicy(heavier_wtp_weights))
    reweighted_total = reweighted_calc.score_segments({"A": _SEGMENT_A})[0].total_score

    assert reweighted_total != default_total


def test_equal_scores_trigger_tie_and_no_primary_icp() -> None:
    calc = _calculator()
    identical = {"pain_intensity": 70, "product_fit": 70, "market_accessibility": 70,
                 "competitive_whitespace": 70, "willingness_to_pay_proxy": 70}
    ranked = calc.score_segments({"Segment A": identical, "Segment B": dict(identical)})

    assert calc.detect_tie(ranked) is True
    assert calc.select_primary_icp(ranked) is None


def test_scores_within_tie_margin_are_treated_as_tied() -> None:
    calc = _calculator()
    a = dict(_SEGMENT_A)
    b = dict(_SEGMENT_A)
    b["willingness_to_pay_proxy"] -= 30  # small enough delta to land within the 5-point margin
    ranked = calc.score_segments({"A": a, "B": b})

    assert ranked[0].total_score - ranked[1].total_score < 5.0
    assert calc.detect_tie(ranked) is True
    assert calc.select_primary_icp(ranked) is None


def test_clear_winner_is_not_treated_as_tied() -> None:
    calc = _calculator()
    ranked = calc.score_segments({"Segment A": _SEGMENT_A, "Segment B": _SEGMENT_B})

    assert calc.detect_tie(ranked) is False
    assert calc.select_primary_icp(ranked) == "Segment A"


def test_confidence_ceiling_caps_at_lowest_source_confidence() -> None:
    calc = _calculator()
    # Research=95, Competitive Intel=60, Customer Discovery=90
    ceiling = calc.apply_confidence_ceiling(
        own_estimate=95, source_confidences=[95, 60, 90]
    )

    assert ceiling <= 60
    assert ceiling == 60


def test_confidence_ceiling_never_inflates_a_lower_own_estimate() -> None:
    calc = _calculator()
    ceiling = calc.apply_confidence_ceiling(own_estimate=40, source_confidences=[95, 90])

    assert ceiling == 40


def test_confidence_ceiling_with_no_sources_returns_own_estimate() -> None:
    calc = _calculator()
    assert calc.apply_confidence_ceiling(own_estimate=77, source_confidences=[]) == 77


def test_score_segments_returns_highest_first() -> None:
    calc = _calculator()
    ranked = calc.score_segments({"Segment B": _SEGMENT_B, "Segment A": _SEGMENT_A})

    assert [r.segment_name for r in ranked] == ["Segment A", "Segment B"]
