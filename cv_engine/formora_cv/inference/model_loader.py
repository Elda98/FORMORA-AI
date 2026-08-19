"""Loads and centrally configures the Ultralytics YOLO Pose model.

This module has exactly one job: return a ready-to-use `YOLO` model instance
on the configured device. It knows nothing about squats, keypoints as
domain objects, or visualization.
"""

from __future__ import annotations

from pathlib import Path

from ultralytics import YOLO

from ..config.settings import PoseConfig, DEFAULT_POSE_CONFIG


def load_pose_model(config: PoseConfig = DEFAULT_POSE_CONFIG) -> YOLO:
    """Load the configured Ultralytics pose model.

    If the weights file does not exist locally yet, Ultralytics will
    download the official pretrained checkpoint from its GitHub release
    assets on first use (real network fetch, not a stub) and this function
    then moves it into `models/pretrained/` to match the project's
    directory convention.
    """
    model_path = Path(config.model_path)

    if model_path.is_file():
        model = YOLO(str(model_path))
    else:
        # Not present locally yet — let Ultralytics resolve/download the
        # official checkpoint by name, then relocate it into place.
        model_name = model_path.name
        model = YOLO(model_name)
        downloaded = Path(model_name)
        if downloaded.is_file():
            model_path.parent.mkdir(parents=True, exist_ok=True)
            downloaded.replace(model_path)

    model.to(config.device)
    return model
