"""Squat depth normalization: converts raw pixel hip movement into a
scale-invariant "depth signal" that is comparable regardless of how close
the subject is to the camera or the video's resolution.

Approach (documented rationale — see docs/PHASE_02_RESULTS.md §Squat Depth
Signal for the full writeup and docs/SQUAT_CALIBRATION.md for the evidence
this was checked against real data):

1. Average the hip's vertical (y) pixel position over the first N frames of
   the clip to get a "standing" baseline. This assumes the clip begins at
   or near a standing position — a documented limitation (most exercise-
   demo clips do start standing; this is not always true and is a known
   Phase 2 constraint, not a hidden assumption).
2. Use the standing leg length (hip-to-ankle pixel distance) as the scale
   unit — leg length is a stable per-video, per-subject reference and is
   directly relevant to "how far down did the hip travel relative to the
   subject's own leg length," which is more meaningful than an arbitrary
   pixel count.
3. depth_signal = (current_hip_y - standing_hip_y) / standing_leg_length.
   0 at the standing baseline; positive and increasing as the subject
   descends (image y increases downward); a full deep squat is expected to
   land in roughly the 0.3-0.6 range for typical body proportions — this is
   confirmed against real measured data in the calibration notebook, not
   assumed.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .landmarks import SquatLandmarks, usable_point
from ..config.squat_config import SquatConfig, DEFAULT_SQUAT_CONFIG

Point = tuple[float, float]


def _midpoint(a: Point | None, b: Point | None) -> Point | None:
    """Average of two points, falling back to whichever single point is
    available (never fails just because one side is occluded)."""
    if a is not None and b is not None:
        return ((a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0)
    return a if a is not None else b


def hip_midpoint(landmarks: SquatLandmarks, config: SquatConfig = DEFAULT_SQUAT_CONFIG) -> Point | None:
    return _midpoint(
        usable_point(landmarks.left_hip, config), usable_point(landmarks.right_hip, config)
    )


def shoulder_midpoint(landmarks: SquatLandmarks, config: SquatConfig = DEFAULT_SQUAT_CONFIG) -> Point | None:
    return _midpoint(
        usable_point(landmarks.left_shoulder, config), usable_point(landmarks.right_shoulder, config)
    )


def ankle_midpoint(landmarks: SquatLandmarks, config: SquatConfig = DEFAULT_SQUAT_CONFIG) -> Point | None:
    return _midpoint(
        usable_point(landmarks.left_ankle, config), usable_point(landmarks.right_ankle, config)
    )


def leg_length(landmarks: SquatLandmarks, config: SquatConfig = DEFAULT_SQUAT_CONFIG) -> float | None:
    """Hip-to-ankle pixel distance, used as the per-video scale unit."""
    hip = hip_midpoint(landmarks, config)
    ankle = ankle_midpoint(landmarks, config)
    if hip is None or ankle is None:
        return None
    return math.hypot(ankle[0] - hip[0], ankle[1] - hip[1])


@dataclass(frozen=True)
class StandingReference:
    standing_hip_y: float
    scale: float  # standing leg length in pixels
    frames_used: int


def compute_standing_reference(
    landmarks_sequence: list[SquatLandmarks], config: SquatConfig = DEFAULT_SQUAT_CONFIG
) -> StandingReference | None:
    """Average the first `config.standing_reference_frames` USABLE frames
    (frames where both hip and ankle midpoints could be computed) to build
    the standing baseline. Returns None if fewer than 3 usable frames are
    found in that window — not enough data to trust a baseline.
    """
    hip_ys: list[float] = []
    scales: list[float] = []

    for landmarks in landmarks_sequence[: config.standing_reference_frames]:
        hip = hip_midpoint(landmarks, config)
        scale = leg_length(landmarks, config)
        if hip is not None and scale is not None and scale > 0:
            hip_ys.append(hip[1])
            scales.append(scale)

    if len(hip_ys) < 3:
        return None

    return StandingReference(
        standing_hip_y=sum(hip_ys) / len(hip_ys),
        scale=sum(scales) / len(scales),
        frames_used=len(hip_ys),
    )


def normalized_hip_depth(
    landmarks: SquatLandmarks,
    reference: StandingReference,
    config: SquatConfig = DEFAULT_SQUAT_CONFIG,
) -> float | None:
    """Scale-invariant depth signal for one frame. None if the hip can't be
    located this frame, or if the reference scale is degenerate.
    """
    if reference.scale <= 0:
        return None
    hip = hip_midpoint(landmarks, config)
    if hip is None:
        return None
    return (hip[1] - reference.standing_hip_y) / reference.scale
