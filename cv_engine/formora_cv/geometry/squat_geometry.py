"""Combines the angle/normalization primitives into one per-frame signal
bundle for the squat exercise: left/right knee angle, left/right hip
angle, torso lean, a side-selected "primary" knee angle (with documented
side-selection strategy — see docs/DECISIONS.md), and the normalized depth
signal. This is the only module the squat state machine needs to import
from `geometry` — it never touches raw keypoints or angle math directly.
"""

from __future__ import annotations

from dataclasses import dataclass

from .angles import angle_at_point, angle_from_vertical
from .landmarks import SquatLandmarks, KeypointQuality, classify_keypoint_quality, combine_quality, usable_point
from .normalization import StandingReference, hip_midpoint, shoulder_midpoint, normalized_hip_depth
from ..config.squat_config import SquatConfig, DEFAULT_SQUAT_CONFIG


@dataclass(frozen=True)
class SquatFrameSignals:
    left_knee_angle: float | None
    right_knee_angle: float | None
    left_hip_angle: float | None
    right_hip_angle: float | None
    torso_angle: float | None

    # Side-selected signal fed to the state machine — see
    # docs/DECISIONS.md for the "prefer higher-confidence side, average if
    # tied" rationale.
    knee_angle: float | None
    knee_angle_side: str | None  # "left" | "right" | "both" | None
    knee_angle_quality: KeypointQuality

    depth_signal: float | None


def _side_quality(landmarks: SquatLandmarks, side: str, config: SquatConfig) -> KeypointQuality:
    if side == "left":
        points = (landmarks.left_hip, landmarks.left_knee, landmarks.left_ankle)
    else:
        points = (landmarks.right_hip, landmarks.right_knee, landmarks.right_ankle)
    return combine_quality(*(classify_keypoint_quality(p, config) for p in points))


def _select_knee_angle(
    left_angle: float | None,
    right_angle: float | None,
    left_quality: KeypointQuality,
    right_quality: KeypointQuality,
) -> tuple[float | None, str | None, KeypointQuality]:
    """Documented side-selection strategy: prefer the side whose supporting
    keypoints (hip/knee/ankle) have better quality; average the two angles
    when both sides are usable and equally reliable. This maximizes use of
    real signal (never discards a usable side) while being explicit that
    a lower-confidence side is only used as a fallback, not blended in
    against a clearly better side.
    """
    if left_angle is None and right_angle is None:
        return None, None, KeypointQuality.INVALID
    if left_angle is None:
        return right_angle, "right", right_quality
    if right_angle is None:
        return left_angle, "left", left_quality

    rank = {KeypointQuality.GOOD: 2, KeypointQuality.LOW_CONFIDENCE: 1, KeypointQuality.INVALID: 0}
    if rank[left_quality] > rank[right_quality]:
        return left_angle, "left", left_quality
    if rank[right_quality] > rank[left_quality]:
        return right_angle, "right", right_quality
    return (left_angle + right_angle) / 2.0, "both", left_quality


def compute_squat_frame_signals(
    landmarks: SquatLandmarks,
    config: SquatConfig = DEFAULT_SQUAT_CONFIG,
    standing_reference: StandingReference | None = None,
) -> SquatFrameSignals:
    left_hip_pt = usable_point(landmarks.left_hip, config)
    right_hip_pt = usable_point(landmarks.right_hip, config)
    left_knee_pt = usable_point(landmarks.left_knee, config)
    right_knee_pt = usable_point(landmarks.right_knee, config)
    left_ankle_pt = usable_point(landmarks.left_ankle, config)
    right_ankle_pt = usable_point(landmarks.right_ankle, config)
    left_shoulder_pt = usable_point(landmarks.left_shoulder, config)
    right_shoulder_pt = usable_point(landmarks.right_shoulder, config)

    left_knee_angle = angle_at_point(left_hip_pt, left_knee_pt, left_ankle_pt)
    right_knee_angle = angle_at_point(right_hip_pt, right_knee_pt, right_ankle_pt)
    left_hip_angle = angle_at_point(left_shoulder_pt, left_hip_pt, left_knee_pt)
    right_hip_angle = angle_at_point(right_shoulder_pt, right_hip_pt, right_knee_pt)

    shoulder_mid = shoulder_midpoint(landmarks, config)
    hip_mid = hip_midpoint(landmarks, config)
    torso_angle = angle_from_vertical(shoulder_mid, hip_mid)

    left_quality = _side_quality(landmarks, "left", config)
    right_quality = _side_quality(landmarks, "right", config)
    knee_angle, knee_side, knee_quality = _select_knee_angle(
        left_knee_angle, right_knee_angle, left_quality, right_quality
    )

    depth_signal = (
        normalized_hip_depth(landmarks, standing_reference, config)
        if standing_reference is not None
        else None
    )

    return SquatFrameSignals(
        left_knee_angle=left_knee_angle,
        right_knee_angle=right_knee_angle,
        left_hip_angle=left_hip_angle,
        right_hip_angle=right_hip_angle,
        torso_angle=torso_angle,
        knee_angle=knee_angle,
        knee_angle_side=knee_side,
        knee_angle_quality=knee_quality,
        depth_signal=depth_signal,
    )
