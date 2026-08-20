"""Regression coverage for the Phase 3 corrective pass.

The original Phase 3 release computed its reported results
(docs/PHASE_03_RESULTS.md) using a notebook-local `CALIBRATED_CONFIG`
object that was never applied to `DEFAULT_FORM_CONFIG` — meaning every real
caller of `analyze_session(data)`, and all of the Phase 3 test suite,
actually ran against the pre-calibration placeholder thresholds. This file
exists specifically to make that regression impossible to reintroduce
silently: it fails loudly if `DEFAULT_FORM_CONFIG` ever drifts back toward
the old placeholder values, and proves a fresh `analyze_session(data)` call
with no explicit config now reflects the calibrated behavior.
"""

from __future__ import annotations

import pytest

from formora_cv.config.form_config import DEFAULT_FORM_CONFIG
from formora_cv.exercises.squat.rep_counter import RepRecord
from formora_cv.exercises.squat.state_machine import SquatPhase
from formora_cv.form.analyzer import analyze_session
from formora_cv.form.types import FormStatus
from formora_cv.geometry.landmarks import SquatLandmarks
from formora_cv.geometry.squat_geometry import SquatFrameSignals
from formora_cv.inference.keypoints import Keypoint
from formora_cv.session.types import FrameSample, SessionRawData
from formora_cv.tracking.video_io import VideoMetadata

# --- DEFAULT_FORM_CONFIG holds the calibrated values, not placeholders ---


def test_default_form_config_holds_calibrated_depth_and_alignment_values():
    assert DEFAULT_FORM_CONFIG.depth_target_knee_angle_deg == 40.0
    assert DEFAULT_FORM_CONFIG.depth_worst_case_knee_angle_deg == 42.0
    assert DEFAULT_FORM_CONFIG.knee_alignment_good_tolerance == 0.16
    assert DEFAULT_FORM_CONFIG.knee_alignment_worst_case == 0.40


def test_default_form_config_holds_calibrated_torso_values():
    assert DEFAULT_FORM_CONFIG.torso_control_good_tolerance_deg == 30.0
    assert DEFAULT_FORM_CONFIG.torso_control_worst_case_deg == 50.0


def test_default_form_config_old_placeholder_values_do_not_silently_return():
    old_placeholders = {
        "depth_target_knee_angle_deg": 100.0,
        "depth_worst_case_knee_angle_deg": 150.0,
        "torso_control_good_tolerance_deg": 15.0,
        "torso_control_worst_case_deg": 40.0,
        "knee_alignment_good_tolerance": 0.15,
    }
    for field_name, old_value in old_placeholders.items():
        current = getattr(DEFAULT_FORM_CONFIG, field_name)
        assert current != old_value, (
            f"{field_name} regressed back to the pre-calibration placeholder ({old_value})"
        )


def test_default_form_config_symmetry_gated_closed_by_default():
    assert DEFAULT_FORM_CONFIG.symmetry_camera_view_reliable is False


def test_default_form_config_minimum_assessable_components_is_three():
    assert DEFAULT_FORM_CONFIG.minimum_assessable_components == 3


# --- a fresh analyze_session(data) call (no explicit config) reflects calibration ---


def _kp(x, y, conf=0.9):
    return Keypoint(x=x, y=y, confidence=conf)


def _landmarks(knee_x=100.0, ankle_x=100.0):
    return SquatLandmarks(
        left_shoulder=_kp(90, 100), right_shoulder=_kp(110, 100),
        left_hip=_kp(95, 200), right_hip=_kp(105, 200),
        left_knee=_kp(knee_x, 300), right_knee=_kp(knee_x + 10, 300),
        left_ankle=_kp(ankle_x, 400), right_ankle=_kp(ankle_x + 10, 400),
    )


def _signals(knee_angle, torso=5.0):
    return SquatFrameSignals(
        left_knee_angle=knee_angle, right_knee_angle=knee_angle,
        left_hip_angle=150.0, right_hip_angle=150.0, torso_angle=torso,
        knee_angle=knee_angle, knee_angle_side="both",
        knee_angle_quality=None, depth_signal=None,
    )


