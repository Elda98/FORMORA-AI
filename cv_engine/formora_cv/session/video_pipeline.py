"""Reusable end-to-end session pipeline: OpenCV frame reading -> tracked
pose inference -> primary-person continuity -> smoothed geometry ->
squat state machine -> rep counter, capturing a full per-frame trace
alongside Phase 2's RepRecord list.

This is the Phase 0-architecture "session engine" — it exists so
Notebook 04 (Phase 2) and Notebook 05 (Phase 3) call the SAME pipeline
code instead of each notebook re-implementing the frame loop. Extracted
from notebooks/04_squat_rep_counting.ipynb's processing function with no
behavior change — see docs/DECISIONS.md for the justification (Phase 3
needs the per-frame trace that notebook-local code didn't expose as a
reusable artifact).
"""

from __future__ import annotations

import time
from pathlib import Path

import numpy as np

from ..config.settings import PoseConfig
from ..config.squat_config import SquatConfig, DEFAULT_SQUAT_CONFIG
from ..inference import load_pose_model
from ..tracking import read_video_metadata, iterate_frames, track_frame, PrimaryTrackSelector
from ..geometry import (
    extract_squat_landmarks,
    compute_standing_reference,
    compute_squat_frame_signals,
    MovingAverageSmoother,
)
from ..geometry.landmarks import REQUIRED_KEYPOINT_NAMES, KeypointQuality
from ..exercises.squat import RepCounter
from .types import FrameSample, SessionRawData


def run_squat_session(
    video_path: str | Path,
    squat_config: SquatConfig = DEFAULT_SQUAT_CONFIG,
    pose_config: PoseConfig | None = None,
) -> SessionRawData:
    """Run the complete Phase 1+2 pipeline on one video and return the raw
    per-frame trace plus rep records. Does no form analysis itself — that
    is Phase 3's job, consuming this function's output.
    """
    pose_config = pose_config or PoseConfig()
    meta = read_video_metadata(video_path)
    model = load_pose_model(pose_config)  # fresh model -> fresh tracker state

    selector = PrimaryTrackSelector(pose_config, squat_config)
    counter = RepCounter(squat_config)
    knee_smoother = MovingAverageSmoother(squat_config.smoothing_window_frames)

    standing_reference = None
    reference_buffer = []

    data = SessionRawData(video_meta=meta)

    t0 = time.perf_counter()
    for frame_index, frame in iterate_frames(video_path):
        outcome = track_frame(frame, model, frame_index=frame_index)
        selection = selector.select(outcome.pose_result.people)
        primary = selection.person
        if selection.track_switched:
            data.track_switch_events.append(frame_index)

        landmarks = extract_squat_landmarks(primary) if primary is not None else None

        if landmarks is not None and standing_reference is None:
            reference_buffer.append(landmarks)
            if len(reference_buffer) >= squat_config.standing_reference_frames:
                standing_reference = compute_standing_reference(reference_buffer, squat_config)

        if landmarks is not None:
            signals = compute_squat_frame_signals(landmarks, squat_config, standing_reference)
            mean_conf = float(np.mean([getattr(landmarks, n).confidence for n in REQUIRED_KEYPOINT_NAMES]))
        else:
            signals = None
            mean_conf = None

        raw_knee = signals.knee_angle if signals else None
        smoothed_knee = knee_smoother.update(raw_knee)
        quality = signals.knee_angle_quality if signals else KeypointQuality.INVALID

        phase = counter.update(
            frame_index=frame_index,
            timestamp_s=frame_index / meta.fps,
            knee_angle=smoothed_knee,
            quality=quality,
            depth_signal=signals.depth_signal if signals else None,
            mean_confidence=mean_conf,
        )

        data.frames.append(
            FrameSample(
                frame_index=frame_index,
                timestamp_s=frame_index / meta.fps,
                primary_detected=primary is not None,
                landmarks=landmarks,
                signals=signals,
                smoothed_knee_angle=smoothed_knee,
                quality=quality,
                phase=phase,
                rep_count_so_far=counter.rep_count,
                mean_keypoint_confidence=mean_conf,
            )
        )

    data.elapsed_seconds = time.perf_counter() - t0
    data.reps = counter.reps
    data.rep_count = counter.rep_count
    data.dropped_incomplete_reps = counter.dropped_incomplete_reps
    data.unknown_frame_count = counter.unknown_frame_count
    return data
