import dataclasses

import pytest

from formora_cv.config.form_config import FormConfig
from formora_cv.exercises.squat.rep_counter import RepRecord
from formora_cv.exercises.squat.state_machine import SquatPhase
from formora_cv.geometry.landmarks import SquatLandmarks
from formora_cv.geometry.squat_geometry import SquatFrameSignals
from formora_cv.inference.keypoints import Keypoint
from formora_cv.session.types import FrameSample
from formora_cv.form.types import MetricValidity
from formora_cv.form import metrics as m

TEST_CONFIG = FormConfig(
    min_frames_for_rep_metric=3,
    baseline_reference_frames=5,
    min_baseline_frames=2,
    symmetry_min_dual_side_fraction=0.5,
    symmetry_good_fraction=0.8,
    min_reps_for_consistency=3,
)

# Symmetry defaults to NOT_ASSESSABLE (camera-view reliability gate — see
# form/metrics.py::measure_symmetry). Tests exercising the underlying
# dual-visibility measurement mechanics opt into a hypothetical
# verified-reliable view explicitly; the default-gated behavior itself is
# covered separately below.
RELIABLE_VIEW_CONFIG = dataclasses.replace(TEST_CONFIG, symmetry_camera_view_reliable=True)


def _kp(x, y, conf=0.9):
    return Keypoint(x=x, y=y, confidence=conf)


def _landmarks(knee_x=100, ankle_x=100, hip_y=200, knee_y=300, ankle_y=400, conf=0.9):
    return SquatLandmarks(
        left_shoulder=_kp(90, 100, conf), right_shoulder=_kp(110, 100, conf),
        left_hip=_kp(95, hip_y, conf), right_hip=_kp(105, hip_y, conf),
        left_knee=_kp(knee_x, knee_y, conf), right_knee=_kp(knee_x + 10, knee_y, conf),
        left_ankle=_kp(ankle_x, ankle_y, conf), right_ankle=_kp(ankle_x + 10, ankle_y, conf),
    )


def _signals(left_knee=170.0, right_knee=170.0, torso=5.0):
    return SquatFrameSignals(
        left_knee_angle=left_knee, right_knee_angle=right_knee,
        left_hip_angle=150.0, right_hip_angle=150.0, torso_angle=torso,
        knee_angle=(left_knee + right_knee) / 2, knee_angle_side="both",
        knee_angle_quality=None, depth_signal=None,
    )


def _frame(idx, landmarks=None, signals=None, phase=SquatPhase.STANDING):
    return FrameSample(
        frame_index=idx, timestamp_s=idx / 30.0, primary_detected=landmarks is not None,
        landmarks=landmarks, signals=signals, smoothed_knee_angle=signals.knee_angle if signals else None,
        quality=None, phase=phase, rep_count_so_far=0, mean_keypoint_confidence=0.9,
    )


# --- select_dominant_side / compute_alignment_baseline ---


def test_select_dominant_side_picks_higher_quality_side():
    frames = [_frame(i, _landmarks()) for i in range(5)]
    side = m.select_dominant_side(frames, TEST_CONFIG)
    assert side in ("left", "right")


def test_select_dominant_side_none_when_no_landmarks():
    frames = [_frame(i, None) for i in range(5)]
    assert m.select_dominant_side(frames, TEST_CONFIG) is None


def test_compute_alignment_baseline_from_standing_frames():
    frames = [_frame(i, _landmarks(knee_x=100, ankle_x=100)) for i in range(10)]
    baseline = m.compute_alignment_baseline(frames, TEST_CONFIG)
    assert baseline is not None
    assert baseline.side in ("left", "right")
    assert baseline.scale > 0
    assert baseline.baseline_offset == pytest.approx(0.0, abs=1e-6)  # knee directly above ankle


def test_compute_alignment_baseline_none_with_insufficient_frames():
    frames = [_frame(0, _landmarks())]  # only 1 frame, need min_baseline_frames=2
    assert m.compute_alignment_baseline(frames, TEST_CONFIG) is None


# --- measure_depth ---


def _rep_record(min_knee=40.0, avg_conf=0.9, issues=None):
    return RepRecord(
        rep_number=1, start_frame=0, bottom_frame=10, end_frame=20,
        start_time_s=0.0, end_time_s=1.0, duration_seconds=1.0,
        minimum_knee_angle=min_knee, maximum_depth_signal=0.7,
        average_confidence=avg_conf, movement_quality_signal="normal",
        detected_issues=issues or [],
    )


