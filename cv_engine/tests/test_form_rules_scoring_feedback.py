import pytest

from formora_cv.config.form_config import FormConfig
from formora_cv.form.types import FormStatus, MetricResult, MetricValidity, RuleResult
from formora_cv.form import rules as rules_mod
from formora_cv.form import feedback as feedback_mod
from formora_cv.form.scoring import aggregate_scores, component_score

TEST_CONFIG = FormConfig(
    depth_target_knee_angle_deg=100.0, depth_worst_case_knee_angle_deg=150.0,
    knee_alignment_good_tolerance=0.15, knee_alignment_worst_case=0.40,
    torso_control_good_tolerance_deg=15.0, torso_control_worst_case_deg=40.0,
    symmetry_good_tolerance_deg=8.0, symmetry_worst_case_deg=20.0,
    depth_consistency_good_stdev_deg=8.0, depth_consistency_worst_case_stdev_deg=20.0,
)


# --- rules.py ---


def test_rule_not_assessable_metric_never_becomes_a_judgment():
    metric = MetricResult("depth", None, MetricValidity.NOT_ASSESSABLE, "deg", "no data")
    result = rules_mod.rule_depth(metric, TEST_CONFIG)
    assert result.status == FormStatus.NOT_ASSESSABLE
    assert result.deviation is None


def test_rule_invalid_metric_never_becomes_a_judgment():
    metric = MetricResult("depth", None, MetricValidity.INVALID, "deg", "invalid")
    result = rules_mod.rule_depth(metric, TEST_CONFIG)
    assert result.status == FormStatus.NOT_ASSESSABLE


def test_rule_depth_good_when_meets_target():
    metric = MetricResult("depth", 90.0, MetricValidity.VALID, "deg", "")
    result = rules_mod.rule_depth(metric, TEST_CONFIG)
    assert result.status == FormStatus.GOOD
    assert result.deviation == pytest.approx(-10.0)


def test_rule_depth_needs_attention_when_shallow():
    metric = MetricResult("depth", 120.0, MetricValidity.VALID, "deg", "")
    result = rules_mod.rule_depth(metric, TEST_CONFIG)
    assert result.status == FormStatus.NEEDS_ATTENTION
    assert result.deviation == pytest.approx(20.0)


def test_rule_depth_boundary_exactly_at_threshold_is_good():
    metric = MetricResult("depth", 100.0, MetricValidity.VALID, "deg", "")
    result = rules_mod.rule_depth(metric, TEST_CONFIG)
    assert result.status == FormStatus.GOOD


def test_rule_knee_alignment_boundary_values():
    good = rules_mod.rule_knee_alignment(MetricResult("knee_alignment", 0.15, MetricValidity.VALID, "", ""), TEST_CONFIG)
    bad = rules_mod.rule_knee_alignment(MetricResult("knee_alignment", 0.1501, MetricValidity.VALID, "", ""), TEST_CONFIG)
    assert good.status == FormStatus.GOOD
    assert bad.status == FormStatus.NEEDS_ATTENTION


def test_rule_torso_control_and_symmetry_follow_same_pattern():
    torso_good = rules_mod.rule_torso_control(MetricResult("torso_control", 10.0, MetricValidity.VALID, "", ""), TEST_CONFIG)
    torso_bad = rules_mod.rule_torso_control(MetricResult("torso_control", 20.0, MetricValidity.VALID, "", ""), TEST_CONFIG)
    assert torso_good.status == FormStatus.GOOD
    assert torso_bad.status == FormStatus.NEEDS_ATTENTION

    sym_good = rules_mod.rule_symmetry(MetricResult("symmetry", 3.0, MetricValidity.VALID, "", ""), TEST_CONFIG)
    sym_bad = rules_mod.rule_symmetry(MetricResult("symmetry", 15.0, MetricValidity.VALID, "", ""), TEST_CONFIG)
    assert sym_good.status == FormStatus.GOOD
    assert sym_bad.status == FormStatus.NEEDS_ATTENTION


def test_rule_low_confidence_metric_still_produces_a_status():
    metric = MetricResult("depth", 90.0, MetricValidity.LOW_CONFIDENCE, "deg", "")
    result = rules_mod.rule_depth(metric, TEST_CONFIG)
    assert result.status == FormStatus.GOOD  # still judged, just noted as low-confidence in detail
    assert "low-confidence" in result.detail


