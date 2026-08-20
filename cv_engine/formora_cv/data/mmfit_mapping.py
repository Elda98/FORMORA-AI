"""MM-Fit -> FORMORA (Ultralytics YOLO-Pose / COCO-17) conversion.

This module implements exactly the mapping documented and verified in
`docs/CUSTOM_DATASET_DECISION.md` §5 and `cv_engine/tests/test_custom_dataset_decision.py`
(Phase 4A.5) -- it does not redefine or reinterpret that mapping.

Three independent, disclosed limitations of the source data are handled
here, never silently:
  1. MM-Fit's 2D pose is OpenPose BODY-18, not COCO-17 -- converted by
     dropping "neck" (no COCO-17 equivalent) and reordering the rest.
  2. MM-Fit provides no per-keypoint visibility flag -- every converted
     keypoint is assigned a single DEFAULT visibility, not a real
     per-point occlusion label (see `DEFAULT_KEYPOINT_VISIBILITY`).
  3. MM-Fit provides no bounding box -- one is DERIVED from the converted
     keypoints' extent, not a human-drawn box (see `derive_bounding_box`).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from ..inference.keypoints import COCO_KEYPOINT_NAMES

# The OpenPose BODY-18 joint order MM-Fit's pose_2d.npy uses, confirmed
# directly from github.com/KDMStromback/mm-fit's utils/plotting.py
# skeleton-drawing limb-connectivity graph (see
# docs/CUSTOM_DATASET_DECISION.md §5) -- not assumed from a generic
# OpenPose reference.
MMFIT_OPENPOSE18_NAMES: tuple[str, ...] = (
    "nose", "neck", "right_shoulder", "right_elbow", "right_wrist",
    "left_shoulder", "left_elbow", "left_wrist", "right_hip", "right_knee",
    "right_ankle", "left_hip", "left_knee", "left_ankle", "right_eye",
    "left_eye", "right_ear", "left_ear",
)

# Ultralytics kpt_shape=[17,3]'s third value is a visibility/confidence
# code: 0=not labeled, 1=labeled but occluded, 2=labeled and visible
# (matches COCO's own convention). MM-Fit's source pose data carries no
# such flag -- every point converted here gets this SAME default value,
# which is a disclosed approximation, not a real per-keypoint occlusion
# label. 2 ("visible") is chosen over 1 ("occluded") because MM-Fit's
# pose estimates come from a visible-light camera pipeline that only
# reports a joint position when it was actually detected -- a joint with
# no real-world visibility information is closer in spirit to "detected,
# treat as usable" than to "known to be occluded."
DEFAULT_KEYPOINT_VISIBILITY = 2

_NAME_TO_OPENPOSE_INDEX = {name: i for i, name in enumerate(MMFIT_OPENPOSE18_NAMES)}
# For each COCO_KEYPOINT_NAMES position, the source index to read from
# MMFIT_OPENPOSE18_NAMES. Computed once at import time so any accidental
# mismatch between the two name lists fails immediately and loudly.
OPENPOSE18_TO_COCO17_INDICES: tuple[int, ...] = tuple(
    _NAME_TO_OPENPOSE_INDEX[coco_name] for coco_name in COCO_KEYPOINT_NAMES
)


def convert_pose_2d_frame(openpose18_xy: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Convert one frame's 18 (x, y) OpenPose-BODY-18 points to 17 (x, y)
    points in COCO-17 order. Drops "neck" (index 1); invents nothing.
    """
    if len(openpose18_xy) != 18:
        raise ValueError(f"expected 18 OpenPose points, got {len(openpose18_xy)}")
    return [openpose18_xy[i] for i in OPENPOSE18_TO_COCO17_INDICES]


# --- Bounding box derivation ---

# A box smaller than this (in pixels, either dimension) is rejected as
# implausible for a full-body squat frame at MM-Fit's native 1280x720
# resolution -- most likely a keypoint-detection failure producing a
# degenerate cluster of points, not a real small person.
MIN_BOX_DIMENSION_PX = 20.0

# Padding added around the raw keypoint extent, as a fraction of the
# extent's own width/height. Keypoints mark JOINT CENTERS, not body
# silhouette edges -- the real person extends somewhat beyond the
# shoulder/hip/knee/ankle points (e.g. head above the nose, hands beyond
# wrists, feet beyond ankles). 15% is a conservative, documented estimate
# (not derived from a silhouette measurement, since MM-Fit provides no
# segmentation mask to measure against) -- chosen to meaningfully reduce
# systematic under-cropping without inflating the box enough to
# routinely include neighboring background/objects.
BBOX_PADDING_FRACTION = 0.15


@dataclass(frozen=True)
class BoundingBox:
    x1: float
    y1: float
    x2: float
    y2: float

    @property
    def width(self) -> float:
        return self.x2 - self.x1

    @property
    def height(self) -> float:
        return self.y2 - self.y1


def derive_bounding_box(
    coco17_xy: list[tuple[float, float]],
    image_width: int,
    image_height: int,
    padding_fraction: float = BBOX_PADDING_FRACTION,
    min_dimension_px: float = MIN_BOX_DIMENSION_PX,
) -> BoundingBox | None:
    """Derive a person bounding box from the extent of VALID keypoints.

    Returns None (never a fabricated box) if: fewer than 2 valid points
    exist, the resulting box has zero/negative area, or either dimension
    is below `min_dimension_px` after clipping to image bounds.
    """
    valid_points = [
        (x, y) for x, y in coco17_xy
        if not (math.isnan(x) or math.isnan(y))
        and 0.0 <= x <= image_width
        and 0.0 <= y <= image_height
    ]
    if len(valid_points) < 2:
        return None

    xs = [p[0] for p in valid_points]
    ys = [p[1] for p in valid_points]
    x1, x2 = min(xs), max(xs)
    y1, y2 = min(ys), max(ys)

    width, height = x2 - x1, y2 - y1
    pad_x, pad_y = width * padding_fraction, height * padding_fraction
    x1, x2 = x1 - pad_x, x2 + pad_x
    y1, y2 = y1 - pad_y, y2 + pad_y

    # Clip to image bounds -- never a box that extends outside the frame.
    x1 = max(0.0, x1)
    y1 = max(0.0, y1)
    x2 = min(float(image_width), x2)
    y2 = min(float(image_height), y2)

    if x2 <= x1 or y2 <= y1:
        return None
    if (x2 - x1) < min_dimension_px or (y2 - y1) < min_dimension_px:
        return None

    return BoundingBox(x1=x1, y1=y1, x2=x2, y2=y2)


def to_yolo_pose_label_line(
    bbox: BoundingBox,
    coco17_xy: list[tuple[float, float]],
    image_width: int,
    image_height: int,
    class_id: int = 0,
) -> str:
    """Build one normalized YOLO-Pose label line:
    `class cx cy w h kpt1_x kpt1_y kpt1_v ... kpt17_x kpt17_y kpt17_v`
    """
    cx = (bbox.x1 + bbox.x2) / 2 / image_width
    cy = (bbox.y1 + bbox.y2) / 2 / image_height
    w = bbox.width / image_width
    h = bbox.height / image_height

    fields = [str(class_id), f"{cx:.6f}", f"{cy:.6f}", f"{w:.6f}", f"{h:.6f}"]
    for x, y in coco17_xy:
        nx = min(1.0, max(0.0, x / image_width))
        ny = min(1.0, max(0.0, y / image_height))
        fields.extend([f"{nx:.6f}", f"{ny:.6f}", str(DEFAULT_KEYPOINT_VISIBILITY)])
    return " ".join(fields)
