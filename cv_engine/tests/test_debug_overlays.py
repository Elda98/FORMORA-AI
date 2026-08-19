import numpy as np

from formora_cv.exercises.squat.overlay import draw_squat_debug_overlay, draw_squat_landmarks_skeleton
from formora_cv.exercises.squat.state_machine import SquatPhase
from formora_cv.form.overlay import draw_form_debug_overlay
from formora_cv.form.types import FormStatus
from formora_cv.geometry.landmarks import SquatLandmarks
from formora_cv.inference.keypoints import Keypoint


def _blank_frame():
    return np.zeros((480, 640, 3), dtype=np.uint8)


def _landmarks(conf=0.9):
    return SquatLandmarks(
        left_shoulder=Keypoint(90, 100, conf), right_shoulder=Keypoint(110, 100, conf),
        left_hip=Keypoint(95, 200, conf), right_hip=Keypoint(105, 200, conf),
        left_knee=Keypoint(90, 300, conf), right_knee=Keypoint(110, 300, conf),
        left_ankle=Keypoint(90, 400, conf), right_ankle=Keypoint(110, 400, conf),
    )


# --- draw_squat_debug_overlay (Phase 2, previously untested) ---


def test_draw_squat_debug_overlay_modifies_frame():
    frame = _blank_frame()
    out = draw_squat_debug_overlay(frame, SquatPhase.DESCENDING, 3, 82.3, 104.1)
    assert out.shape == frame.shape
    assert not np.array_equal(out, frame)


def test_draw_squat_debug_overlay_does_not_mutate_input():
    frame = _blank_frame()
    original = frame.copy()
    draw_squat_debug_overlay(frame, SquatPhase.BOTTOM, 1, 40.0)
    assert np.array_equal(frame, original)


def test_draw_squat_debug_overlay_handles_none_knee_angle():
    frame = _blank_frame()
    out = draw_squat_debug_overlay(frame, SquatPhase.UNKNOWN, 0, None)
    assert not np.array_equal(out, frame)  # still draws STATE/REP panel


# --- draw_squat_landmarks_skeleton (Phase 3) ---


def test_draw_squat_landmarks_skeleton_modifies_frame():
    frame = _blank_frame()
    out = draw_squat_landmarks_skeleton(frame, _landmarks())
    assert not np.array_equal(out, frame)


def test_draw_squat_landmarks_skeleton_none_landmarks_returns_unmodified_copy():
    frame = _blank_frame()
    out = draw_squat_landmarks_skeleton(frame, None)
    assert np.array_equal(out, frame)
    assert out is not frame


def test_draw_squat_landmarks_skeleton_skips_invalid_keypoints():
    lm = _landmarks(conf=0.9)
    # Degrade one side to INVALID confidence
    invalid_side = SquatLandmarks(
        **{**lm.__dict__, "left_knee": Keypoint(90, 300, 0.01), "left_ankle": Keypoint(90, 400, 0.01)}
    )
    frame = _blank_frame()
    out_full = draw_squat_landmarks_skeleton(frame, lm)
    out_partial = draw_squat_landmarks_skeleton(frame, invalid_side)
    # Both should still draw something (other joints/edges are valid), but not error
    assert not np.array_equal(out_full, frame)
    assert not np.array_equal(out_partial, frame)


def test_draw_squat_landmarks_skeleton_does_not_mutate_input():
    frame = _blank_frame()
    original = frame.copy()
    draw_squat_landmarks_skeleton(frame, _landmarks())
    assert np.array_equal(frame, original)


# --- draw_form_debug_overlay (Phase 3) ---


def test_draw_form_debug_overlay_modifies_frame():
    frame = _blank_frame()
    statuses = {
        "depth": FormStatus.GOOD, "knee_alignment": FormStatus.NEEDS_ATTENTION,
        "torso_control": FormStatus.GOOD, "symmetry": FormStatus.NOT_ASSESSABLE,
    }
    out = draw_form_debug_overlay(frame, rep_count=3, form_score=84.0, component_statuses=statuses, primary_focus_name="knee_alignment")
    assert not np.array_equal(out, frame)


def test_draw_form_debug_overlay_handles_none_score():
    frame = _blank_frame()
    out = draw_form_debug_overlay(frame, rep_count=0, form_score=None, component_statuses={}, primary_focus_name=None)
    assert not np.array_equal(out, frame)  # still draws the REP/FORM panel with N/A


def test_draw_form_debug_overlay_does_not_mutate_input():
    frame = _blank_frame()
    original = frame.copy()
    draw_form_debug_overlay(frame, rep_count=1, form_score=90.0, component_statuses={"depth": FormStatus.GOOD}, primary_focus_name=None)
    assert np.array_equal(frame, original)
