"""Centralized configuration for the FORMORA CV pipeline.

No thresholds or paths are hard-coded inside inference/visualization logic —
they are defined here, once, so they can be inspected, overridden, and
(later) calibrated in one place. See docs/DECISIONS.md for the rationale
behind specific default values.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


def find_repo_root(start: Path | None = None) -> Path:
    """Walk upward from `start` (default: this file) to find the FORMORA AI
    repo root, identified by the presence of a `docs/ARCHITECTURE.md` marker.

    Raises FileNotFoundError if no such root is found — this is a real
    environment problem, not something to silently guess around.
    """
    current = (start or Path(__file__)).resolve()
    for candidate in [current] + list(current.parents):
        if (candidate / "docs" / "ARCHITECTURE.md").is_file():
            return candidate
    raise FileNotFoundError(
        "Could not locate FORMORA AI repo root (no docs/ARCHITECTURE.md found "
        "in any parent directory of " + str(current) + ")"
    )


@dataclass(frozen=True)
class PoseConfig:
    """Configuration for pose inference. All fields have documented defaults."""

    # Model selection — see docs/PHASE_01_RESULTS.md for why yolo26n-pose was
    # chosen (smallest official Ultralytics pose model, CPU-appropriate).
    model_path: Path = field(
        default_factory=lambda: find_repo_root() / "models" / "pretrained" / "yolo26n-pose.pt"
    )
    device: str = "cpu"  # no NVIDIA GPU available on this machine (docs/DECISIONS.md D001)

    # Ultralytics inference thresholds.
    conf_threshold: float = 0.25  # minimum box confidence to keep a detection
    iou_threshold: float = 0.70  # NMS IoU threshold (Ultralytics default)

    # Per-keypoint visibility/confidence threshold. Keypoints below this are
    # still returned (never dropped silently) but flagged as low-confidence
    # so downstream geometry code can choose to ignore them.
    keypoint_conf_threshold: float = 0.5

    # Multiple-people handling (see docs/PHASE_01_RESULTS.md §Multiple People):
    # "largest_bbox" assumes the primary subject is closest to the camera
    # (largest bounding box) — a reasonable default for a single-user home/
    # gym setup filming themselves. "highest_confidence" is the alternative,
    # selectable when the largest-subject assumption doesn't hold.
    primary_person_strategy: str = "largest_bbox"  # "largest_bbox" | "highest_confidence"


DEFAULT_POSE_CONFIG = PoseConfig()
