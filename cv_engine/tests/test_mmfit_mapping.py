import math

import pytest

from formora_cv.data.mmfit_mapping import (
    BBOX_PADDING_FRACTION,
    MIN_BOX_DIMENSION_PX,
    MMFIT_OPENPOSE18_NAMES,
    OPENPOSE18_TO_COCO17_INDICES,
    convert_pose_2d_frame,
    derive_bounding_box,
    to_yolo_pose_label_line,
)
from formora_cv.inference.keypoints import COCO_KEYPOINT_NAMES


# --- keypoint mapping ---


def test_mapping_output_count_is_17():
    assert len(OPENPOSE18_TO_COCO17_INDICES) == 17


def test_mapping_ordering_matches_coco17():
    mapped_names = [MMFIT_OPENPOSE18_NAMES[i] for i in OPENPOSE18_TO_COCO17_INDICES]
    assert tuple(mapped_names) == COCO_KEYPOINT_NAMES


def test_mapping_excludes_neck():
    neck_index = MMFIT_OPENPOSE18_NAMES.index("neck")
    assert neck_index not in OPENPOSE18_TO_COCO17_INDICES


def test_mapping_is_bijective_onto_retained_17_points():
    assert len(set(OPENPOSE18_TO_COCO17_INDICES)) == 17  # no reuse, no gaps beyond the 1 dropped


def test_convert_pose_2d_frame_no_silent_shift():
    # Build a frame where each OpenPose point is a distinct, identifiable
    # (x, y) so any index-shift bug becomes an obviously wrong value.
    frame = [(float(i), float(i) * 10) for i in range(18)]
    converted = convert_pose_2d_frame(frame)
    assert len(converted) == 17
    for coco_idx, coco_name in enumerate(COCO_KEYPOINT_NAMES):
        openpose_idx = MMFIT_OPENPOSE18_NAMES.index(coco_name)
        assert converted[coco_idx] == (float(openpose_idx), float(openpose_idx) * 10)


def test_convert_pose_2d_frame_rejects_wrong_input_length():
    with pytest.raises(ValueError):
        convert_pose_2d_frame([(0.0, 0.0)] * 17)


# --- bounding box derivation ---


def _coco17_all_at(x, y):
    return [(x, y)] * 17


def test_derive_bounding_box_normal_case():
    # A plausible spread of points within a 1280x720 frame.
    pts = [(400.0, 200.0), (800.0, 200.0), (400.0, 600.0), (800.0, 600.0)] + _coco17_all_at(600.0, 400.0)[:13]
    box = derive_bounding_box(pts, image_width=1280, image_height=720)
    assert box is not None
    assert box.x1 < 400.0 < box.x2  # padding expands beyond the raw min
    assert box.width > 0 and box.height > 0


def test_derive_bounding_box_missing_points_ignored():
    pts = [(400.0, 200.0), (800.0, 600.0)] + [(float("nan"), float("nan"))] * 15
    box = derive_bounding_box(pts, image_width=1280, image_height=720)
    assert box is not None  # 2 valid points is the minimum, still usable


def test_derive_bounding_box_too_few_valid_points_returns_none():
    pts = [(400.0, 200.0)] + [(float("nan"), float("nan"))] * 16
    box = derive_bounding_box(pts, image_width=1280, image_height=720)
    assert box is None


def test_derive_bounding_box_edge_of_image_clips_correctly():
    pts = [(-50.0, -50.0), (10.0, 10.0)] + _coco17_all_at(5.0, 5.0)[:15]
    box = derive_bounding_box(pts, image_width=1280, image_height=720)
    # out-of-frame point (-50,-50) is itself invalid (outside [0,image]) and excluded;
    # remaining valid points cluster near the corner -- box must still clip within bounds
    assert box is None or (box.x1 >= 0.0 and box.y1 >= 0.0)


def test_derive_bounding_box_invalid_coordinates_all_nan_returns_none():
    pts = [(float("nan"), float("nan"))] * 17
    box = derive_bounding_box(pts, image_width=1280, image_height=720)
    assert box is None


def test_derive_bounding_box_zero_area_returns_none():
    # All valid points identical -> zero raw extent; padding is a fraction
    # of a zero width/height, so it stays zero -> must be rejected, not
    # silently kept as a degenerate box.
    pts = _coco17_all_at(640.0, 360.0)
    box = derive_bounding_box(pts, image_width=1280, image_height=720)
    assert box is None


def test_derive_bounding_box_below_minimum_size_rejected():
    half = (MIN_BOX_DIMENSION_PX / 2) / (1 + BBOX_PADDING_FRACTION * 2) / 2
    cx, cy = 640.0, 360.0
    pts = [(cx - half, cy - half), (cx + half, cy + half)] + _coco17_all_at(cx, cy)[:15]
    box = derive_bounding_box(pts, image_width=1280, image_height=720)
    assert box is None


def test_derive_bounding_box_padding_applied_and_documented_value():
    pts = [(600.0, 300.0), (700.0, 400.0)] + _coco17_all_at(650.0, 350.0)[:15]
    box = derive_bounding_box(pts, image_width=1280, image_height=720, padding_fraction=0.0)
    box_padded = derive_bounding_box(pts, image_width=1280, image_height=720, padding_fraction=0.5)
    assert box_padded.width > box.width
    assert box_padded.height > box.height


# --- YOLO-pose label line generation ---


def test_to_yolo_pose_label_line_field_count():
    pts = [(400.0, 200.0), (800.0, 600.0)] + _coco17_all_at(600.0, 400.0)[:15]
    box = derive_bounding_box(pts, image_width=1280, image_height=720)
    assert box is not None
    line = to_yolo_pose_label_line(box, pts, image_width=1280, image_height=720)
    fields = line.split()
    assert len(fields) == 5 + 17 * 3  # matches cv_engine/tests/test_dataset_audit.py's validator


def test_to_yolo_pose_label_line_values_normalized():
    pts = [(400.0, 200.0), (800.0, 600.0)] + _coco17_all_at(600.0, 400.0)[:15]
    box = derive_bounding_box(pts, image_width=1280, image_height=720)
    line = to_yolo_pose_label_line(box, pts, image_width=1280, image_height=720)
    fields = [float(x) for x in line.split()[1:]]  # skip class_id
    assert all(0.0 <= v <= 1.0 or v in (0.0, 1.0, 2.0) for v in fields)


def test_to_yolo_pose_label_line_uses_documented_default_visibility():
    pts = [(400.0, 200.0), (800.0, 600.0)] + _coco17_all_at(600.0, 400.0)[:15]
    box = derive_bounding_box(pts, image_width=1280, image_height=720)
    line = to_yolo_pose_label_line(box, pts, image_width=1280, image_height=720)
    fields = line.split()
    visibilities = fields[7::3]  # every 3rd field starting at index 7 (after class+box+first kpt x,y)
    assert all(v == "2" for v in visibilities)


def test_to_yolo_pose_label_line_parseable_by_existing_validator():
    from test_dataset_audit import _parse_yolo_pose_line

    pts = [(400.0, 200.0), (800.0, 600.0)] + _coco17_all_at(600.0, 400.0)[:15]
    box = derive_bounding_box(pts, image_width=1280, image_height=720)
    line = to_yolo_pose_label_line(box, pts, image_width=1280, image_height=720)
    result = _parse_yolo_pose_line(line)
    assert result is not None
    assert result["n_visible"] == 17
