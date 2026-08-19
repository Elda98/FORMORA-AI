import numpy as np
import pytest

from formora_cv.exceptions import UnreadableMediaError
from formora_cv.inference.keypoints import FramePoseResult, Keypoint, PersonPose, COCO_KEYPOINT_NAMES
from formora_cv.inference.visualization import draw_pose


def _blank_frame():
    return np.zeros((480, 640, 3), dtype=np.uint8)


def _dummy_person():
    keypoints = {
        name: Keypoint(x=100.0 + i * 5, y=150.0 + i * 5, confidence=0.9)
        for i, name in enumerate(COCO_KEYPOINT_NAMES)
    }
    return PersonPose(bbox_xyxy=(50, 50, 300, 400), bbox_confidence=0.9, keypoints=keypoints)


def test_draw_pose_none_frame_raises():
    empty = FramePoseResult(frame_index=0, people=[])
    with pytest.raises(UnreadableMediaError):
        draw_pose(None, empty)


def test_draw_pose_empty_array_raises():
    empty = FramePoseResult(frame_index=0, people=[])
    with pytest.raises(UnreadableMediaError):
        draw_pose(np.zeros((0, 0, 3), dtype=np.uint8), empty)


def test_draw_pose_no_people_does_not_crash_and_returns_copy():
    frame = _blank_frame()
    empty = FramePoseResult(frame_index=0, people=[])
    annotated = draw_pose(frame, empty)
    assert annotated.shape == frame.shape
    assert annotated is not frame
    # "no person detected" text should have changed some pixels
    assert not np.array_equal(annotated, frame)


def test_draw_pose_with_person_draws_something():
    frame = _blank_frame()
    person = _dummy_person()
    result = FramePoseResult(frame_index=0, people=[person])
    annotated = draw_pose(frame, result, primary_person=person)
    assert annotated.shape == frame.shape
    assert not np.array_equal(annotated, frame)


def test_draw_pose_does_not_mutate_input_frame():
    frame = _blank_frame()
    original = frame.copy()
    person = _dummy_person()
    result = FramePoseResult(frame_index=0, people=[person])
    draw_pose(frame, result, primary_person=person)
    assert np.array_equal(frame, original)
