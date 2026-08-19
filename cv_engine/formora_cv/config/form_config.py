"""Configuration for the Phase 3 form analysis layer.

Every threshold and weight used by form/rules.py, form/scoring.py, and
form/feedback.py lives here — never as a magic number inside logic code.
Fields marked CALIBRATED were set from the real calibration experiment in
`notebooks/05_form_analysis.ipynb`; see `docs/FORM_CALIBRATION.md` for the
evidence behind each value. Placeholder values (documented as such) are
used only until that notebook runs — this module is written once, then
its defaults are revised in place after calibration, mirroring the Phase 2
workflow (docs/SQUAT_CALIBRATION.md).
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class FormConfig:
    # --- Data-sufficiency gates (MetricValidity) ---
    # Minimum frames within a rep's movement phases required to trust a
    # per-rep metric at all; below this, the metric is NOT_ASSESSABLE
    # regardless of confidence.
    min_frames_for_rep_metric: int = 5
    # Frames used to build session-level baselines (knee-ankle offset,
    # torso angle) — reuses the same window-size philosophy as
    # SquatConfig.standing_reference_frames but is a separate parameter
    # since the form layer's baselines are computed independently (not
    # from Phase 2's StandingReference object) — see form/metrics.py.
    baseline_reference_frames: int = 15
    min_baseline_frames: int = 3
    # Fraction of a metric's contributing frames that must be GOOD quality
    # (not just LOW_CONFIDENCE) for the metric's own validity to be VALID
    # rather than LOW_CONFIDENCE.
    good_quality_fraction: float = 0.7
    # Mean keypoint confidence (RepRecord.average_confidence) below which
    # a metric downgrades to LOW_CONFIDENCE. Reuses SquatConfig's 0.5 cutoff.
    low_confidence_avg_threshold: float = 0.5

    # --- Symmetry assessability (see form/metrics.py measure_symmetry) ---
    # Fraction of a rep's movement-phase frames that must have BOTH left
    # and right knee angle usable for symmetry to be assessable at all.
    # CALIBRATED: see docs/FORM_CALIBRATION.md §Symmetry assessability.
    symmetry_min_dual_side_fraction: float = 0.5
    # Fraction (of dual-visible frames) needed for VALID (vs LOW_CONFIDENCE).
    symmetry_good_fraction: float = 0.8

    # --- Session-level consistency ---
    min_reps_for_consistency: int = 3

    # --- Depth rule (CALIBRATED: docs/FORM_CALIBRATION.md §Depth target) ---
    # Knee angle (degrees) at/below which depth is considered GOOD. This is
    # intentionally distinct from SquatConfig.bottom_knee_angle_deg (which
    # only detects "a rep happened") — see docs/PHASE_03_RESULTS.md for why
    # a separate, stricter/more-meaningful target is needed here.
    depth_target_knee_angle_deg: float = 100.0
    # Knee angle at/above which depth scores 0 (the "worst case" reference
    # for continuous scoring) — a rep this shallow did not meaningfully
    # descend.
    depth_worst_case_knee_angle_deg: float = 150.0
    # Session-level depth CONSISTENCY: stdev (degrees) of per-rep minimum
    # knee angle at/below which consistency is GOOD.
    depth_consistency_good_stdev_deg: float = 8.0
    depth_consistency_worst_case_stdev_deg: float = 20.0

    # --- Knee alignment rule (CALIBRATED: docs/FORM_CALIBRATION.md) ---
    # Mean |forward knee travel deviation| (leg-lengths) at/below which
    # alignment is GOOD.
    knee_alignment_good_tolerance: float = 0.15
    knee_alignment_worst_case: float = 0.40

    # --- Torso control rule (CALIBRATED: docs/FORM_CALIBRATION.md) ---
    # Peak torso deviation from standing baseline (degrees) at/below which
    # torso control is GOOD.
    torso_control_good_tolerance_deg: float = 15.0
    torso_control_worst_case_deg: float = 40.0

    # --- Symmetry rule (CALIBRATED: docs/FORM_CALIBRATION.md) ---
    symmetry_good_tolerance_deg: float = 8.0
    symmetry_worst_case_deg: float = 20.0

    # --- Form score weighting ---
    # Equal weighting among ASSESSABLE components is the chosen default —
    # see docs/PHASE_03_RESULTS.md §Form Score for the alternatives
    # considered and why equal weighting was selected (no evidence base
    # exists yet to justify weighting one component's importance over
    # another; equal weighting is the simplest, least biased default).
    component_weights: dict = field(
        default_factory=lambda: {
            "depth": 1.0,
            "knee_alignment": 1.0,
            "torso_control": 1.0,
            "symmetry": 1.0,
            "consistency": 1.0,
        }
    )

    # --- Feedback prioritization ---
    # Weight given to (confidence, deviation magnitude, reps affected) when
    # ranking NEEDS_ATTENTION issues for PRIMARY/SECONDARY focus selection.
    # See form/feedback.py.
    max_feedback_items: int = 2  # PRIMARY + SECONDARY only, per project spec


DEFAULT_FORM_CONFIG = FormConfig()
