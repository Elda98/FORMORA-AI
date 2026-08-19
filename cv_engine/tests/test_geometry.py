import pytest

from formora_cv.inference.keypoints import Keypoint
from formora_cv.geometry.angles import angle_at_point, angle_from_vertical
from formora_cv.geometry.landmarks import (
    SquatLandmarks,
    KeypointQuality,
    classify_keypoint_quality,
    classify_landmarks_quality,
    combine_quality,
    usable_point,
)
from formora_cv.geometry.normalization import (
    hip_midpoint,
    shoulder_midpoint,
    ankle_midpoint,
    leg_length,
    compute_standing_reference,
    normalized_hip_depth,
    StandingReference,
)
from formora_cv.geometry.smoothing import MovingAverageSmoother
from formora_cv.geometry.squat_geometry import compute_squat_frame_signals
from formora_cv.config.squat_config import SquatConfig


# --- angles.py ---


def test_angle_at_point_right_angle():
    assert angle_at_point((0, 1), (0, 0), (1, 0)) == pytest.approx(90.0)


def test_angle_at_point_straight_line():
    assert angle_at_point((0, -1), (0, 0), (0, 1)) == pytest.approx(180.0)


def test_angle_at_point_zero_angle():
    # A, B, C such that BA and BC point the same direction -> 0 degrees
    assert angle_at_point((1, 0), (0, 0), (2, 0)) == pytest.approx(0.0)


def test_angle_at_point_missing_point_returns_none():
    assert angle_at_point(None, (0, 0), (1, 0)) is None
    assert angle_at_point((0, 0), None, (1, 0)) is None
    assert angle_at_point((0, 0), (1, 0), None) is None


def test_angle_at_point_zero_length_vector_returns_none():
    # B == A -> BA is a zero vector
    assert angle_at_point((0, 0), (0, 0), (1, 0)) is None
    # B == C -> BC is a zero vector
    assert angle_at_point((1, 0), (0, 0), (0, 0)) is None


def test_angle_at_point_obtuse_angle():
    # 45-degree-ish knee bend check
    angle = angle_at_point((0, 0), (0, 1), (1, 2))
    assert 100 < angle < 150


def test_angle_from_vertical_perfectly_vertical():
    assert angle_from_vertical((0, 0), (0, 10)) == pytest.approx(0.0)


def test_angle_from_vertical_horizontal():
    assert angle_from_vertical((0, 0), (10, 0)) == pytest.approx(90.0)


def test_angle_from_vertical_missing_point_returns_none():
    assert angle_from_vertical(None, (0, 10)) is None


def test_angle_from_vertical_zero_length_returns_none():
    assert angle_from_vertical((5, 5), (5, 5)) is None


# --- landmarks.py ---


def test_classify_keypoint_quality_tiers():
    config = SquatConfig()
    good = Keypoint(x=1, y=1, confidence=0.9)
    low = Keypoint(x=1, y=1, confidence=0.3)
    invalid = Keypoint(x=1, y=1, confidence=0.05)

    assert classify_keypoint_quality(good, config) == KeypointQuality.GOOD
    assert classify_keypoint_quality(low, config) == KeypointQuality.LOW_CONFIDENCE
    assert classify_keypoint_quality(invalid, config) == KeypointQuality.INVALID
    assert classify_keypoint_quality(None, config) == KeypointQuality.INVALID


def test_classify_keypoint_quality_boundary_values():
    config = SquatConfig(keypoint_good_conf=0.5, keypoint_invalid_conf=0.15)
    exactly_good = Keypoint(x=0, y=0, confidence=0.5)
    exactly_invalid_boundary = Keypoint(x=0, y=0, confidence=0.15)
    just_below_invalid = Keypoint(x=0, y=0, confidence=0.1499)

    assert classify_keypoint_quality(exactly_good, config) == KeypointQuality.GOOD
    assert classify_keypoint_quality(exactly_invalid_boundary, config) == KeypointQuality.LOW_CONFIDENCE
    assert classify_keypoint_quality(just_below_invalid, config) == KeypointQuality.INVALID


def test_combine_quality_returns_worst():
    assert combine_quality(KeypointQuality.GOOD, KeypointQuality.GOOD) == KeypointQuality.GOOD
    assert combine_quality(KeypointQuality.GOOD, KeypointQuality.LOW_CONFIDENCE) == KeypointQuality.LOW_CONFIDENCE
    assert combine_quality(KeypointQuality.GOOD, KeypointQuality.INVALID) == KeypointQuality.INVALID
    assert combine_quality(KeypointQuality.LOW_CONFIDENCE, KeypointQuality.LOW_CONFIDENCE) == KeypointQuality.LOW_CONFIDENCE


