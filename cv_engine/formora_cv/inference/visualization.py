"""Draw pose skeletons/keypoints/bounding boxes on frames.

Pure visualization — takes structured pose data in, returns an annotated
copy of the frame. Never runs inference itself.
"""

from __future__ import annotations

import cv2
import numpy as np

from ..config.settings import PoseConfig, DEFAULT_POSE_CONFIG
from ..exceptions import UnreadableMediaError
from .keypoints import FramePoseResult, PersonPose, SKELETON_EDGES

BOX_COLOR = (56, 189, 158)  # BGR — confident keypoint / bbox
LOW_CONF_COLOR = (128, 128, 128)  # BGR — below-threshold keypoint
SKELETON_COLOR = (255, 200, 40)  # BGR
PRIMARY_LABEL_COLOR = (255, 255, 255)


def _draw_person(
    frame: np.ndarray, person: PersonPose, config: PoseConfig, is_primary: bool
) -> None:
    x1, y1, x2, y2 = (int(round(v)) for v in person.bbox_xyxy)
    box_color = BOX_COLOR if is_primary else LOW_CONF_COLOR
    cv2.rectangle(frame, (x1, y1), (x2, y2), box_color, 2)

    label = f"person {person.bbox_confidence:.2f}"
    if person.track_id is not None:
        label = f"id={person.track_id} " + label
    if is_primary:
        label = "[primary] " + label
    cv2.putText(
        frame, label, (x1, max(0, y1 - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.5,
        PRIMARY_LABEL_COLOR, 1, cv2.LINE_AA,
    )

    for name_a, name_b in SKELETON_EDGES:
        kp_a, kp_b = person.keypoints[name_a], person.keypoints[name_b]
        if kp_a.confidence < config.keypoint_conf_threshold or kp_b.confidence < config.keypoint_conf_threshold:
            continue
        pt_a = (int(round(kp_a.x)), int(round(kp_a.y)))
        pt_b = (int(round(kp_b.x)), int(round(kp_b.y)))
        cv2.line(frame, pt_a, pt_b, SKELETON_COLOR, 2, cv2.LINE_AA)

    for kp in person.keypoints.values():
        color = BOX_COLOR if kp.confidence >= config.keypoint_conf_threshold else LOW_CONF_COLOR
        cv2.circle(frame, (int(round(kp.x)), int(round(kp.y))), 4, color, -1, cv2.LINE_AA)


def draw_pose(
    frame: np.ndarray,
    pose_result: FramePoseResult,
    primary_person: PersonPose | None = None,
    config: PoseConfig = DEFAULT_POSE_CONFIG,
) -> np.ndarray:
    """Return an annotated COPY of `frame` with skeleton/keypoints/bboxes
    drawn for every detected person. The primary person (if given) is
    highlighted distinctly from other detected people.
    """
    if frame is None or not isinstance(frame, np.ndarray) or frame.size == 0:
        raise UnreadableMediaError("draw_pose received an invalid/empty frame")

    annotated = frame.copy()

    if pose_result.person_count == 0:
        cv2.putText(
            annotated, "no person detected", (12, 30), cv2.FONT_HERSHEY_SIMPLEX,
            0.7, (0, 0, 255), 2, cv2.LINE_AA,
        )
        return annotated

    for person in pose_result.people:
        _draw_person(annotated, person, config, is_primary=(person is primary_person))

    return annotated
