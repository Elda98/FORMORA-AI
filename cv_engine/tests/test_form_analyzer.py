import dataclasses

import pytest

from formora_cv.config.form_config import FormConfig
from formora_cv.exercises.squat.rep_counter import RepRecord
from formora_cv.exercises.squat.state_machine import SquatPhase
from formora_cv.geometry.landmarks import SquatLandmarks
from formora_cv.geometry.squat_geometry import SquatFrameSignals
from formora_cv.inference.keypoints import Keypoint
from formora_cv.session.types import FrameSample, SessionRawData
from formora_cv.tracking.video_io import VideoMetadata
from formora_cv.form.analyzer import analyze_session
from formora_cv.form.types import FormStatus

TEST_CONFIG = FormConfig(
    min_frames_for_rep_metric=3, baseline_reference_frames=5, min_baseline_frames=2,
    symmetry_min_dual_side_fraction=0.5, min_reps_for_consistency=2,
    depth_target_knee_angle_deg=100.0, depth_worst_case_knee_angle_deg=150.0,
    knee_alignment_good_tolerance=0.15, knee_alignment_worst_case=0.40,
    torso_control_good_tolerance_deg=15.0, torso_control_worst_case_deg=40.0,
    symmetry_good_tolerance_deg=8.0, symmetry_worst_case_deg=20.0,
)


def _kp(x, y, conf=0.9):
    return Keypoint(x=x, y=y, confidence=conf)


def _landmarks(knee_x=100.0, ankle_x=100.0, torso_dummy=True):
    return SquatLandmarks(
        left_shoulder=_kp(90, 100), right_shoulder=_kp(110, 100),
        left_hip=_kp(95, 200), right_hip=_kp(105, 200),
        left_knee=_kp(knee_x, 300), right_knee=_kp(knee_x + 10, 300),
        left_ankle=_kp(ankle_x, 400), right_ankle=_kp(ankle_x + 10, 400),
    )


def _signals(knee_angle, torso=5.0, left_knee=None, right_knee=None):
    lk = left_knee if left_knee is not None else knee_angle
    rk = right_knee if right_knee is not None else knee_angle
    return SquatFrameSignals(
        left_knee_angle=lk, right_knee_angle=rk, left_hip_angle=150.0, right_hip_angle=150.0,
        torso_angle=torso, knee_angle=knee_angle, knee_angle_side="both",
        knee_angle_quality=None, depth_signal=None,
    )


def _build_synthetic_session(n_reps=3, knee_x_at_bottom=100.0, torso_at_bottom=10.0) -> SessionRawData:
    """A clean synthetic session: n_reps identical rep cycles, good knee
    alignment (knee stays over ankle) and controlled torso (small deviation)."""
    meta = VideoMetadata(path="synthetic.mp4", fps=30.0, frame_count=0, width=640, height=480)
    frames = []
    reps = []
    frame_index = 0

    # standing baseline frames
    for _ in range(10):
        frames.append(FrameSample(
            frame_index=frame_index, timestamp_s=frame_index / 30.0, primary_detected=True,
            landmarks=_landmarks(knee_x=100.0), signals=_signals(180.0, torso=5.0),
            smoothed_knee_angle=180.0, quality=None, phase=SquatPhase.STANDING,
            rep_count_so_far=0, mean_keypoint_confidence=0.9,
        ))
        frame_index += 1

    for rep_num in range(1, n_reps + 1):
        start_frame = frame_index
        for phase, angle, knee_x, torso in [
            (SquatPhase.DESCENDING, 140.0, knee_x_at_bottom * 0.5 + 100 * 0.5, torso_at_bottom * 0.5),
            (SquatPhase.BOTTOM, 40.0, knee_x_at_bottom, torso_at_bottom),
            (SquatPhase.ASCENDING, 140.0, knee_x_at_bottom * 0.5 + 100 * 0.5, torso_at_bottom * 0.5),
        ]:
            for _ in range(5):
                frames.append(FrameSample(
                    frame_index=frame_index, timestamp_s=frame_index / 30.0, primary_detected=True,
                    landmarks=_landmarks(knee_x=knee_x), signals=_signals(angle, torso=torso),
                    smoothed_knee_angle=angle, quality=None, phase=phase,
                    rep_count_so_far=rep_num - 1, mean_keypoint_confidence=0.9,
                ))
                frame_index += 1
        # back to standing
        for _ in range(5):
            frames.append(FrameSample(
                frame_index=frame_index, timestamp_s=frame_index / 30.0, primary_detected=True,
                landmarks=_landmarks(knee_x=100.0), signals=_signals(180.0, torso=5.0),
                smoothed_knee_angle=180.0, quality=None, phase=SquatPhase.STANDING,
                rep_count_so_far=rep_num, mean_keypoint_confidence=0.9,
            ))
            frame_index += 1
        end_frame = frame_index - 1

        reps.append(RepRecord(
            rep_number=rep_num, start_frame=start_frame, bottom_frame=start_frame + 7, end_frame=end_frame,
            start_time_s=start_frame / 30.0, end_time_s=end_frame / 30.0,
            duration_seconds=(end_frame - start_frame) / 30.0,
            minimum_knee_angle=40.0, maximum_depth_signal=0.7, average_confidence=0.9,
            movement_quality_signal="normal", detected_issues=[],
        ))

    return SessionRawData(video_meta=meta, frames=frames, reps=reps, rep_count=n_reps)


