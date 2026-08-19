"""Shared types for the session pipeline — the per-frame trace and raw
session output that Phase 3's form analyzer consumes, in addition to
Phase 2's RepRecord list.

Phase 2's RepRecord is a per-rep SUMMARY (min knee angle, duration, etc.)
and deliberately does not carry per-frame history. Phase 3's form metrics
(knee alignment trajectory, torso range within a rep) need that per-frame
history, so this module exposes it as a first-class, typed, reusable
artifact — not something recomputed ad hoc inside a notebook. See
docs/PHASE_03_RESULTS.md §Form Analyzer Architecture.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ..exercises.squat.rep_counter import RepRecord
from ..exercises.squat.state_machine import SquatPhase
from ..geometry.landmarks import KeypointQuality, SquatLandmarks
from ..geometry.squat_geometry import SquatFrameSignals
from ..tracking.video_io import VideoMetadata


@dataclass(frozen=True)
class FrameSample:
    """Everything computed for one frame during a session pipeline run."""

    frame_index: int
    timestamp_s: float
    primary_detected: bool
    landmarks: SquatLandmarks | None
    signals: SquatFrameSignals | None  # unsmoothed, straight from compute_squat_frame_signals
    smoothed_knee_angle: float | None
    quality: KeypointQuality
    phase: SquatPhase
    rep_count_so_far: int
    mean_keypoint_confidence: float | None


@dataclass
class SessionRawData:
    """Raw output of running the full Phase 1+2 pipeline on one video —
    the input to Phase 3's form analyzer. Never mutated after construction
    except for the fields explicitly meant to accumulate during the run.
    """

    video_meta: VideoMetadata
    frames: list[FrameSample] = field(default_factory=list)
    reps: list[RepRecord] = field(default_factory=list)
    rep_count: int = 0
    dropped_incomplete_reps: int = 0
    unknown_frame_count: int = 0
    track_switch_events: list[int] = field(default_factory=list)
    elapsed_seconds: float = 0.0

    def frames_for_rep(self, rep: RepRecord) -> list[FrameSample]:
        """All FrameSamples within [rep.start_frame, rep.end_frame], the
        window the form analyzer measures a repetition's metrics over.
        """
        return [f for f in self.frames if rep.start_frame <= f.frame_index <= rep.end_frame]
