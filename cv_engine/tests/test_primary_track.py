import pytest

from formora_cv.config.settings import PoseConfig
from formora_cv.config.squat_config import SquatConfig
from formora_cv.inference.keypoints import PersonPose
from formora_cv.tracking.primary_track import PrimaryTrackSelector

TEST_SQUAT_CONFIG = SquatConfig(max_invalid_frame_gap=3)
TEST_POSE_CONFIG = PoseConfig(primary_person_strategy="largest_bbox")


def _person(track_id, bbox_area_side, conf=0.9):
    return PersonPose(
        bbox_xyxy=(0, 0, bbox_area_side, bbox_area_side),
        bbox_confidence=conf,
        keypoints={},
        track_id=track_id,
    )


def test_first_frame_establishes_track_via_largest_bbox():
    selector = PrimaryTrackSelector(TEST_POSE_CONFIG, TEST_SQUAT_CONFIG)
    small = _person(track_id=1, bbox_area_side=50)
    large = _person(track_id=2, bbox_area_side=200)

    result = selector.select([small, large])
    assert result.person.track_id == 2
    assert result.track_switched is False
    assert selector.primary_track_id == 2


def test_continuity_prefers_established_track_over_larger_newcomer():
    selector = PrimaryTrackSelector(TEST_POSE_CONFIG, TEST_SQUAT_CONFIG)
    selector.select([_person(track_id=5, bbox_area_side=100)])
    assert selector.primary_track_id == 5

    # A different, LARGER person now appears alongside the original track.
    original = _person(track_id=5, bbox_area_side=100)
    newcomer = _person(track_id=9, bbox_area_side=500)
    result = selector.select([newcomer, original])

    assert result.person.track_id == 5  # continuity wins over raw bbox size
    assert result.track_switched is False


def test_grace_period_holds_when_track_briefly_missing():
    selector = PrimaryTrackSelector(TEST_POSE_CONFIG, TEST_SQUAT_CONFIG)
    selector.select([_person(track_id=1, bbox_area_side=100)])

    other = _person(track_id=2, bbox_area_side=100)
    # max_invalid_frame_gap=3 -> first 2 missing frames should hold (return None), not adopt track 2
    r1 = selector.select([other])
    r2 = selector.select([other])
    assert r1.person is None
    assert r1.track_switched is False
    assert r2.person is None
    assert selector.primary_track_id == 1  # not yet switched


def test_track_switch_after_grace_period_expires():
    selector = PrimaryTrackSelector(TEST_POSE_CONFIG, TEST_SQUAT_CONFIG)
    selector.select([_person(track_id=1, bbox_area_side=100)])

    other = _person(track_id=2, bbox_area_side=100)
    selector.select([other])  # missing frame 1
    selector.select([other])  # missing frame 2
    result = selector.select([other])  # missing frame 3 -> grace period (3) expires

    assert result.person.track_id == 2
    assert result.track_switched is True
    assert selector.primary_track_id == 2


def test_no_detections_returns_none_without_switching():
    selector = PrimaryTrackSelector(TEST_POSE_CONFIG, TEST_SQUAT_CONFIG)
    selector.select([_person(track_id=1, bbox_area_side=100)])

    result = selector.select([])
    assert result.person is None
    assert result.track_switched is False
    assert result.frames_since_seen == 1


def test_reset_clears_established_track():
    selector = PrimaryTrackSelector(TEST_POSE_CONFIG, TEST_SQUAT_CONFIG)
    selector.select([_person(track_id=1, bbox_area_side=100)])
    assert selector.primary_track_id == 1

    selector.reset()
    assert selector.primary_track_id is None

    # Behaves like a fresh selector after reset
    result = selector.select([_person(track_id=7, bbox_area_side=50)])
    assert result.person.track_id == 7
    assert result.track_switched is False