# --- scoring.py ---


def test_component_score_full_marks_at_or_below_threshold():
    rule = RuleResult("depth", FormStatus.GOOD, 90.0, 100.0, -10.0, "")
    assert component_score(rule, TEST_CONFIG) == pytest.approx(100.0)


def test_component_score_zero_at_or_beyond_worst_case():
    rule = RuleResult("depth", FormStatus.NEEDS_ATTENTION, 160.0, 100.0, 60.0, "")
    assert component_score(rule, TEST_CONFIG) == pytest.approx(0.0)


def test_component_score_linear_falloff_midpoint():
    # halfway between threshold (100) and worst case (150) -> 50
    rule = RuleResult("depth", FormStatus.NEEDS_ATTENTION, 125.0, 100.0, 25.0, "")
    assert component_score(rule, TEST_CONFIG) == pytest.approx(50.0)


def test_component_score_none_for_not_assessable():
    rule = RuleResult("depth", FormStatus.NOT_ASSESSABLE, None, 100.0, None, "")
    assert component_score(rule, TEST_CONFIG) is None


def test_aggregate_scores_single_valid_metric():
    scores = {"depth": 80.0, "knee_alignment": None, "torso_control": None, "symmetry": None, "consistency": None}
    weights = {"depth": 1.0, "knee_alignment": 1.0, "torso_control": 1.0, "symmetry": 1.0, "consistency": 1.0}
    assert aggregate_scores(scores, weights) == pytest.approx(80.0)


def test_aggregate_scores_several_valid_metrics_weighted_average():
    scores = {"depth": 100.0, "knee_alignment": 50.0, "torso_control": None}
    weights = {"depth": 1.0, "knee_alignment": 1.0, "torso_control": 1.0}
    assert aggregate_scores(scores, weights) == pytest.approx(75.0)


def test_aggregate_scores_no_valid_metrics_returns_none():
    scores = {"depth": None, "knee_alignment": None}
    weights = {"depth": 1.0, "knee_alignment": 1.0}
    assert aggregate_scores(scores, weights) is None


def test_aggregate_scores_never_divides_by_zero():
    # all weights zero for the only valid metric -> defensively returns None, not a crash
    scores = {"depth": 80.0}
    weights = {"depth": 0.0}
    assert aggregate_scores(scores, weights) is None


def test_aggregate_scores_missing_metric_does_not_drag_score_down():
    # One perfect metric plus one missing metric should score 100, not be
    # penalized toward 50 as if the missing metric were a 0.
    scores = {"depth": 100.0, "knee_alignment": None}
    weights = {"depth": 1.0, "knee_alignment": 1.0}
    assert aggregate_scores(scores, weights) == pytest.approx(100.0)


# --- minimum-evidence gate (Phase 3 corrective pass) ---

_FIVE_COMPONENT_NAMES = ("depth", "knee_alignment", "torso_control", "symmetry", "consistency")
_FIVE_COMPONENT_WEIGHTS = {name: 1.0 for name in _FIVE_COMPONENT_NAMES}


def _scores_with_n_assessable(n_valid: int) -> dict[str, float | None]:
    return {name: (75.0 if i < n_valid else None) for i, name in enumerate(_FIVE_COMPONENT_NAMES)}


@pytest.mark.parametrize("n_valid", [5, 4, 3])
def test_aggregate_scores_minimum_evidence_gate_met_returns_numeric_score(n_valid):
    result = aggregate_scores(
        _scores_with_n_assessable(n_valid), _FIVE_COMPONENT_WEIGHTS, minimum_assessable_components=3
    )
    assert result == pytest.approx(75.0)


@pytest.mark.parametrize("n_valid", [2, 1, 0])
def test_aggregate_scores_minimum_evidence_gate_not_met_returns_not_available(n_valid):
    result = aggregate_scores(
        _scores_with_n_assessable(n_valid), _FIVE_COMPONENT_WEIGHTS, minimum_assessable_components=3
    )
    assert result is None  # NOT_AVAILABLE — not 0, not a partial average


