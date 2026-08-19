"""RULE layer: converts a MetricResult (measurement + data-quality
validity) into a RuleResult (GOOD / NEEDS_ATTENTION / NOT_ASSESSABLE)
against a calibrated threshold. Contains no measurement logic (that's
metrics.py) and no scoring/feedback logic (that's scoring.py / feedback.py).

Core invariant, enforced in one place (`_threshold_rule`): a MetricResult
with validity NOT_ASSESSABLE or INVALID ALWAYS produces
FormStatus.NOT_ASSESSABLE — never GOOD, never NEEDS_ATTENTION. Missing or
unreliable information is never converted into a negative judgment (see
docs/PHASE_03_RESULTS.md §Critical Boundaries).
"""

from __future__ import annotations

from ..config.form_config import FormConfig, DEFAULT_FORM_CONFIG
from .types import FormStatus, MetricResult, MetricValidity, RuleResult


def _threshold_rule(
    metric: MetricResult,
    threshold: float,
    lower_is_better: bool,
    label: str,
) -> RuleResult:
    if metric.validity in (MetricValidity.NOT_ASSESSABLE, MetricValidity.INVALID) or metric.value is None:
        return RuleResult(
            metric_name=metric.name,
            status=FormStatus.NOT_ASSESSABLE,
            value=metric.value,
            threshold=threshold,
            deviation=None,
            detail=f"{label}: not assessable ({metric.detail})",
        )

    if lower_is_better:
        met = metric.value <= threshold
        deviation = metric.value - threshold  # positive = exceeds threshold (worse)
    else:
        met = metric.value >= threshold
        deviation = threshold - metric.value  # positive = short of threshold (worse)

    status = FormStatus.GOOD if met else FormStatus.NEEDS_ATTENTION
    qualifier = " (low-confidence measurement)" if metric.validity == MetricValidity.LOW_CONFIDENCE else ""
    detail = f"{label}: {metric.value:.2f}{metric.unit} vs. target {threshold:.2f}{metric.unit}{qualifier}"

    return RuleResult(
        metric_name=metric.name, status=status, value=metric.value,
        threshold=threshold, deviation=deviation, detail=detail,
    )


def rule_depth(metric: MetricResult, config: FormConfig = DEFAULT_FORM_CONFIG) -> RuleResult:
    return _threshold_rule(metric, config.depth_target_knee_angle_deg, lower_is_better=True, label="Depth")


def rule_knee_alignment(metric: MetricResult, config: FormConfig = DEFAULT_FORM_CONFIG) -> RuleResult:
    return _threshold_rule(metric, config.knee_alignment_good_tolerance, lower_is_better=True, label="Knee alignment")


def rule_torso_control(metric: MetricResult, config: FormConfig = DEFAULT_FORM_CONFIG) -> RuleResult:
    return _threshold_rule(metric, config.torso_control_good_tolerance_deg, lower_is_better=True, label="Torso control")


def rule_symmetry(metric: MetricResult, config: FormConfig = DEFAULT_FORM_CONFIG) -> RuleResult:
    return _threshold_rule(metric, config.symmetry_good_tolerance_deg, lower_is_better=True, label="Symmetry")


def rule_depth_consistency(metric: MetricResult, config: FormConfig = DEFAULT_FORM_CONFIG) -> RuleResult:
    return _threshold_rule(metric, config.depth_consistency_good_stdev_deg, lower_is_better=True, label="Depth consistency")
