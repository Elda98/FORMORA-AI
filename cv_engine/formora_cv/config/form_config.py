"""Configuration for the Phase 3 form analysis layer.

Every threshold and weight used by form/rules.py, form/scoring.py, and
form/feedback.py lives here — never as a magic number inside logic code,
and never duplicated elsewhere (in particular: never re-declared as a
notebook-local object — `notebooks/05_form_analysis.ipynb` imports and uses
`DEFAULT_FORM_CONFIG` directly, so this file is the single authoritative
source of truth). Fields marked CALIBRATED were set from the real
calibration experiment in `notebooks/05_form_analysis.ipynb` and are applied
here directly, not left in a notebook-local override — see
`docs/FORM_CALIBRATION.md` for the evidence behind each value. Fields still
marked "unchanged placeholder" have not been recalibrated against real data
this phase (see `docs/FORM_CALIBRATION.md` Part E / `docs/FORM_ERROR_ANALYSIS.md`
for why) and are documented as such rather than silently presented as
evidence-backed.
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
    # CALIBRATED (corrective pass): just above the observed max (39.9 deg)
    # across 8 real reps; corrected from an initial 100 deg placeholder that
    # was trivially satisfied by every counted rep (Phase 2 never counts a
    # rep above 42 deg) — see docs/FORM_CALIBRATION.md §Depth target.
    depth_target_knee_angle_deg: float = 40.0
    # Knee angle at/above which depth scores 0 (the "worst case" reference
    # for continuous scoring) — a rep this shallow did not meaningfully
    # descend. CALIBRATED: Phase 2's own bottom-detection cutoff — a rep
    # literally cannot be counted beyond this, so it's the natural upper
    # bound for the scoring falloff (was 150 deg placeholder).
    depth_worst_case_knee_angle_deg: float = 42.0
    # Session-level depth CONSISTENCY: stdev (degrees) of per-rep minimum
    # knee angle at/below which consistency is GOOD. Unchanged placeholder
    # — no real multi-rep-with-variation example was observed this phase.
    depth_consistency_good_stdev_deg: float = 8.0
    depth_consistency_worst_case_stdev_deg: float = 20.0

    # --- Knee alignment rule (CALIBRATED: docs/FORM_CALIBRATION.md) ---
    # Mean |forward knee travel deviation| (leg-lengths) at/below which
    # alignment is GOOD. CALIBRATED: just above the observed max (~0.136)
    # across 8 real reps (was 0.15 placeholder).
    knee_alignment_good_tolerance: float = 0.16
    # Unchanged placeholder — no real rep approached this far end of the
    # scale, so it has not been recalibrated.
    knee_alignment_worst_case: float = 0.40

    # --- Torso control rule (CALIBRATED: docs/FORM_CALIBRATION.md) ---
    # Peak torso deviation from standing baseline (degrees) at/below which
    # torso control is GOOD. CALIBRATED: above the observed max (~25.7 deg)
    # for this loaded (racked/goblet kettlebell) squat exercise style;
    # corrected from an initial 15 deg placeholder that flagged 100% of
    # real reps as NEEDS_ATTENTION when actually run — see
    # docs/FORM_CALIBRATION.md §Torso control tolerance. Disclosed
    # limitation: calibrated only to avoid false-flagging observed GOOD
    # examples — no real example of genuinely poor torso control has been
    # used to confirm this threshold catches a real bad case (see
    # docs/FORM_ERROR_ANALYSIS.md §3).
    torso_control_good_tolerance_deg: float = 30.0
    # Placeholder, no real data observed near this range — was 40 deg,
    # widened alongside the good-tolerance correction to preserve headroom.
    torso_control_worst_case_deg: float = 50.0

    # --- Symmetry rule (CALIBRATED: docs/FORM_CALIBRATION.md) ---
    # Unchanged placeholders — see symmetry_camera_view_reliable below for
    # why the real observed values (43-44 deg) were NOT used to recalibrate
    # this threshold: they were judged an unreliable measurement, not a
    # genuine calibration data point.
    symmetry_good_tolerance_deg: float = 8.0
    symmetry_worst_case_deg: float = 20.0
    # --- Symmetry camera-view reliability gate (Phase 3 corrective pass) ---
    # Symmetry (mean |left-right knee-angle difference|) is only a
    # trustworthy measurement from a front-facing (or otherwise verified
    # bilateral-symmetric) camera view. This project's only calibrated/
    # supported view is side-or-near-side (docs/SQUAT_CALIBRATION.md Part
    # A), where the far leg's projection is foreshortened differently than
    # the near leg's. This is a REAL, OBSERVED artifact, not a hypothetical
    # one: the goblet-squat session's real symmetry values (43-44 deg) were
    # judged physically implausible for a two-handed symmetric lift and
    # overridden by manual review (docs/FORM_ERROR_ANALYSIS.md §4,
    # data/evaluation/form_ground_truth.csv). Passing
    # `symmetry_min_dual_side_fraction` (both legs simultaneously VISIBLE)
    # is necessary but NOT sufficient for the measurement to be reliable —
    # it only confirms both legs were seen, not that their projected angles
    # are comparable. Default False (symmetry is NOT_ASSESSABLE) until a
    # defensible per-session camera-view reliability signal is implemented;
    # this project does not invent one in this corrective pass.
    symmetry_camera_view_reliable: bool = False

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

    # --- Form Score evidence-sufficiency gate (Phase 3 corrective pass) ---
    # Minimum number of the 5 components (depth, knee_alignment,
    # torso_control, symmetry, consistency) that must be individually
    # assessable before `form_score` returns a number at all. Below this,
    # `form_score` is None (NOT_AVAILABLE) — a session with too little
    # measurable evidence should not produce a 0-100 number carrying the
    # same apparent authority as a fuller one. This is an
    # EVIDENCE-SUFFICIENCY gate, not a penalty: it does not change how any
    # individual component is scored, and NOT_ASSESSABLE components are
    # still excluded from the aggregate (never treated as 0) regardless of
    # this gate — see form/scoring.py::aggregate_scores.
    minimum_assessable_components: int = 3


DEFAULT_FORM_CONFIG = FormConfig()
