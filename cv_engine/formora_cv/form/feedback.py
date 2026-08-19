"""FEEDBACK layer: deterministic, template-based text generation from
RuleResults, plus prioritization into PRIMARY_FOCUS / SECONDARY_FOCUS.

Every message is generated from a template parametrized by the actual
measured value/threshold/deviation — never a generic motivational string,
and never anything not traceable to a RuleResult (project brief §11).
Language is restricted to movement-quality/technical terms; no medical,
safety, or injury-risk language anywhere (project brief §1, §13).
"""

from __future__ import annotations

from .types import FeedbackItem, FormStatus, MetricValidity, RuleResult

_TEMPLATES: dict[str, dict[FormStatus, str]] = {
    "depth": {
        FormStatus.NEEDS_ATTENTION: (
            "Try reaching the calibrated squat depth target. Minimum knee angle "
            "averaged {value:.0f} deg, short of the {threshold:.0f} deg target by {deviation:.0f} deg."
        ),
        FormStatus.GOOD: "Your squat depth reached the calibrated target.",
    },
    "knee_alignment": {
        FormStatus.NEEDS_ATTENTION: (
            "Focus on keeping your knee alignment more consistent during the descent. "
            "Average forward knee travel deviated {value:.2f} leg-lengths from your standing "
            "baseline, beyond the {threshold:.2f} leg-length target."
        ),
        FormStatus.GOOD: "Your knee position stayed within the calibrated alignment target.",
    },
    "torso_control": {
        FormStatus.NEEDS_ATTENTION: (
            "Try to keep your torso position more consistent through the movement. "
            "Peak torso deviation was {value:.0f} deg from your standing baseline, "
            "beyond the {threshold:.0f} deg target."
        ),
        FormStatus.GOOD: "Your torso position stayed controlled through the movement.",
    },
    "symmetry": {
        FormStatus.NEEDS_ATTENTION: (
            "Left/right knee angle differed by {value:.0f} deg on average during the movement, "
            "beyond the {threshold:.0f} deg target."
        ),
        FormStatus.GOOD: "Left/right movement stayed symmetric where assessable.",
    },
    "depth_consistency": {
        FormStatus.NEEDS_ATTENTION: (
            "Your squat depth varied across repetitions (standard deviation "
            "{value:.1f} deg, target within {threshold:.1f} deg)."
        ),
        FormStatus.GOOD: "Your depth stayed consistent across the set.",
    },
}

_VALIDITY_CONFIDENCE_WEIGHT = {
    MetricValidity.VALID: 1.0,
    MetricValidity.LOW_CONFIDENCE: 0.5,
    MetricValidity.NOT_ASSESSABLE: 0.0,
    MetricValidity.INVALID: 0.0,
}


def build_feedback_item(
    rule: RuleResult,
    validity: MetricValidity,
    reps_affected: int,
    total_reps: int,
) -> FeedbackItem | None:
    """None if NOT_ASSESSABLE (no feedback text is generated for missing
    information — a NOT_ASSESSABLE component is reported as N/A elsewhere,
    not narrated as an issue).
    """
    if rule.status == FormStatus.NOT_ASSESSABLE or rule.value is None or rule.threshold is None:
        return None

    template = _TEMPLATES.get(rule.metric_name, {}).get(rule.status)
    if template is None:
        return None

    message = template.format(value=rule.value, threshold=rule.threshold, deviation=rule.deviation or 0.0)

    # Priority is only meaningful for issues (NEEDS_ATTENTION); GOOD items
    # get priority 0 so they never outrank a real issue for PRIMARY/SECONDARY.
    if rule.status == FormStatus.NEEDS_ATTENTION:
        confidence_weight = _VALIDITY_CONFIDENCE_WEIGHT.get(validity, 0.0)
        deviation_magnitude = abs(rule.deviation) if rule.deviation is not None else 0.0
        rep_fraction = (reps_affected / total_reps) if total_reps > 0 else 0.0
        # Weighted combination: confidence gates the score (an unreliable
        # measurement should never outrank a reliable one), then deviation
        # magnitude and rep-coverage break ties among reliable issues.
        priority_score = confidence_weight * (1.0 + deviation_magnitude) * (1.0 + rep_fraction)
    else:
        priority_score = 0.0

    return FeedbackItem(metric_name=rule.metric_name, status=rule.status, message=message, priority_score=priority_score)


def select_focus(items: list[FeedbackItem]) -> tuple[FeedbackItem | None, FeedbackItem | None]:
    """PRIMARY_FOCUS and (optional) SECONDARY_FOCUS — the highest-priority
    NEEDS_ATTENTION items, never more than 2 (project brief §12: "do not
    overwhelm the user").
    """
    issues = sorted(
        (item for item in items if item.status == FormStatus.NEEDS_ATTENTION),
        key=lambda i: i.priority_score,
        reverse=True,
    )
    primary = issues[0] if len(issues) >= 1 else None
    secondary = issues[1] if len(issues) >= 2 else None
    return primary, secondary
