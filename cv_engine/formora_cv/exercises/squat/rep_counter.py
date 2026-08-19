"""Repetition counting on top of the squat state machine.

A repetition is counted exactly once, on the ASCENDING -> STANDING
transition — i.e. only when a full STANDING -> DESCENDING -> BOTTOM ->
ASCENDING -> STANDING cycle completes. Reaching a low knee angle, or
entering DESCENDING/BOTTOM, never increments the count by itself (see
docs/PHASE_02_RESULTS.md §Repetition Counting Logic).

This module produces only measurable, technical metadata per rep
(RepRecord) — no "good form"/"bad form" judgment. That boundary is
deliberate: form scoring is a later phase's responsibility (see
docs/CAPSTONE_MAPPING.md and docs/DECISIONS.md).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .state_machine import SquatPhase, SquatStateMachine
from ...config.squat_config import SquatConfig, DEFAULT_SQUAT_CONFIG
from ...geometry.landmarks import KeypointQuality


@dataclass
class RepRecord:
    rep_number: int
    start_frame: int
    bottom_frame: int
    end_frame: int
    start_time_s: float
    end_time_s: float
    duration_seconds: float
    minimum_knee_angle: float | None
    maximum_depth_signal: float | None
    average_confidence: float | None
    movement_quality_signal: str  # "normal" | "flagged" — purely technical, not a form judgment
    detected_issues: list[str] = field(default_factory=list)


class RepCounter:
    """Stateful — construct one instance per tracked person per video."""

    def __init__(self, config: SquatConfig = DEFAULT_SQUAT_CONFIG):
        self.config = config
        self.state_machine = SquatStateMachine(config)
        self.rep_count = 0
        self.reps: list[RepRecord] = []

        # Reps that started (DESCENDING began) but never completed because
        # the signal went UNKNOWN before returning to STANDING — dropped,
        # never counted. Tracked for transparency (see docs/PHASE_02_RESULTS.md
        # §Multiple People / Continuity).
        self.dropped_incomplete_reps = 0
        self.unknown_frame_count = 0

        self._rep_start_frame: int | None = None
        self._rep_start_time: float | None = None
        self._bottom_frame: int | None = None
        self._min_knee_angle: float | None = None
        self._max_depth_signal: float | None = None
        self._confidences: list[float] = []

    def update(
        self,
        frame_index: int,
        timestamp_s: float,
        knee_angle: float | None,
        quality: KeypointQuality,
        depth_signal: float | None = None,
        mean_confidence: float | None = None,
    ) -> SquatPhase:
        prev_state = self.state_machine.state
        new_state = self.state_machine.update(knee_angle, quality)

        if new_state == SquatPhase.UNKNOWN:
            self.unknown_frame_count += 1
            if self._rep_start_frame is not None:
                # A rep was in progress when the signal was lost — drop it
                # rather than guess how it would have finished.
                self.dropped_incomplete_reps += 1
                self._reset_in_progress_rep()
            return new_state

        rep_just_started = prev_state == SquatPhase.STANDING and new_state == SquatPhase.DESCENDING
        if rep_just_started:
            self._rep_start_frame = frame_index
            self._rep_start_time = timestamp_s
            self._min_knee_angle = knee_angle
            self._max_depth_signal = depth_signal
            self._bottom_frame = None
            self._confidences = []

        in_progress = new_state in (SquatPhase.DESCENDING, SquatPhase.BOTTOM, SquatPhase.ASCENDING)
        if in_progress and self._rep_start_frame is not None:
            # bottom_frame tracks the frame of the DEEPEST raw angle
            # observed during the rep, regardless of which hysteresis-
            # confirmed phase label was active that frame. Gating this on
            # `new_state == BOTTOM` would miss it: hysteresis delays the
            # BOTTOM label by design (see state_machine.py), so the true
            # minimum angle is very often reached a few frames before the
            # label catches up — by then this "new minimum" check would
            # already be false and bottom_frame would never be set.
            if knee_angle is not None and (self._min_knee_angle is None or knee_angle < self._min_knee_angle):
                self._min_knee_angle = knee_angle
                self._bottom_frame = frame_index
            if depth_signal is not None and (self._max_depth_signal is None or depth_signal > self._max_depth_signal):
                self._max_depth_signal = depth_signal
            if mean_confidence is not None:
                self._confidences.append(mean_confidence)

        rep_just_completed = (
            prev_state == SquatPhase.ASCENDING
            and new_state == SquatPhase.STANDING
            and self._rep_start_frame is not None
        )
        if rep_just_completed:
            self._finalize_rep(frame_index, timestamp_s)

        return new_state

    def _finalize_rep(self, end_frame: int, end_time: float) -> None:
        self.rep_count += 1
        avg_conf = sum(self._confidences) / len(self._confidences) if self._confidences else None

        issues: list[str] = []
        if avg_conf is not None and avg_conf < self.config.keypoint_good_conf:
            issues.append("low_average_confidence")
        if self._bottom_frame is None:
            issues.append("no_bottom_frame_recorded")

        self.reps.append(
            RepRecord(
                rep_number=self.rep_count,
                start_frame=self._rep_start_frame,
                bottom_frame=self._bottom_frame if self._bottom_frame is not None else end_frame,
                end_frame=end_frame,
                start_time_s=self._rep_start_time,
                end_time_s=end_time,
                duration_seconds=end_time - self._rep_start_time,
                minimum_knee_angle=self._min_knee_angle,
                maximum_depth_signal=self._max_depth_signal,
                average_confidence=avg_conf,
                movement_quality_signal="flagged" if issues else "normal",
                detected_issues=issues,
            )
        )
        self._reset_in_progress_rep()

    def _reset_in_progress_rep(self) -> None:
        self._rep_start_frame = None
        self._rep_start_time = None
        self._bottom_frame = None
        self._min_knee_angle = None
        self._max_depth_signal = None
        self._confidences = []

    def reset(self) -> None:
        """Full reset — rep count, history, and the underlying state
        machine — for reuse on a new, unrelated video."""
        self.state_machine.reset()
        self.rep_count = 0
        self.reps = []
        self.dropped_incomplete_reps = 0
        self.unknown_frame_count = 0
        self._reset_in_progress_rep()
