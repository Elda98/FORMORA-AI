"""OpenCV video I/O: opening files, reading metadata, iterating frames.

This module owns "OpenCV Frame Processing" from the architecture pipeline
(docs/ARCHITECTURE.md §2) — it knows nothing about pose models or tracking,
only about reading real video files frame-by-frame.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

import cv2
import numpy as np

from ..exceptions import InputNotFoundError, UnreadableMediaError, UnsupportedInputError

SUPPORTED_VIDEO_EXTENSIONS = {".mp4", ".webm", ".avi", ".mov", ".mkv", ".ogv"}


@dataclass(frozen=True)
class VideoMetadata:
    path: Path
    fps: float
    frame_count: int
    width: int
    height: int

    @property
    def duration_seconds(self) -> float:
        if self.fps <= 0:
            return 0.0
        return self.frame_count / self.fps

    @property
    def orientation(self) -> str:
        return "portrait" if self.height > self.width else "landscape"


def open_video(video_path: str | Path) -> cv2.VideoCapture:
    """Open a video file with OpenCV, raising specific errors for bad input
    rather than returning a capture object that silently fails on read().
    """
    path = Path(video_path)
    if not path.exists():
        raise InputNotFoundError(f"Video file not found: {path}")
    if path.suffix.lower() not in SUPPORTED_VIDEO_EXTENSIONS:
        raise UnsupportedInputError(
            f"Unsupported video extension {path.suffix!r} for {path} "
            f"(supported: {sorted(SUPPORTED_VIDEO_EXTENSIONS)})"
        )

    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        cap.release()
        raise UnreadableMediaError(f"OpenCV could not open video: {path}")
    return cap


def read_video_metadata(video_path: str | Path) -> VideoMetadata:
    """Open, read metadata, and release — does not leave a capture open."""
    path = Path(video_path)
    cap = open_video(path)
    try:
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    finally:
        cap.release()

    if width <= 0 or height <= 0:
        raise UnreadableMediaError(f"Video opened but reported invalid dimensions: {path}")

    return VideoMetadata(path=path, fps=fps, frame_count=frame_count, width=width, height=height)


def iterate_frames(video_path: str | Path) -> Iterator[tuple[int, np.ndarray]]:
    """Yield (frame_index, frame) for every readable frame in the video.

    Stops cleanly at end-of-stream. If a frame in the middle of the video
    fails to decode, raises UnreadableMediaError rather than silently
    truncating the output — callers should know processing was cut short.
    """
    cap = open_video(video_path)
    frame_index = 0
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break  # normal end of stream
            if frame is None or frame.size == 0:
                raise UnreadableMediaError(
                    f"Failed to decode frame {frame_index} of {video_path}"
                )
            yield frame_index, frame
            frame_index += 1
    finally:
        cap.release()
