"""Top-level orchestration: MEASUREMENT -> RULE -> SCORE -> FEEDBACK,
consuming Phase 2's RepRecord + Phase 1/2's per-frame trace
(session.types.SessionRawData) and producing the stable SessionResult
product-output contract.

This is the only module in form/ that knows about all four layers at
once; metrics/rules/scoring/feedback each stay ignorant of the others.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass

from ..config.form_config import FormConfig, DEFAULT_FORM_CONFIG
from ..session.types import FrameSample, SessionRawData
from . import feedback as feedback_mod
from . import metrics as metrics_mod
from . import rules as rules_mod
from .scoring import aggregate_scores, component_score
from .types import FormStatus, MetricValidity, RepAnalysis, SessionResult

_COMPONENT_NAMES = ("depth", "knee_alignment", "torso_control", "symmetry")


@dataclass
class _RepComputation:
    analysis: RepAnalysis
    validities: dict[str, MetricValidity]


def _analyze_rep(
    rep,
    rep_frames: list[FrameSample],
    alignment_baseline,
    torso_baseline,
    config: FormConfig,
) -> _RepComputation:
    depth_metric = metrics_mod.measure_depth(rep, config)
    knee_metric = metrics_mod.measure_knee_alignment(rep_frames, alignment_baseline, config)
    torso_metric = metrics_mod.measure_torso_control(rep_frames, torso_baseline, config)
    symmetry_metric = metrics_mod.measure_symmetry(rep_frames, config)

    depth_rule = rules_mod.rule_depth(depth_metric, config)
    knee_rule = rules_mod.rule_knee_alignment(knee_metric, config)
    torso_rule = rules_mod.rule_torso_control(torso_metric, config)
    symmetry_rule = rules_mod.rule_symmetry(symmetry_metric, config)

    observations = [
        rule.detail
        for rule in (depth_rule, knee_rule, torso_rule, symmetry_rule)
        if rule.status == FormStatus.NEEDS_ATTENTION
    ]

    analysis = RepAnalysis(
        rep_number=rep.rep_number,
        depth=depth_rule,
        knee_alignment=knee_rule,
        torso_control=torso_rule,
        symmetry=symmetry_rule,
        technical_confidence=rep.average_confidence,
        observations=observations,
    )
    validities = {
        "depth": depth_metric.validity,
        "knee_alignment": knee_metric.validity,
        "torso_control": torso_metric.validity,
        "symmetry": symmetry_metric.validity,
    }
    return _RepComputation(analysis=analysis, validities=validities)


def _session_component_feedback(
    component: str, rep_computations: list[_RepComputation], total_reps: int
) -> feedback_mod.FeedbackItem | None:
    needs_attention = [
        (getattr(rc.analysis, component), rc.validities[component])
        for rc in rep_computations
        if getattr(rc.analysis, component).status == FormStatus.NEEDS_ATTENTION
    ]
    if needs_attention:
        worst_rule, worst_validity = max(
            needs_attention, key=lambda pair: abs(pair[0].deviation) if pair[0].deviation is not None else 0.0
        )
        return feedback_mod.build_feedback_item(
            worst_rule, worst_validity, reps_affected=len(needs_attention), total_reps=total_reps
        )

    good = [
        (getattr(rc.analysis, component), rc.validities[component])
        for rc in rep_computations
        if getattr(rc.analysis, component).status == FormStatus.GOOD
    ]
    if good:
        rule, validity = good[0]
        return feedback_mod.build_feedback_item(rule, validity, reps_affected=len(good), total_reps=total_reps)
    return None


def analyze_session(
    data: SessionRawData, config: FormConfig = DEFAULT_FORM_CONFIG, exercise: str = "squat"
) -> SessionResult:
    alignment_baseline = metrics_mod.compute_alignment_baseline(data.frames, config)
    torso_baseline = metrics_mod.compute_torso_baseline(data.frames, config)

    rep_computations = [
        _analyze_rep(rep, data.frames_for_rep(rep), alignment_baseline, torso_baseline, config)
        for rep in data.reps
    ]
    rep_results = [rc.analysis for rc in rep_computations]

    # Session-level consistency (not per-rep).
    consistency_metric = metrics_mod.measure_depth_consistency(data.reps, config)
    consistency_rule = rules_mod.rule_depth_consistency(consistency_metric, config)

    # Session-level component scores: mean of per-rep scores for the 4
    # rep-level components, plus the standalone consistency score.
    component_scores: dict[str, float | None] = {}
    for name in _COMPONENT_NAMES:
        rep_scores = [component_score(getattr(rc.analysis, name), config) for rc in rep_computations]
        valid_scores = [s for s in rep_scores if s is not None]
        component_scores[name] = statistics.mean(valid_scores) if valid_scores else None
    component_scores["consistency"] = component_score(consistency_rule, config)

    form_score = aggregate_scores(
        component_scores, config.component_weights, config.minimum_assessable_components
    )

    feedback_items: list[feedback_mod.FeedbackItem] = []
    for name in _COMPONENT_NAMES:
        item = _session_component_feedback(name, rep_computations, len(data.reps))
        if item is not None:
            feedback_items.append(item)
    consistency_item = feedback_mod.build_feedback_item(
        consistency_rule, consistency_metric.validity,
        reps_affected=len(data.reps) if consistency_rule.status != FormStatus.NOT_ASSESSABLE else 0,
        total_reps=len(data.reps),
    )
    if consistency_item is not None:
        feedback_items.append(consistency_item)

    primary_focus, secondary_focus = feedback_mod.select_focus(feedback_items)

    confidences = [rc.analysis.technical_confidence for rc in rep_computations if rc.analysis.technical_confidence is not None]
    session_confidence = statistics.mean(confidences) if confidences else None

    return SessionResult(
        exercise=exercise,
        total_reps=data.rep_count,
        analyzed_reps=len(rep_results),
        form_score=form_score,
        component_scores=component_scores,
        primary_focus=primary_focus,
        secondary_focus=secondary_focus,
        feedback=feedback_items,
        confidence=session_confidence,
        rep_results=rep_results,
    )
