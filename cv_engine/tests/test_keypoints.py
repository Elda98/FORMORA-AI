import numpy as np
import pytest

from formora_cv.inference.keypoints import (
    COCO_KEYPOINT_NAMES,
    parse_ultralytics_result,
    select_primary_person,
)
from formora_cv.config.settings import PoseConfig


def _kpts_array(base_conf=0.9):
    """17x3 array of plausible (x, y, conf) values."""
    arr = np.zeros((17, 3), dtype=np.float32)
    for i in range(17):
        arr[i] = [100.0 + i, 200.0 + i, base_conf]
    return arr


def test_parse_zero_detections_returns_empty_people(make_fake_result):
    result = make_fake_result([])
    parsed = parse_ultralytics_result(result, frame_index=0)
    assert parsed.person_count == 0
    assert parsed.people == []


def test_parse_none_boxes_and_keypoints_returns_empty_people():
    from conftest import FakeResult

    result = FakeResult(boxes=None, keypoints=None)
    parsed = parse_ultralytics_result(result, frame_index=3)
    assert parsed.person_count == 0
    assert parsed.frame_index == 3


def test_parse_single_person_has_all_17_keypoints(make_fake_result):
    result = make_fake_result(
        [{"bbox": (10, 20, 110, 220), "conf": 0.87, "kpts": _kpts_array(), "id": None}]
    )
    parsed = parse_ultralytics_result(result)
    assert parsed.person_count == 1
    person = parsed.people[0]
    assert set(person.keypoints.keys()) == set(COCO_KEYPOINT_NAMES)
    assert len(person.keypoints) == 17
    assert person.bbox_xyxy == (10.0, 20.0, 110.0, 220.0)
    assert person.bbox_confidence == pytest.approx(0.87)


def test_parse_multiple_people_and_track_ids(make_fake_result):
    result = make_fake_result(
        [
            {"bbox": (0, 0, 50, 100), "conf": 0.6, "kpts": _kpts_array(), "id": 1},
            {"bbox": (0, 0, 200, 400), "conf": 0.9, "kpts": _kpts_array(), "id": 2},
        ]
    )
    parsed = parse_ultralytics_result(result)
    assert parsed.person_count == 2
    assert {p.track_id for p in parsed.people} == {1, 2}


def test_select_primary_person_empty_list_returns_none():
    assert select_primary_person([]) is None


def test_select_primary_person_largest_bbox(make_fake_result):
    result = make_fake_result(
        [
            {"bbox": (0, 0, 50, 100), "conf": 0.95, "kpts": _kpts_array(), "id": None},  # small, high conf
            {"bbox": (0, 0, 300, 600), "conf": 0.55, "kpts": _kpts_array(), "id": None},  # large, low conf
        ]
    )
    parsed = parse_ultralytics_result(result)
    config = PoseConfig(primary_person_strategy="largest_bbox")
    primary = select_primary_person(parsed.people, config)
    assert primary.bbox_area == pytest.approx(300 * 600)


def test_select_primary_person_highest_confidence(make_fake_result):
    result = make_fake_result(
        [
            {"bbox": (0, 0, 50, 100), "conf": 0.95, "kpts": _kpts_array(), "id": None},
            {"bbox": (0, 0, 300, 600), "conf": 0.55, "kpts": _kpts_array(), "id": None},
        ]
    )
    parsed = parse_ultralytics_result(result)
    config = PoseConfig(primary_person_strategy="highest_confidence")
    primary = select_primary_person(parsed.people, config)
    assert primary.bbox_confidence == pytest.approx(0.95)


def test_select_primary_person_unknown_strategy_raises(make_fake_result):
    result = make_fake_result(
        [{"bbox": (0, 0, 50, 100), "conf": 0.9, "kpts": _kpts_array(), "id": None}]
    )
    parsed = parse_ultralytics_result(result)
    config = PoseConfig(primary_person_strategy="does_not_exist")
    with pytest.raises(ValueError):
        select_primary_person(parsed.people, config)


def test_keypoint_is_confident_flag():
    from formora_cv.inference.keypoints import Keypoint

    confident = Keypoint(x=1.0, y=2.0, confidence=0.9)
    unsure = Keypoint(x=1.0, y=2.0, confidence=0.1)
    assert confident.is_confident is True
    assert unsure.is_confident is False