def test_usable_point_invalid_returns_none():
    config = SquatConfig()
    invalid_kp = Keypoint(x=5, y=5, confidence=0.01)
    assert usable_point(invalid_kp, config) is None
    assert usable_point(None, config) is None


def test_usable_point_good_and_low_confidence_return_coords():
    config = SquatConfig()
    good_kp = Keypoint(x=5, y=7, confidence=0.9)
    low_kp = Keypoint(x=3, y=2, confidence=0.3)
    assert usable_point(good_kp, config) == (5, 7)
    assert usable_point(low_kp, config) == (3, 2)


def _make_landmarks(confidence=0.9) -> SquatLandmarks:
    """Synthetic standing-pose landmarks: straight legs, upright torso."""
    return SquatLandmarks(
        left_shoulder=Keypoint(x=90, y=100, confidence=confidence),
        right_shoulder=Keypoint(x=110, y=100, confidence=confidence),
        left_hip=Keypoint(x=90, y=200, confidence=confidence),
        right_hip=Keypoint(x=110, y=200, confidence=confidence),
        left_knee=Keypoint(x=90, y=300, confidence=confidence),
        right_knee=Keypoint(x=110, y=300, confidence=confidence),
        left_ankle=Keypoint(x=90, y=400, confidence=confidence),
        right_ankle=Keypoint(x=110, y=400, confidence=confidence),
    )


def test_classify_landmarks_quality_all_good():
    landmarks = _make_landmarks(confidence=0.9)
    qualities = classify_landmarks_quality(landmarks, SquatConfig())
    assert all(q == KeypointQuality.GOOD for q in qualities.values())
    assert set(qualities.keys()) == {
        "left_shoulder", "right_shoulder", "left_hip", "right_hip",
        "left_knee", "right_knee", "left_ankle", "right_ankle",
    }


# --- normalization.py ---


def test_hip_midpoint_averages_both_sides():
    landmarks = _make_landmarks()
    mid = hip_midpoint(landmarks, SquatConfig())
    assert mid == pytest.approx((100, 200))


def test_hip_midpoint_falls_back_to_single_side_when_other_invalid():
    landmarks = _make_landmarks()
    landmarks = landmarks.__class__(
        **{**landmarks.__dict__, "right_hip": Keypoint(x=999, y=999, confidence=0.01)}
    )
    mid = hip_midpoint(landmarks, SquatConfig())
    assert mid == pytest.approx((90, 200))  # only left hip usable


def test_leg_length_positive_for_standing_pose():
    landmarks = _make_landmarks()
    length = leg_length(landmarks, SquatConfig())
    assert length == pytest.approx(200.0)  # hip y=200 to ankle y=400, same x


def test_compute_standing_reference_from_synthetic_sequence():
    config = SquatConfig(standing_reference_frames=5)
    sequence = [_make_landmarks() for _ in range(10)]
    ref = compute_standing_reference(sequence, config)
    assert ref is not None
    assert ref.standing_hip_y == pytest.approx(200.0)
    assert ref.scale == pytest.approx(200.0)
    assert ref.frames_used == 5


def test_compute_standing_reference_insufficient_data_returns_none():
    config = SquatConfig(standing_reference_frames=5)
    # Only 2 usable frames (rest fully invalid) -> below the 3-frame minimum
    invalid_landmarks = SquatLandmarks(
        **{k: Keypoint(x=0, y=0, confidence=0.01) for k in _make_landmarks().__dict__}
    )
    sequence = [_make_landmarks(), _make_landmarks()] + [invalid_landmarks] * 5
    ref = compute_standing_reference(sequence, config)
    assert ref is None


def test_normalized_hip_depth_zero_at_standing_baseline():
    landmarks = _make_landmarks()
    reference = StandingReference(standing_hip_y=200.0, scale=200.0, frames_used=10)
    depth = normalized_hip_depth(landmarks, reference, SquatConfig())
    assert depth == pytest.approx(0.0)


def test_normalized_hip_depth_positive_when_squatting_down():
    # Hip moved down (larger y) relative to standing baseline
    squat_landmarks = _make_landmarks()
    squat_landmarks = SquatLandmarks(
        **{**squat_landmarks.__dict__,
           "left_hip": Keypoint(x=90, y=280, confidence=0.9),
           "right_hip": Keypoint(x=110, y=280, confidence=0.9)}
    )
    reference = StandingReference(standing_hip_y=200.0, scale=200.0, frames_used=10)
    depth = normalized_hip_depth(squat_landmarks, reference, SquatConfig())
    assert depth == pytest.approx((280 - 200) / 200.0)
    assert depth > 0


