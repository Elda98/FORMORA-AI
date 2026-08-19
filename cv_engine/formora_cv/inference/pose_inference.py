"""Run real Ultralytics YOLO Pose inference on images or video frames.

Two entry points:
  - run_image_inference: takes a file path, handles all file-level error
    checking (missing file, unreadable image).
  - run_frame_inference: takes an already-decoded frame (numpy array), for
    use inside a video-processing loop where the caller owns frame reading.

Both return the structured `FramePoseResult` (see keypoints.py) alongside
the raw Ultralytics `Results` object (needed by visualization.py, which
can optionally use Ultralytics' own `.plot()` for comparison/debugging).
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
from ultralytics import YOLO

from ..config.settings import PoseConfig, DEFAULT_POSE_CONFIG
from ..exceptions import InputNotFoundError, UnreadableMediaError, UnsupportedInputError
from .keypoints import FramePoseResult, parse_ultralytics_result

SUPPORTED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


@dataclass
class InferenceOutcome:
    """Structured result of one inference call: parsed pose data, the raw
    Ultralytics result (for visualization/debugging), and timing.
    """

    pose_result: FramePoseResult
    raw_result: object
    inference_seconds: float


def _load_image(path: Path) -> np.ndarray:
    if not path.exists():
        raise InputNotFoundError(f"Image file not found: {path}")
    if path.suffix.lower() not in SUPPORTED_IMAGE_EXTENSIONS:
        raise UnsupportedInputError(
            f"Unsupported image extension {path.suffix!r} for {path} "
            f"(supported: {sorted(SUPPORTED_IMAGE_EXTENSIONS)})"
        )
    image = cv2.imread(str(path))
    if image is None:
        raise UnreadableMediaError(f"OpenCV could not decode image: {path}")
    return image


def run_image_inference(
    image_path: str | Path,
    model: YOLO,
    config: PoseConfig = DEFAULT_POSE_CONFIG,
    frame_index: int = 0,
) -> InferenceOutcome:
    """Run real pose inference on a single image file. Raises
    InputNotFoundError / UnsupportedInputError / UnreadableMediaError for
    bad input rather than failing silently or returning fabricated data.
    """
    path = Path(image_path)
    image = _load_image(path)
    return run_frame_inference(image, model, config, frame_index=frame_index)


def run_frame_inference(
    frame: np.ndarray,
    model: YOLO,
    config: PoseConfig = DEFAULT_POSE_CONFIG,
    frame_index: int = 0,
) -> InferenceOutcome:
    """Run real pose inference on an already-decoded frame (BGR numpy array,
    as produced by cv2.imread / cv2.VideoCapture.read).
    """
    if frame is None or not isinstance(frame, np.ndarray) or frame.size == 0:
        raise UnreadableMediaError(f"Invalid frame passed to inference (frame_index={frame_index})")

    t0 = time.perf_counter()
    results = model.predict(
        source=frame,
        device=config.device,
        conf=config.conf_threshold,
        iou=config.iou_threshold,
        verbose=False,
    )
    elapsed = time.perf_counter() - t0

    raw_result = results[0]
    pose_result = parse_ultralytics_result(raw_result, frame_index=frame_index)

    return InferenceOutcome(
        pose_result=pose_result, raw_result=raw_result, inference_seconds=elapsed
    )