def test_analyze_session_all_good_produces_high_score():
    data = _build_synthetic_session(n_reps=3, knee_x_at_bottom=100.0, torso_at_bottom=8.0)
    result = analyze_session(data, TEST_CONFIG)

    assert result.total_reps == 3
    assert result.analyzed_reps == 3
    assert result.form_score is not None
    assert result.form_score > 80.0
    for rep in result.rep_results:
        assert rep.depth.status == FormStatus.GOOD
        assert rep.knee_alignment.status == FormStatus.GOOD


def test_analyze_session_detects_knee_alignment_issue():
    # knee travels far forward of ankle at the bottom -> should trip knee_alignment
    data = _build_synthetic_session(n_reps=3, knee_x_at_bottom=250.0, torso_at_bottom=8.0)
    result = analyze_session(data, TEST_CONFIG)
    assert any(rep.knee_alignment.status == FormStatus.NEEDS_ATTENTION for rep in result.rep_results)
    assert result.primary_focus is not None


def test_analyze_session_detects_torso_issue():
    data = _build_synthetic_session(n_reps=3, knee_x_at_bottom=100.0, torso_at_bottom=30.0)
    result = analyze_session(data, TEST_CONFIG)
    assert any(rep.torso_control.status == FormStatus.NEEDS_ATTENTION for rep in result.rep_results)


def test_analyze_session_symmetry_not_assessable_when_single_side_visible():
    data = _build_synthetic_session(n_reps=2)
    # Rebuild frames with single-side-only signals (FrameSample/SquatFrameSignals are frozen)
    new_frames = []
    for f in data.frames:
        if f.signals is not None:
            new_signals = SquatFrameSignals(
                left_knee_angle=f.signals.left_knee_angle, right_knee_angle=None,
                left_hip_angle=f.signals.left_hip_angle, right_hip_angle=None,
                torso_angle=f.signals.torso_angle, knee_angle=f.signals.knee_angle,
                knee_angle_side="left", knee_angle_quality=None, depth_signal=None,
            )
            new_frames.append(dataclasses.replace(f, signals=new_signals))
        else:
            new_frames.append(f)
    data.frames = new_frames
    result = analyze_session(data, TEST_CONFIG)
    assert result.component_scores["symmetry"] is None
    for rep in result.rep_results:
        assert rep.symmetry.status == FormStatus.NOT_ASSESSABLE


def test_analyze_session_zero_reps_gives_not_available_score():
    meta = VideoMetadata(path="empty.mp4", fps=30.0, frame_count=0, width=640, height=480)
    data = SessionRawData(video_meta=meta, frames=[], reps=[], rep_count=0)
    result = analyze_session(data, TEST_CONFIG)
    assert result.total_reps == 0
    assert result.analyzed_reps == 0
    assert result.form_score is None  # NOT_AVAILABLE, never 0
    assert result.rep_results == []


def test_analyze_session_component_scores_exclude_not_assessable_from_denominator():
    data = _build_synthetic_session(n_reps=2)
    new_frames = []
    for f in data.frames:
        if f.signals is not None:
            new_signals = SquatFrameSignals(
                left_knee_angle=f.signals.left_knee_angle, right_knee_angle=None,
                left_hip_angle=f.signals.left_hip_angle, right_hip_angle=None,
                torso_angle=f.signals.torso_angle, knee_angle=f.signals.knee_angle,
                knee_angle_side="left", knee_angle_quality=None, depth_signal=None,
            )
            new_frames.append(dataclasses.replace(f, signals=new_signals))
        else:
            new_frames.append(f)
    data.frames = new_frames
    result = analyze_session(data, TEST_CONFIG)
    # symmetry is NOT_ASSESSABLE (None) but the overall score should still
    # be computed from the other assessable components, not become None.
    assert result.component_scores["symmetry"] is None
    assert result.form_score is not None


def test_analyze_session_feedback_traceable_to_metrics():
    data = _build_synthetic_session(n_reps=3, knee_x_at_bottom=250.0, torso_at_bottom=8.0)
    result = analyze_session(data, TEST_CONFIG)
    assert len(result.feedback) > 0
    for item in result.feedback:
        assert item.metric_name in ("depth", "knee_alignment", "torso_control", "symmetry", "depth_consistency")
        assert item.message  # non-empty, real text


def test_analyze_session_no_medical_language_anywhere():
    data = _build_synthetic_session(n_reps=3, knee_x_at_bottom=250.0, torso_at_bottom=30.0)
    result = analyze_session(data, TEST_CONFIG)
    forbidden = ("safe", "unsafe", "injury", "diagnos", "medical", "risk")
    for item in result.feedback:
        lowered = item.message.lower()
        for word in forbidden:
            assert word not in lowered, f"forbidden word {word!r} found in: {item.message}"
