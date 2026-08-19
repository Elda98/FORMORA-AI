"""Configuration for the squat geometry/movement engine (Phase 2).

Every threshold below is a named, documented field — never a magic number
inside geometry/state-machine logic. Fields marked "CALIBRATED" were set
from the real calibration experiment in `notebooks/03_squat_geometry.ipynb`
against real video data; see `docs/SQUAT_CALIBRATION.md` for the evidence
behind each value. Nothing here was guessed without later being checked
against real observed signals.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SquatConfig:
    # --- Keypoint confidence classification (GOOD / LOW_CONFIDENCE / INVALID) ---
    # A keypoint at or above this confidence is GOOD. Reuses the same 0.5
    # cutoff established in Phase 1 (PoseConfig.keypoint_conf_threshold) so
    # there's one consistent meaning of "confident enough" across the codebase.
    keypoint_good_conf: float = 0.5
    # Below this, a keypoint is INVALID (treated as not detected at all,
    # never used in a calculation). Between this and keypoint_good_conf is
    # LOW_CONFIDENCE (used, but flagged — see docs/PHASE_02_RESULTS.md
    # §Confidence Strategy for how downstream code treats each tier).
    # CALIBRATED: see docs/SQUAT_CALIBRATION.md §Confidence distribution.
    keypoint_invalid_conf: float = 0.15

    # --- Temporal smoothing (see geometry/smoothing.py) ---
    # Moving-average window, in frames. CALIBRATED (notebooks/03, 2026-08-19):
    # jitter dropped from 1.71 deg/frame (raw) to 1.37 deg/frame at window=5,
    # with diminishing returns beyond that (1.33 at 7, 1.30 at 9). See
    # docs/SQUAT_CALIBRATION.md §Smoothing window selection.
    smoothing_window_frames: int = 5

    # --- Standing reference (see geometry/normalization.py) ---
    # Number of initial valid frames averaged to establish the "standing"
    # baseline (hip height, leg length) that depth is measured against.
    # Assumes the clip begins at or near a standing position — a documented
    # limitation, not a hidden assumption (docs/PHASE_02_RESULTS.md).
    standing_reference_frames: int = 15

    # --- Squat state machine thresholds (see exercises/squat/state_machine.py) ---
    # Knee angle (degrees) at/above which the person is considered standing.
    # CALIBRATED (notebooks/03 + notebooks/04, 2026-08-19; corrected from an
    # initial 178.0 deg). The 90th-percentile-based value of 178.0 deg
    # LOOKED reasonable as a descriptive statistic but sits INSIDE the tight
    # standing cluster (which spans roughly 174-179 deg with ~1.4 deg/frame
    # natural jitter) rather than at its outer boundary — running it through
    # the real sequential state machine on real video produced only 2 of 6
    # true reps, because ordinary standing sway kept dipping below 178 for
    # 3+ consecutive frames and falsely triggering DESCENDING. Corrected by
    # grid-searching candidate thresholds directly against the rep counter's
    # output on both real calibration videos: every value from 150-170 deg
    # correctly recovered the full manually-verified ground truth (6/6 and
    # 2/2 reps); 165 was chosen from the middle of that working range for
    # margin on both sides. See docs/SQUAT_CALIBRATION.md §Threshold
    # correction for the full methodology and evidence.
    standing_knee_angle_deg: float = 165.0
    # Knee angle (degrees) at/below which the person is considered at the
    # bottom of the squat. CALIBRATED (notebooks/03, 2026-08-19): 10th
    # percentile of the smoothed knee-angle signal (42.4 deg). The second
    # video's 10th pct was 56.6 deg — a real disagreement discussed in
    # docs/SQUAT_CALIBRATION.md (different depth reached, not a bug).
    bottom_knee_angle_deg: float = 42.0
    # A state transition only takes effect after this many CONSECUTIVE
    # frames agree — this is the hysteresis/minimum-duration mechanism that
    # prevents one noisy frame from flipping the state. CALIBRATED
    # (notebooks/03, 2026-08-19): chosen from the ~136 deg gap between the
    # two thresholds above versus ~1.4 deg/frame smoothed jitter — NOT from
    # the 17-frame shortest real bottom-phase dwell time (that measures
    # phase duration, not transition-confirmation speed; see
    # docs/SQUAT_CALIBRATION.md §Hysteresis for the full reasoning,
    # including the initial mistake this corrects).
    min_consecutive_frames_for_transition: int = 3

    # --- Temporal continuity for missing/invalid frames ---
    # How many consecutive frames with no usable knee-angle signal (INVALID
    # confidence or person not detected) are tolerated before the state
    # machine gives up holding its last state and reports UNKNOWN instead.
    max_invalid_frame_gap: int = 10


DEFAULT_SQUAT_CONFIG = SquatConfig()
