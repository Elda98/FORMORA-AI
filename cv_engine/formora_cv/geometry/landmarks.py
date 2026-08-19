"""Squat-specific landmark extraction and per-keypoint confidence
classification.

This is the one place that couples "which of the 17 COCO keypoints does the
squat engine need" to the rest of the geometry engine — see
docs/KEYPOINT_SCHEMA.md for the full contract.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from ..config.squat_config import SquatConfig, DEFAULT_SQUAT_CONFIG
from ..inference.keypoints import Keypoint, PersonPose

REQUIRED_KEYPOINT_NAMES = (
    "left_shoulder",
    "right_shoulder",
    "left_hip",
    "right_hip",
    "left_knee",
    "right_knee",
    "left_ankle",
    "right_ankle",
)


class KeypointQuality(Enum):
    """Three-tier reliability classification for a single keypoint.

    GOOD: confidence >= keypoint_good_conf — safe to use directly.
    LOW_CONFIDENCE: between the invalid and good thresholds — usable, but
        callers should prefer a higher-confidence alternative (e.g. the
        other side of the body) when one exists, and should down-weight it
        in any aggregate quality signal.
    INVALID: below keypoint_invalid_conf, or the keypoint is missing
        entirely — never used in a calculation as if it were real data.
    """

    GOOD = "good"
    LOW_CONFIDENCE = "low_confidence"
    INVALID = "invalid"


@dataclass(frozen=True)
class SquatLandmarks:
    """The 8 keypoints the squat engine actually needs, pulled out of the
    full 17-keypoint PersonPose by name (never by index) — see
    docs/KEYPOINT_SCHEMA.md.
    """

    left_shoulder: Keypoint
    right_shoulder: Keypoint
    left_hip: Keypoint
    right_hip: Keypoint
    left_knee: Keypoint
    right_knee: Keypoint
    left_ankle: Keypoint
    right_ankle: Keypoint


def extract_squat_landmarks(person: PersonPose) -> SquatLandmarks:
    """Pull the 8 squat-relevant keypoints out of a PersonPose.

    Raises KeyError only if PersonPose itself is missing one of the
    required names entirely (should not happen for a real COCO-17 pose
    result — see docs/KEYPOINT_SCHEMA.md — this is a defensive check, not
    an expected runtime path).
    """
    values = {name: person.keypoint(name) for name in REQUIRED_KEYPOINT_NAMES}
    return SquatLandmarks(**values)


def classify_keypoint_quality(
    keypoint: Keypoint | None, config: SquatConfig = DEFAULT_SQUAT_CONFIG
) -> KeypointQuality:
    """Classify a single keypoint's reliability. A None keypoint (never
    detected) is always INVALID.
    """
    if keypoint is None:
        return KeypointQuality.INVALID
    if keypoint.confidence >= config.keypoint_good_conf:
        return KeypointQuality.GOOD
    if keypoint.confidence >= config.keypoint_invalid_conf:
        return KeypointQuality.LOW_CONFIDENCE
    return KeypointQuality.INVALID


def classify_landmarks_quality(
    landmarks: SquatLandmarks, config: SquatConfig = DEFAULT_SQUAT_CONFIG
) -> dict[str, KeypointQuality]:
    """Per-keypoint quality for all 8 squat landmarks in one call."""
    return {
        name: classify_keypoint_quality(getattr(landmarks, name), config)
        for name in REQUIRED_KEYPOINT_NAMES
    }


def usable_point(
    keypoint: Keypoint | None, config: SquatConfig = DEFAULT_SQUAT_CONFIG
) -> tuple[float, float] | None:
    """A keypoint's (x, y) if its quality is GOOD or LOW_CONFIDENCE, else
    None. This is the single gate between "raw keypoint" and "something a
    geometry calculation is allowed to use" — INVALID keypoints never reach
    angle/distance math, they just produce None results (see angles.py).
    """
    if classify_keypoint_quality(keypoint, config) == KeypointQuality.INVALID:
        return None
    return (keypoint.x, keypoint.y)


_QUALITY_RANK = {KeypointQuality.GOOD: 2, KeypointQuality.LOW_CONFIDENCE: 1, KeypointQuality.INVALID: 0}


def combine_quality(*qualities: KeypointQuality) -> KeypointQuality:
    """The worst (least reliable) of several qualities — used when a signal
    depends on multiple keypoints (e.g. a knee angle needs hip+knee+ankle):
    the signal is only as reliable as its weakest input.
    """
    return min(qualities, key=lambda q: _QUALITY_RANK[q])
