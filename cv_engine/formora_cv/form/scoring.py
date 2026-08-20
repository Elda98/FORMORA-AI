"""SCORING layer: converts RuleResults into a normalized 0-100 Form Score.
Contains no measurement or rule-threshold logic — only normalization and
aggregation.

Fairness guarantees (see docs/PHASE_03_RESULTS.md §Score Fairness,
required by the project brief §9):
  - A NOT_ASSESSABLE component is excluded from both the numerator and the
    denominator of the weighted average — it never silently drags the
    score down as if it were a 0.
  - If ZERO components are assessable, the aggregate is `None`
    ("NOT_AVAILABLE" at the SessionResult/product layer) — never 0.
  - Division by zero is structurally impossible: the denominator is built
    only from the weights of components that actually contributed a score.
"""

from __future__ import annotations

from .types import FormStatus, RuleResult
from ..config.form_config import FormConfig, DEFAULT_FORM_CONFIG

# Maps a metric name to its configured "worst case" reference value — the
# point at which its component score reaches 0. Threshold (the GOOD
# boundary, where score = 100) is read directly from RuleResult.threshold,
# so it's always the exact value the rule layer actually used.
_WORST_CASE_FIELD = {
    "depth": "depth_worst_case_knee_angle_deg",
    "knee_alignment": "knee_alignment_worst_case",
    "torso_control": "torso_control_worst_case_deg",
    "symmetry": "symmetry_worst_case_deg",
    "depth_consistency": "depth_consistency_worst_case_stdev_deg",
}


def component_score(rule: RuleResult, config: FormConfig = DEFAULT_FORM_CONFIG) -> float | None:
    """0-100 continuous score for one rule result. None if NOT_ASSESSABLE.

    100 at/below the GOOD threshold, falling off LINEARLY to 0 at the
    metric's configured worst-case reference value, clipped to [0, 100].
    A continuous falloff (rather than a binary 100/0) was chosen so the
    score is more informative than the pass/fail status alone — someone
    just past the threshold scores close to 100, not the same as someone
    far past it — while the underlying GOOD/NEEDS_ATTENTION status (shown
    alongside the score) remains the primary, simpler signal.
    """
    if rule.status == FormStatus.NOT_ASSESSABLE or rule.value is None or rule.threshold is None:
        return None

    worst_case_field = _WORST_CASE_FIELD.get(rule.metric_name)
    if worst_case_field is None:
        raise ValueError(f"No worst-case reference configured for metric {rule.metric_name!r}")
    worst_case = getattr(config, worst_case_field)

    if rule.value <= rule.threshold:
        return 100.0
    if rule.value >= worst_case:
        return 0.0

    span = worst_case - rule.threshold
    if span <= 0:
        return 0.0
    fraction_past = (rule.value - rule.threshold) / span
    return max(0.0, min(100.0, 100.0 * (1.0 - fraction_past)))


def aggregate_scores(
    scores: dict[str, float | None],
    weights: dict[str, float],
    minimum_assessable_components: int = 1,
) -> float | None:
    """Weighted average over only the non-None (assessable) entries.
    Returns None if every entry is None (no reliable metrics at all), OR if
    fewer than `minimum_assessable_components` entries are assessable —
    an evidence-sufficiency gate (see FormConfig.minimum_assessable_components),
    not a penalty: components that ARE assessable are still averaged
    exactly as before once the gate is met, and NOT_ASSESSABLE (None)
    components are never treated as 0 regardless of this gate. Default of
    1 preserves "any assessable metric produces a score" for callers that
    don't opt into the gate.
    """
    valid = {name: value for name, value in scores.items() if value is not None}
    if len(valid) < minimum_assessable_components:
        return None

    total_weight = sum(weights.get(name, 1.0) for name in valid)
    if total_weight <= 0:
        return None

    weighted_sum = sum(value * weights.get(name, 1.0) for name, value in valid.items())
    return weighted_sum / total_weight
