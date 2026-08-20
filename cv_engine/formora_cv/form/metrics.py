"""MEASUREMENT layer: pure measurement functions. No thresholds, no
GOOD/NEEDS_ATTENTION judgments — those belong to rules.py. This module
only answers "what did we measure, and how much do we trust it?"

Camera-view scope (documented, not hidden): all measurements here assume
a side or near-side camera view, consistent with docs/SQUAT_CALIBRATION.md
Part A. `knee_alignment` specifically measures SAGITTAL-PLANE (forward/
backward) knee travel relative to the ankle — NOT frontal-plane knee
valgus/varus (medial knee collapse), which requires a front-facing camera
that this project's calibration footage does not provide. `symmetry` is
gated NOT_ASSESSABLE by default on this same side/near-side view — see
`measure_symmetry` and `FormConfig.symmetry_camera_view_reliable` — because
visibility alone does not guarantee a reliable left/right measurement on
this camera angle. See docs/FORM_CALIBRATION.md and
docs/FORM_ERROR_ANALYSIS.md.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass

from ..config.form_config import FormConfig, DEFAULT_FORM_CONFIG
from ..exercises.squat.rep_counter import RepRecord
from ..exercises.squat.state_machine import SquatPhase
from ..geometry.landmarks import KeypointQuality, classify_keypoint_quality
from ..geometry.normalization import leg_length
from ..session.types import FrameSample
from .types import MetricResult, MetricValidity

Side = str  # "left" | "right"


# --- Dominant-side selection (shared by knee alignment) ---


def select_dominant_side(frames: list[FrameSample], config: FormConfig = DEFAULT_FORM_CONFIG) -> Side | None:
    """Pick whichever side (left/right) has more usable hip/knee/ankle
    data across the whole session, so knee-alignment measurement uses one
    consistent side rather than switching frame-to-frame. Mirrors the
    "prefer higher-confidence side" philosophy already used for the
    squat-phase knee angle (docs/DECISIONS.md D008).
    """
    left_good = right_good = 0
    for f in frames:
        if f.landmarks is None:
            continue
        for side, kps in (
            ("left", (f.landmarks.left_hip, f.landmarks.left_knee, f.landmarks.left_ankle)),
            ("right", (f.landmarks.right_hip, f.landmarks.right_knee, f.landmarks.right_ankle)),
        ):
            if all(classify_keypoint_quality(kp) != KeypointQuality.INVALID for kp in kps):
                if side == "left":
                    left_good += 1
                else:
                    right_good += 1

    if left_good == 0 and right_good == 0:
        return None
    return "left" if left_good >= right_good else "right"


@dataclass(frozen=True)
class AlignmentBaseline:
    side: Side
    baseline_offset: float  # (knee_x - ankle_x) / scale, averaged over the standing window
    scale: float  # fixed leg-length scale (pixels) from the same window
    frames_used: int


def compute_alignment_baseline(
    frames: list[FrameSample], config: FormConfig = DEFAULT_FORM_CONFIG
) -> AlignmentBaseline | None:
    side = select_dominant_side(frames, config)
    if side is None:
        return None

    offsets = []
    scales = []
    for f in frames[: config.baseline_reference_frames]:
        if f.landmarks is None:
            continue
        hip = getattr(f.landmarks, f"{side}_hip")
        knee = getattr(f.landmarks, f"{side}_knee")
        ankle = getattr(f.landmarks, f"{side}_ankle")
        if any(classify_keypoint_quality(kp) == KeypointQuality.INVALID for kp in (hip, knee, ankle)):
            continue
        scale = leg_length(f.landmarks)
        if scale is None or scale <= 0:
            continue
        offsets.append((knee.x - ankle.x) / scale)
        scales.append(scale)

    if len(offsets) < config.min_baseline_frames:
        return None

    return AlignmentBaseline(
        side=side,
        baseline_offset=statistics.mean(offsets),
        scale=statistics.mean(scales),
        frames_used=len(offsets),
    )


def measure_depth(rep: RepRecord, config: FormConfig = DEFAULT_FORM_CONFIG) -> MetricResult:
    """Reuses Phase 2's already-computed RepRecord.minimum_knee_angle —
    no new geometry, just a new interpretation of an existing measurement.
    """
    if rep.minimum_knee_angle is None:
        return MetricResult("depth", None, MetricValidity.INVALID, "deg", "no knee angle recorded for this rep")

    validity = MetricValidity.VALID
    detail = f"minimum knee angle {rep.minimum_knee_angle:.1f} deg"
    if "no_bottom_frame_recorded" in rep.detected_issues:
        validity = MetricValidity.LOW_CONFIDENCE
        detail += " (bottom frame not distinctly recorded)"
    if rep.average_confidence is not None and rep.average_confidence < config.low_confidence_avg_threshold:
        validity = MetricValidity.LOW_CONFIDENCE
        detail += f", low average confidence {rep.average_confidence:.2f}"
    elif rep.average_confidence is None:
        validity = MetricValidity.LOW_CONFIDENCE
        detail += ", no confidence data"

    return MetricResult("depth", rep.minimum_knee_angle, validity, "deg", detail, sample_count=1)


def measure_knee_alignment(
    rep_frames: list[FrameSample],
    baseline: AlignmentBaseline | None,
    config: FormConfig = DEFAULT_FORM_CONFIG,
) -> MetricResult:
    if baseline is None:
        return MetricResult("knee_alignment", None, MetricValidity.NOT_ASSESSABLE, "leg-lengths",
                             "no reliable standing baseline established for this session")

    deviations = []
    good_count = 0
    for f in rep_frames:
        if f.phase not in (SquatPhase.DESCENDING, SquatPhase.BOTTOM, SquatPhase.ASCENDING):
            continue
        if f.landmarks is None:
            continue
        hip = getattr(f.landmarks, f"{baseline.side}_hip")
        knee = getattr(f.landmarks, f"{baseline.side}_knee")
        ankle = getattr(f.landmarks, f"{baseline.side}_ankle")
        qualities = [classify_keypoint_quality(kp) for kp in (hip, knee, ankle)]
        if any(q == KeypointQuality.INVALID for q in qualities):
            continue
        if all(q == KeypointQuality.GOOD for q in qualities):
            good_count += 1
        offset = (knee.x - ankle.x) / baseline.scale
        deviations.append(offset - baseline.baseline_offset)

    if len(deviations) < config.min_frames_for_rep_metric:
        return MetricResult(
            "knee_alignment", None, MetricValidity.NOT_ASSESSABLE, "leg-lengths",
            f"only {len(deviations)} usable frames (need >= {config.min_frames_for_rep_metric})",
        )

    mean_abs_deviation = statistics.mean(abs(d) for d in deviations)
    validity = MetricValidity.VALID if good_count / len(deviations) >= config.good_quality_fraction else MetricValidity.LOW_CONFIDENCE
    detail = (
        f"mean |forward knee travel deviation| {mean_abs_deviation:.3f} leg-lengths "
        f"from standing baseline, side={baseline.side}, n={len(deviations)} frames"
    )
    return MetricResult("knee_alignment", mean_abs_deviation, validity, "leg-lengths", detail, sample_count=len(deviations))


def compute_torso_baseline(frames: list[FrameSample], config: FormConfig = DEFAULT_FORM_CONFIG) -> float | None:
    values = [
        f.signals.torso_angle
        for f in frames[: config.baseline_reference_frames]
        if f.signals is not None and f.signals.torso_angle is not None
    ]
    if len(values) < config.min_baseline_frames:
        return None
    return statistics.mean(values)


def measure_torso_control(
    rep_frames: list[FrameSample], baseline_torso_angle: float | None, config: FormConfig = DEFAULT_FORM_CONFIG
) -> MetricResult:
    if baseline_torso_angle is None:
        return MetricResult("torso_control", None, MetricValidity.NOT_ASSESSABLE, "deg",
                             "no reliable standing torso baseline established for this session")

    values = [
        f.signals.torso_angle
        for f in rep_frames
        if f.phase in (SquatPhase.DESCENDING, SquatPhase.BOTTOM, SquatPhase.ASCENDING)
        and f.signals is not None
        and f.signals.torso_angle is not None
    ]
    if len(values) < config.min_frames_for_rep_metric:
        return MetricResult(
            "torso_control", None, MetricValidity.NOT_ASSESSABLE, "deg",
            f"only {len(values)} usable frames (need >= {config.min_frames_for_rep_metric})",
        )

    peak_deviation = max(abs(v - baseline_torso_angle) for v in values)
    torso_range = max(values) - min(values)
    detail = (
        f"peak torso deviation {peak_deviation:.1f} deg from standing baseline "
        f"({baseline_torso_angle:.1f} deg), range across rep {torso_range:.1f} deg, n={len(values)} frames"
    )
    return MetricResult("torso_control", peak_deviation, MetricValidity.VALID, "deg", detail, sample_count=len(values))


def measure_symmetry(rep_frames: list[FrameSample], config: FormConfig = DEFAULT_FORM_CONFIG) -> MetricResult:
    """Only assessable when BOTH sides are reliably visible for a large
    enough fraction of the rep's frames — otherwise NOT_ASSESSABLE. Never
    invents a symmetry value from single-side data.

    Camera-view reliability gate (Phase 3 corrective pass): visibility
    alone is not sufficient. On a side/near-side camera view (this
    project's only calibrated/supported view), the far leg's projection is
    foreshortened differently than the near leg's, which can produce a
    left/right knee-angle difference large enough to look like a real
    NEEDS_ATTENTION issue even though both legs individually passed the
    visibility check — a real, observed artifact, not a hypothetical one
    (docs/FORM_ERROR_ANALYSIS.md §4). Unless `config.symmetry_camera_view_reliable`
    is explicitly True, symmetry is reported NOT_ASSESSABLE regardless of
    dual-side visibility — never presented as a confident measurement (or
    warning) the pipeline cannot actually stand behind on this view.
    """
    if not config.symmetry_camera_view_reliable:
        return MetricResult(
            "symmetry", None, MetricValidity.NOT_ASSESSABLE, "deg",
            "camera view not verified reliable for symmetry measurement "
            "(side/near-side projection can produce implausible left/right "
            "differences even when both legs are visible — see "
            "docs/FORM_ERROR_ANALYSIS.md); not a visibility issue",
        )

    movement_frames = [f for f in rep_frames if f.phase in (SquatPhase.DESCENDING, SquatPhase.BOTTOM, SquatPhase.ASCENDING)]
    if not movement_frames:
        return MetricResult("symmetry", None, MetricValidity.NOT_ASSESSABLE, "deg", "no movement-phase frames in this rep")

    dual_diffs = []
    for f in movement_frames:
        if f.signals is None:
            continue
        left, right = f.signals.left_knee_angle, f.signals.right_knee_angle
        if left is not None and right is not None:
            dual_diffs.append(abs(left - right))

    fraction_dual = len(dual_diffs) / len(movement_frames)
    if fraction_dual < config.symmetry_min_dual_side_fraction or len(dual_diffs) < config.min_frames_for_rep_metric:
        return MetricResult(
            "symmetry", None, MetricValidity.NOT_ASSESSABLE, "deg",
            f"only {fraction_dual*100:.0f}% of movement frames had both sides visible "
            f"(need >= {config.symmetry_min_dual_side_fraction*100:.0f}%) — camera view/occlusion insufficient",
        )

    mean_diff = statistics.mean(dual_diffs)
    validity = MetricValidity.VALID if fraction_dual >= config.symmetry_good_fraction else MetricValidity.LOW_CONFIDENCE
    detail = f"mean |left-right knee angle difference| {mean_diff:.1f} deg, {fraction_dual*100:.0f}% dual-side frames, n={len(dual_diffs)}"
    return MetricResult("symmetry", mean_diff, validity, "deg", detail, sample_count=len(dual_diffs))


def measure_depth_consistency(reps: list[RepRecord], config: FormConfig = DEFAULT_FORM_CONFIG) -> MetricResult:
    """Session-level: spread of minimum knee angle across all reps."""
    values = [r.minimum_knee_angle for r in reps if r.minimum_knee_angle is not None]
    if len(values) < config.min_reps_for_consistency:
        return MetricResult(
            "depth_consistency", None, MetricValidity.NOT_ASSESSABLE, "deg",
            f"only {len(values)} reps with depth data (need >= {config.min_reps_for_consistency})",
        )
    spread = statistics.stdev(values) if len(values) > 1 else 0.0
    detail = f"stdev of minimum knee angle across {len(values)} reps: {spread:.1f} deg (values: {[round(v,1) for v in values]})"
    return MetricResult("depth_consistency", spread, MetricValidity.VALID, "deg", detail, sample_count=len(values))