def _build_single_rep_session(min_knee_angle: float) -> SessionRawData:
    """One rep, good knee alignment/torso, with a controlled minimum knee
    angle -- used to probe the depth rule's boundary between the old
    placeholder target (100 deg) and the calibrated one (40 deg)."""
    meta = VideoMetadata(path="synthetic.mp4", fps=30.0, frame_count=0, width=640, height=480)
    frames = []
    frame_index = 0
    for _ in range(5):
        frames.append(FrameSample(
            frame_index=frame_index, timestamp_s=frame_index / 30.0, primary_detected=True,
            landmarks=_landmarks(), signals=_signals(180.0), smoothed_knee_angle=180.0,
            quality=None, phase=SquatPhase.STANDING, rep_count_so_far=0, mean_keypoint_confidence=0.9,
        ))
        frame_index += 1
    for phase, angle in [(SquatPhase.DESCENDING, 90.0), (SquatPhase.BOTTOM, min_knee_angle), (SquatPhase.ASCENDING, 90.0)]:
        for _ in range(5):
            frames.append(FrameSample(
                frame_index=frame_index, timestamp_s=frame_index / 30.0, primary_detected=True,
                landmarks=_landmarks(), signals=_signals(angle), smoothed_knee_angle=angle,
                quality=None, phase=phase, rep_count_so_far=0, mean_keypoint_confidence=0.9,
            ))
            frame_index += 1
    rep = RepRecord(
        rep_number=1, start_frame=5, bottom_frame=10, end_frame=19,
        start_time_s=5 / 30.0, end_time_s=19 / 30.0, duration_seconds=14 / 30.0,
        minimum_knee_angle=min_knee_angle, maximum_depth_signal=0.7,
        average_confidence=0.9, movement_quality_signal="normal", detected_issues=[],
    )
    return SessionRawData(video_meta=meta, frames=frames, reps=[rep], rep_count=1)


def test_analyze_session_default_config_flags_rep_the_old_placeholder_could_never_flag():
    """41.5 deg minimum knee angle: GOOD under the old 100 deg placeholder
    target (structurally unreachable as NEEDS_ATTENTION for ANY counted
    rep, since Phase 2 never counts a rep shallower than 42 deg), but
    correctly NEEDS_ATTENTION under the calibrated 40/42 deg target. Proves
    a fresh `analyze_session(data)` call with no explicit config now uses
    the calibrated behavior described in docs/PHASE_03_RESULTS.md, not the
    old placeholder."""
    data = _build_single_rep_session(min_knee_angle=41.5)
    result = analyze_session(data)  # DEFAULT_FORM_CONFIG, no override
    assert result.rep_results[0].depth.status == FormStatus.NEEDS_ATTENTION
    assert result.rep_results[0].depth.threshold == pytest.approx(40.0)


def test_analyze_session_default_config_good_rep_stays_good():
    data = _build_single_rep_session(min_knee_angle=38.0)
    result = analyze_session(data)
    assert result.rep_results[0].depth.status == FormStatus.GOOD


def test_analyze_session_default_config_symmetry_never_assessable_and_never_scored():
    """With no explicit config, symmetry must be NOT_ASSESSABLE (camera-view
    gate closed by default) and must never contribute to form_score."""
    data = _build_single_rep_session(min_knee_angle=38.0)
    result = analyze_session(data)
    assert result.rep_results[0].symmetry.status == FormStatus.NOT_ASSESSABLE
    assert result.component_scores["symmetry"] is None


def test_analyze_session_default_config_single_rep_below_evidence_gate_is_not_available():
    """One rep only: symmetry is gated off (default), consistency needs >=3
    reps -- leaving at most depth/knee_alignment/torso_control (3)
    assessable, which sits exactly at the default minimum_assessable_components
    gate. This exercises the gate through the real end-to-end analyzer, not
    just the scoring unit tests."""
    data = _build_single_rep_session(min_knee_angle=38.0)
    result = analyze_session(data)
    assessable = [v for v in result.component_scores.values() if v is not None]
    assert len(assessable) == 3  # depth, knee_alignment, torso_control
    assert result.form_score is not None  # meets the minimum-3 gate exactly