def test_measure_depth_valid():
    result = m.measure_depth(_rep_record(min_knee=38.0, avg_conf=0.9), TEST_CONFIG)
    assert result.value == 38.0
    assert result.validity == MetricValidity.VALID


def test_measure_depth_invalid_when_none():
    result = m.measure_depth(_rep_record(min_knee=None), TEST_CONFIG)
    assert result.validity == MetricValidity.INVALID
    assert result.value is None


def test_measure_depth_low_confidence_on_low_avg_conf():
    result = m.measure_depth(_rep_record(min_knee=38.0, avg_conf=0.2), TEST_CONFIG)
    assert result.validity == MetricValidity.LOW_CONFIDENCE


def test_measure_depth_low_confidence_on_missing_bottom_frame_issue():
    result = m.measure_depth(_rep_record(min_knee=38.0, avg_conf=0.9, issues=["no_bottom_frame_recorded"]), TEST_CONFIG)
    assert result.validity == MetricValidity.LOW_CONFIDENCE


# --- measure_knee_alignment ---


def test_measure_knee_alignment_not_assessable_without_baseline():
    frames = [_frame(i, _landmarks(), phase=SquatPhase.BOTTOM) for i in range(10)]
    result = m.measure_knee_alignment(frames, None, TEST_CONFIG)
    assert result.validity == MetricValidity.NOT_ASSESSABLE


def test_measure_knee_alignment_not_assessable_with_too_few_frames():
    baseline = m.AlignmentBaseline(side="left", baseline_offset=0.0, scale=200.0, frames_used=5)
    frames = [_frame(0, _landmarks(), phase=SquatPhase.BOTTOM)]  # 1 frame < min_frames_for_rep_metric(3)
    result = m.measure_knee_alignment(frames, baseline, TEST_CONFIG)
    assert result.validity == MetricValidity.NOT_ASSESSABLE


def test_measure_knee_alignment_zero_deviation_at_baseline_position():
    baseline = m.AlignmentBaseline(side="left", baseline_offset=0.0, scale=200.0, frames_used=5)
    frames = [_frame(i, _landmarks(knee_x=100, ankle_x=100), phase=SquatPhase.BOTTOM) for i in range(5)]
    result = m.measure_knee_alignment(frames, baseline, TEST_CONFIG)
    assert result.value == pytest.approx(0.0, abs=1e-6)
    assert result.validity == MetricValidity.VALID


def test_measure_knee_alignment_detects_forward_travel():
    baseline = m.AlignmentBaseline(side="left", baseline_offset=0.0, scale=200.0, frames_used=5)
    # knee moves 40px forward of ankle -> deviation = 40/200 = 0.2 leg-lengths
    frames = [_frame(i, _landmarks(knee_x=140, ankle_x=100), phase=SquatPhase.BOTTOM) for i in range(5)]
    result = m.measure_knee_alignment(frames, baseline, TEST_CONFIG)
    assert result.value == pytest.approx(0.2, abs=1e-6)


def test_measure_knee_alignment_ignores_standing_phase_frames():
    baseline = m.AlignmentBaseline(side="left", baseline_offset=0.0, scale=200.0, frames_used=5)
    frames = [_frame(i, _landmarks(knee_x=999, ankle_x=100), phase=SquatPhase.STANDING) for i in range(5)]
    result = m.measure_knee_alignment(frames, baseline, TEST_CONFIG)
    assert result.validity == MetricValidity.NOT_ASSESSABLE  # no movement-phase frames counted


# --- torso baseline / control ---


def test_compute_torso_baseline():
    frames = [_frame(i, signals=_signals(torso=5.0)) for i in range(10)]
    baseline = m.compute_torso_baseline(frames, TEST_CONFIG)
    assert baseline == pytest.approx(5.0)


def test_compute_torso_baseline_none_insufficient_data():
    frames = [_frame(0, signals=_signals(torso=5.0))]
    assert m.compute_torso_baseline(frames, TEST_CONFIG) is None


def test_measure_torso_control_peak_deviation():
    frames = [
        _frame(0, signals=_signals(torso=5.0), phase=SquatPhase.DESCENDING),
        _frame(1, signals=_signals(torso=20.0), phase=SquatPhase.BOTTOM),
        _frame(2, signals=_signals(torso=8.0), phase=SquatPhase.ASCENDING),
    ]
    result = m.measure_torso_control(frames, baseline_torso_angle=5.0, config=TEST_CONFIG)
    assert result.value == pytest.approx(15.0)  # |20 - 5|
    assert result.validity == MetricValidity.VALID


