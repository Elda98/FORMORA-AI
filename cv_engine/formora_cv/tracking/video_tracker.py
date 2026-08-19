"""Persistent person tracking across video frames, using Ultralytics'
built-in tracker integration on top of the pose model.

Persistence strategy: `model.track(..., persist=True)` is called once per
frame (frames supplied by our own OpenCV loop in video_io.py) with
`persist=True`, which tells Ultralytics to keep the tracker's internal
state (track history, ID assignment) alive across separate calls instead of
resetting it each time — this is the documented mechanism for driving
Ultralytics tracking from a custom frame-by-frame loop rather than handing
it a whole video path. ByteTrack is used as the default tracker: it is
motion-only (no appearance re-identification model to load/run), which
keeps it CPU-cheap relative to BoT-SORT.
"""

from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np
from ultralytics import YOLO

from ..config.settings import PoseConfig, DEFAULT_POSE_CONFIG
from ..exceptions import UnreadableMediaError
from ..inference.keypoints import FramePoseResult, parse_ultralytics_result

DEFAULT_TRACKER = "bytetrack.yaml"


@dataclass
class TrackingOutcome:
    pose_result: FramePoseResult
    raw_result: object
    inference_seconds: float


def track_frame(
    frame: np.ndarray,
    model: YOLO,
    config: PoseConfig = DEFAULT_POSE_CONFIG,
    frame_index: int = 0,
    tracker: str = DEFAULT_TRACKER,
) -> TrackingOutcome:
    """Run real tracked pose inference on one frame. Must be called with the
    SAME `model` instance across consecutive frames of the same video, with
    persist=True (handled internally), for track IDs to remain stable.
    Call `model.predictor.trackers[0].reset()` (or simply start a fresh
    `YOLO` instance) before tracking a new, unrelated video.
    """
    if frame is None or not isinstance(frame, np.ndarray) or frame.size == 0:
        raise UnreadableMediaError(f"Invalid frame passed to tracking (frame_index={frame_index})")

    t0 = time.perf_counter()
    results = model.track(
        source=frame,
        persist=True,
        tracker=tracker,
        device=config.device,
        conf=config.conf_threshold,
        iou=config.iou_threshold,
        verbose=False,
    )
    elapsed = time.perf_counter() - t0

    raw_result = results[0]
    pose_result = parse_ultralytics_result(raw_result, frame_index=frame_index)

    return TrackingOutcome(
        pose_result=pose_result, raw_result=raw_result, inference_seconds=elapsed
    )