def test_normalized_hip_depth_none_when_hip_unusable():
    invalid_landmarks = _make_landmarks()
    invalid_landmarks = SquatLandmarks(
        **{**invalid_landmarks.__dict__,
           "left_hip": Keypoint(x=0, y=0, confidence=0.01),
           "right_hip": Keypoint(x=0, y=0, confidence=0.01)}
    )
    reference = StandingReference(standing_hip_y=200.0, scale=200.0, frames_used=10)
    depth = normalized_hip_depth(invalid_landmarks, reference, SquatConfig())
    assert depth is None


# --- smoothing.py ---


def test_moving_average_smoother_basic():
    smoother = MovingAverageSmoother(window_size=3)
    assert smoother.update(10) == pytest.approx(10.0)
    assert smoother.update(20) == pytest.approx(15.0)
    assert smoother.update(30) == pytest.approx(20.0)
    # window is full at size 3 -> oldest (10) drops off
    assert smoother.update(60) == pytest.approx((20 + 30 + 60) / 3)


def test_moving_average_smoother_ignores_none_values():
    smoother = MovingAverageSmoother(window_size=3)
    smoother.update(10)
    smoother.update(20)
    # None doesn't get added to the window, but returns current average
    assert smoother.update(None) == pytest.approx(15.0)
    assert smoother.update(30) == pytest.approx(20.0)


def test_moving_average_smoother_returns_none_with_no_history():
    smoother = MovingAverageSmoother(window_size=3)
    assert smoother.update(None) is None
    assert smoother.has_history is False


def test_moving_average_smoother_reset():
    smoother = MovingAverageSmoother(window_size=3)
    smoother.update(10)
    smoother.update(20)
    smoother.reset()
    assert smoother.has_history is False
    assert smoother.update(None) is None


def test_moving_average_smoother_invalid_window_size_raises():
    with pytest.raises(ValueError):
        MovingAverageSmoother(window_size=0)


# --- squat_geometry.py (integration of the pieces above) ---


def test_compute_squat_frame_signals_standing_pose():
    landmarks = _make_landmarks()
    signals = compute_squat_frame_signals(landmarks, SquatConfig())

    assert signals.left_knee_angle == pytest.approx(180.0)
    assert signals.right_knee_angle == pytest.approx(180.0)
    assert signals.knee_angle == pytest.approx(180.0)
    assert signals.knee_angle_side == "both"
    assert signals.knee_angle_quality == KeypointQuality.GOOD
    assert signals.torso_angle == pytest.approx(0.0)  # shoulders directly above hips


def test_compute_squat_frame_signals_prefers_higher_confidence_side():
    landmarks = _make_landmarks(confidence=0.9)
    # Degrade the right leg to LOW_CONFIDENCE, keep left at GOOD
    landmarks = SquatLandmarks(
        **{**landmarks.__dict__,
           "right_hip": Keypoint(x=110, y=200, confidence=0.3),
           "right_knee": Keypoint(x=110, y=300, confidence=0.3),
           "right_ankle": Keypoint(x=110, y=400, confidence=0.3)}
    )
    signals = compute_squat_frame_signals(landmarks, SquatConfig())
    assert signals.knee_angle_side == "left"
    assert signals.knee_angle_quality == KeypointQuality.GOOD


def test_compute_squat_frame_signals_falls_back_to_available_side():
    landmarks = _make_landmarks(confidence=0.9)
    # Right leg fully invalid
    landmarks = SquatLandmarks(
        **{**landmarks.__dict__,
           "right_hip": Keypoint(x=0, y=0, confidence=0.01),
           "right_knee": Keypoint(x=0, y=0, confidence=0.01),
           "right_ankle": Keypoint(x=0, y=0, confidence=0.01)}
    )
    signals = compute_squat_frame_signals(landmarks, SquatConfig())
    assert signals.knee_angle_side == "left"
    assert signals.right_knee_angle is None
    assert signals.knee_angle is not None


def test_compute_squat_frame_signals_both_sides_invalid_returns_none():
    invalid_landmarks = SquatLandmarks(
        **{k: Keypoint(x=0, y=0, confidence=0.01) for k in _make_landmarks().__dict__}
    )
    signals = compute_squat_frame_signals(invalid_landmarks, SquatConfig())
    assert signals.knee_angle is None
    assert signals.knee_angle_side is None
    assert signals.knee_angle_quality == KeypointQuality.INVALID


def test_compute_squat_frame_signals_with_depth_signal():
    landmarks = _make_landmarks()
    reference = StandingReference(standing_hip_y=200.0, scale=200.0, frames_used=10)
    signals = compute_squat_frame_signals(landmarks, SquatConfig(), standing_reference=reference)
    assert signals.depth_signal == pytest.approx(0.0)


def test_compute_squat_frame_signals_without_reference_has_none_depth():
    landmarks = _make_landmarks()
    signals = compute_squat_frame_signals(landmarks, SquatConfig(), standing_reference=None)
    assert signals.depth_signal is None
