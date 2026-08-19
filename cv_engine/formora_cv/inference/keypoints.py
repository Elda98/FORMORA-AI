"""COCO-17 keypoint schema and structured parsing of Ultralytics pose results.

The keypoint order below is copied verbatim from the `kpt_names` block of
the Ultralytics-bundled `coco-pose.yaml` (this is the dataset yolo26n-pose
was pretrained on) — not assumed. See docs/PHASE_01_RESULTS.md for the
verification note.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..config.settings import PoseConfig, DEFAULT_POSE_CONFIG

COCO_KEYPOINT_NAMES: tuple[str, ...] = (
    "nose",
    "left_eye",
    "right_eye",
    "left_ear",
    "right_ear",
    "left_shoulder",
    "right_shoulder",
    "left_elbow",
    "right_elbow",
    "left_wrist",
    "right_wrist",
    "left_hip",
    "right_hip",
    "left_knee",
    "right_knee",
    "left_ankle",
    "right_ankle",
)

KEYPOINT_INDEX: dict[str, int] = {name: i for i, name in enumerate(COCO_KEYPOINT_NAMES)}

# Skeleton edges (pairs of keypoint names) used by both visualization and,
# later, geometry code. Matches the standard COCO human-pose skeleton.
SKELETON_EDGES: tuple[tuple[str, str], ...] = (
    ("left_shoulder", "right_shoulder"),
    ("left_shoulder", "left_elbow"),
    ("left_elbow", "left_wrist"),
    ("right_shoulder", "right_elbow"),
    ("right_elbow", "right_wrist"),
    ("left_shoulder", "left_hip"),
    ("right_shoulder", "right_hip"),
    ("left_hip", "right_hip"),
    ("left_hip", "left_knee"),
    ("left_knee", "left_ankle"),
    ("right_hip", "right_knee"),
    ("right_knee", "right_ankle"),
    ("nose", "left_eye"),
    ("nose", "right_eye"),
    ("left_eye", "left_ear"),
    ("right_eye", "right_ear"),
)


@dataclass(frozen=True)
class Keypoint:
    x: float
    y: float
    confidence: float

    @property
    def is_confident(self) -> bool:
        return self.confidence >= DEFAULT_POSE_CONFIG.keypoint_conf_threshold


@dataclass(frozen=True)
class PersonPose:
    """One detected person in one frame."""

    bbox_xyxy: tuple[float, float, float, float]
    bbox_confidence: float
    keypoints: dict[str, Keypoint]  # keyed by COCO_KEYPOINT_NAMES entries
    track_id: int | None = None

    @property
    def bbox_area(self) -> float:
        x1, y1, x2, y2 = self.bbox_xyxy
        return max(0.0, x2 - x1) * max(0.0, y2 - y1)

    def keypoint(self, name: str) -> Keypoint:
        if name not in KEYPOINT_INDEX:
            raise KeyError(f"Unknown keypoint name: {name!r}")
        return self.keypoints[name]


@dataclass(frozen=True)
class FramePoseResult:
    """All detected people in one frame/image."""

    frame_index: int
    people: list[PersonPose]

    @property
    def person_count(self) -> int:
        return len(self.people)


def parse_ultralytics_result(result, frame_index: int = 0) -> FramePoseResult:
    """Convert one Ultralytics `Results` object (from a pose model) into a
    structured FramePoseResult. Never raises on zero detections — returns an
    empty `people` list instead, so callers can decide how to handle that.
    """
    people: list[PersonPose] = []

    boxes = result.boxes
    kpts = result.keypoints

    if boxes is None or kpts is None or len(boxes) == 0:
        return FramePoseResult(frame_index=frame_index, people=people)

    boxes_xyxy = boxes.xyxy.cpu().numpy()
    boxes_conf = boxes.conf.cpu().numpy()
    kpts_data = kpts.data.cpu().numpy()  # shape: (n_people, 17, 3) -> x, y, conf

    track_ids = None
    if getattr(boxes, "id", None) is not None:
        track_ids = boxes.id.cpu().numpy()

    for i in range(boxes_xyxy.shape[0]):
        person_kpts: dict[str, Keypoint] = {}
        for j, name in enumerate(COCO_KEYPOINT_NAMES):
            if j < kpts_data.shape[1]:
                x, y, conf = kpts_data[i, j]
            else:
                x, y, conf = 0.0, 0.0, 0.0
            person_kpts[name] = Keypoint(x=float(x), y=float(y), confidence=float(conf))

        people.append(
            PersonPose(
                bbox_xyxy=tuple(float(v) for v in boxes_xyxy[i]),
                bbox_confidence=float(boxes_conf[i]),
                keypoints=person_kpts,
                track_id=int(track_ids[i]) if track_ids is not None else None,
            )
        )

    return FramePoseResult(frame_index=frame_index, people=people)


def select_primary_person(
    people: list[PersonPose], config: PoseConfig = DEFAULT_POSE_CONFIG
) -> PersonPose | None:
    """Deterministically pick the single "primary" person from a frame that
    may contain multiple detections. FORMORA's MVP analyzes one user; this
    function documents and enforces exactly how that one user is chosen
    rather than picking an arbitrary detection.

    Strategy is set in PoseConfig.primary_person_strategy:
      - "largest_bbox": the person with the largest bounding-box area
        (assumes the primary subject is closest to the camera — reasonable
        for a single-user home/gym recording setup).
      - "highest_confidence": the person with the highest detection
        confidence.

    Returns None if `people` is empty.
    """
    if not people:
        return None

    if config.primary_person_strategy == "largest_bbox":
        return max(people, key=lambda p: p.bbox_area)
    elif config.primary_person_strategy == "highest_confidence":
        return max(people, key=lambda p: p.bbox_confidence)
    else:
        raise ValueError(
            f"Unknown primary_person_strategy: {config.primary_person_strategy!r}"
        )