def test_measure_torso_control_not_assessable_without_baseline():
    frames = [_frame(0, signals=_signals(), phase=SquatPhase.BOTTOM)]
    result = m.measure_torso_control(frames, None, TEST_CONFIG)
    assert result.validity == MetricValidity.NOT_ASSESSABLE


# --- symmetry ---


def test_measure_symmetry_not_assessable_when_single_side_only():
    def one_sided_signals():
        s = _signals(left_knee=100.0, right_knee=170.0)
        # simulate right side not visible: overwrite right_knee_angle to None
        return SquatFrameSignals(
            left_knee_angle=100.0, right_knee_angle=None, left_hip_angle=150.0, right_hip_angle=None,
            torso_angle=5.0, knee_angle=100.0, knee_angle_side="left", knee_angle_quality=None, depth_signal=None,
        )
    frames = [_frame(i, signals=one_sided_signals(), phase=SquatPhase.BOTTOM) for i in range(10)]
    result = m.measure_symmetry(frames, RELIABLE_VIEW_CONFIG)
    assert result.validity == MetricValidity.NOT_ASSESSABLE
    assert result.value is None


def test_measure_symmetry_assessable_with_both_sides_visible_on_reliable_view():
    # Opts into a hypothetical verified-reliable camera view to exercise the
    # underlying dual-visibility measurement mechanics in isolation from the
    # default gate (tested separately below).
    frames = [_frame(i, signals=_signals(left_knee=100.0, right_knee=105.0), phase=SquatPhase.BOTTOM) for i in range(10)]
    result = m.measure_symmetry(frames, RELIABLE_VIEW_CONFIG)
    assert result.validity in (MetricValidity.VALID, MetricValidity.LOW_CONFIDENCE)
    assert result.value == pytest.approx(5.0)


def test_measure_symmetry_no_movement_frames_not_assessable():
    frames = [_frame(i, signals=_signals(), phase=SquatPhase.STANDING) for i in range(5)]
    result = m.measure_symmetry(frames, RELIABLE_VIEW_CONFIG)
    assert result.validity == MetricValidity.NOT_ASSESSABLE


# --- symmetry camera-view reliability gate (Phase 3 corrective pass) ---


def test_measure_symmetry_not_assessable_by_default_even_with_full_dual_side_visibility():
    """Regression test for the corrective-pass finding: passing the
    dual-side-visibility check is NOT sufficient for symmetry to be
    trustworthy on the default (side/near-side) camera-view assumption.
    With TEST_CONFIG's default symmetry_camera_view_reliable=False, even
    perfect dual-side visibility must stay NOT_ASSESSABLE."""
    frames = [_frame(i, signals=_signals(left_knee=100.0, right_knee=105.0), phase=SquatPhase.BOTTOM) for i in range(10)]
    result = m.measure_symmetry(frames, TEST_CONFIG)
    assert result.validity == MetricValidity.NOT_ASSESSABLE
    assert result.value is None
    assert "camera view" in result.detail


def test_measure_symmetry_default_gate_reproduces_known_side_view_false_positive_case():
    """Reproduces the real goblet-squat session finding (docs/FORM_ERROR_ANALYSIS.md
    §4): ~44 deg left/right knee-angle difference on side-view footage,
    which the project's own manual review judged physically implausible as
    genuine bilateral asymmetry. Under the old (pre-corrective-pass) gate,
    this produced a confident NEEDS_ATTENTION symmetry warning. It must now
    be NOT_ASSESSABLE by default, never a false-positive warning."""
    frames = [_frame(i, signals=_signals(left_knee=100.0, right_knee=144.0), phase=SquatPhase.BOTTOM) for i in range(10)]
    result = m.measure_symmetry(frames, TEST_CONFIG)
    assert result.validity == MetricValidity.NOT_ASSESSABLE
    assert result.value is None


# --- depth consistency (session-level) ---


def test_measure_depth_consistency_valid_with_enough_reps():
    reps = [_rep_record(min_knee=v) for v in (35.0, 40.0, 45.0)]
    result = m.measure_depth_consistency(reps, TEST_CONFIG)
    assert result.validity == MetricValidity.VALID
    assert result.value is not None and result.value > 0


def test_measure_depth_consistency_not_assessable_with_too_few_reps():
    reps = [_rep_record(min_knee=35.0), _rep_record(min_knee=40.0)]  # 2 < min_reps_for_consistency(3)
    result = m.measure_depth_consistency(reps, TEST_CONFIG)
    assert result.validity == MetricValidity.NOT_ASSESSABLE