def test_aggregate_scores_minimum_evidence_gate_is_evidence_sufficiency_not_a_penalty():
    # Below the gate, the result is None (NOT_AVAILABLE) -- the individual
    # assessable components are never silently converted into a 0 or
    # averaged down; they simply aren't enough evidence to report a number.
    below_gate = aggregate_scores(_scores_with_n_assessable(2), _FIVE_COMPONENT_WEIGHTS, minimum_assessable_components=3)
    at_gate = aggregate_scores(_scores_with_n_assessable(3), _FIVE_COMPONENT_WEIGHTS, minimum_assessable_components=3)
    assert below_gate is None
    assert at_gate == pytest.approx(75.0)  # same per-component value as below_gate would have averaged to


def test_aggregate_scores_default_minimum_preserves_prior_single_metric_behavior():
    # Default minimum_assessable_components=1 keeps "any one assessable
    # metric produces a score" for callers that don't opt into the gate —
    # matches test_aggregate_scores_single_valid_metric above.
    scores = {"depth": 80.0, "knee_alignment": None, "torso_control": None, "symmetry": None, "consistency": None}
    weights = {"depth": 1.0, "knee_alignment": 1.0, "torso_control": 1.0, "symmetry": 1.0, "consistency": 1.0}
    assert aggregate_scores(scores, weights) == pytest.approx(80.0)


# --- feedback.py ---


def test_build_feedback_item_none_for_not_assessable():
    rule = RuleResult("depth", FormStatus.NOT_ASSESSABLE, None, 100.0, None, "")
    item = feedback_mod.build_feedback_item(rule, MetricValidity.NOT_ASSESSABLE, reps_affected=0, total_reps=5)
    assert item is None


def test_build_feedback_item_needs_attention_has_positive_priority():
    rule = RuleResult("depth", FormStatus.NEEDS_ATTENTION, 120.0, 100.0, 20.0, "")
    item = feedback_mod.build_feedback_item(rule, MetricValidity.VALID, reps_affected=3, total_reps=6)
    assert item is not None
    assert item.status == FormStatus.NEEDS_ATTENTION
    assert item.priority_score > 0
    assert "120" in item.message


def test_build_feedback_item_good_has_zero_priority():
    rule = RuleResult("depth", FormStatus.GOOD, 90.0, 100.0, -10.0, "")
    item = feedback_mod.build_feedback_item(rule, MetricValidity.VALID, reps_affected=6, total_reps=6)
    assert item.priority_score == 0.0


def test_build_feedback_item_low_confidence_reduces_priority():
    rule = RuleResult("depth", FormStatus.NEEDS_ATTENTION, 120.0, 100.0, 20.0, "")
    valid_item = feedback_mod.build_feedback_item(rule, MetricValidity.VALID, reps_affected=3, total_reps=6)
    low_conf_item = feedback_mod.build_feedback_item(rule, MetricValidity.LOW_CONFIDENCE, reps_affected=3, total_reps=6)
    assert low_conf_item.priority_score < valid_item.priority_score


def test_select_focus_ranks_by_priority():
    low = feedback_mod.FeedbackItem("symmetry", FormStatus.NEEDS_ATTENTION, "minor issue", priority_score=1.0)
    high = feedback_mod.FeedbackItem("depth", FormStatus.NEEDS_ATTENTION, "major issue", priority_score=5.0)
    good = feedback_mod.FeedbackItem("torso_control", FormStatus.GOOD, "fine", priority_score=0.0)

    primary, secondary = feedback_mod.select_focus([low, high, good])
    assert primary.metric_name == "depth"
    assert secondary.metric_name == "symmetry"


def test_select_focus_never_returns_more_than_two():
    items = [
        feedback_mod.FeedbackItem(f"metric_{i}", FormStatus.NEEDS_ATTENTION, "issue", priority_score=float(i))
        for i in range(5)
    ]
    primary, secondary = feedback_mod.select_focus(items)
    assert primary is not None and secondary is not None
    assert primary.metric_name == "metric_4"
    assert secondary.metric_name == "metric_3"


def test_select_focus_handles_zero_issues():
    good_only = [feedback_mod.FeedbackItem("depth", FormStatus.GOOD, "fine", priority_score=0.0)]
    primary, secondary = feedback_mod.select_focus(good_only)
    assert primary is None
    assert secondary is None


def test_select_focus_handles_exactly_one_issue():
    items = [feedback_mod.FeedbackItem("depth", FormStatus.NEEDS_ATTENTION, "issue", priority_score=5.0)]
    primary, secondary = feedback_mod.select_focus(items)
    assert primary is not None
    assert secondary is None
