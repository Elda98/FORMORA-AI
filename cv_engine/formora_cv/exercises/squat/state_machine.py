"""Squat movement state machine.

STANDING -> DESCENDING -> BOTTOM -> ASCENDING -> STANDING is one complete
repetition cycle. The state machine is directional: the ambiguous
"in-between" knee-angle zone (between the bottom and standing thresholds)
is disambiguated by the CURRENT state, not by the angle value alone — e.g.
an in-between angle means DESCENDING if we just left STANDING, or ASCENDING
if we just left BOTTOM. This is what makes "one low-angle frame" harmless:
a single frame's angle never determines the phase by itself.

Hysteresis: a candidate transition must be supported by
`config.min_consecutive_frames_for_transition` consecutive frames before it
is committed. This is what prevents one noisy frame from flipping the
state — see docs/SQUAT_CALIBRATION.md for how that value was derived from
real data.

Temporal continuity for missing signal: `config.max_invalid_frame_gap`
consecutive frames with no usable knee-angle reading (person not detected,
or all relevant keypoints INVALID) moves the machine to UNKNOWN rather than
guessing. Fewer than that many missing frames simply hold the last
confirmed state, unchanged, until a real reading resumes.
"""

from __future__ import annotations

from enum import Enum

from ...config.squat_config import SquatConfig, DEFAULT_SQUAT_CONFIG
from ...geometry.landmarks import KeypointQuality


class SquatPhase(Enum):
    STANDING = "standing"
    DESCENDING = "descending"
    BOTTOM = "bottom"
    ASCENDING = "ascending"
    UNKNOWN = "unknown"  # no reliable signal for too long


class SquatStateMachine:
    """Stateful — construct one instance per tracked person per video. Feed
    it one (knee_angle, quality) pair per frame via `update()`.
    """

    def __init__(self, config: SquatConfig = DEFAULT_SQUAT_CONFIG):
        self.config = config
        self.state = SquatPhase.UNKNOWN
        self._candidate_state: SquatPhase | None = None
        self._candidate_count = 0
        self._invalid_count = 0
        self._initialized = False

    def update(self, knee_angle: float | None, quality: KeypointQuality) -> SquatPhase:
        """Process one frame's smoothed knee angle + its quality tier.
        Returns the state AFTER processing this frame (which may be
        unchanged from before, if hysteresis hasn't been satisfied yet).
        """
        if knee_angle is None or quality == KeypointQuality.INVALID:
            self._invalid_count += 1
            if self._invalid_count >= self.config.max_invalid_frame_gap:
                self.state = SquatPhase.UNKNOWN
                self._candidate_state = None
                self._candidate_count = 0
                self._initialized = False
            return self.state

        self._invalid_count = 0

        if not self._initialized:
            candidate_initial = self._classify_initial(knee_angle)
            if candidate_initial == SquatPhase.UNKNOWN:
                # Ambiguous starting angle (neither clearly standing nor
                # clearly at the bottom) and no directional history exists
                # yet to disambiguate it — stay UNKNOWN and re-attempt on
                # every subsequent frame, rather than guessing a phase.
                # See docs/PHASE_02_RESULTS.md §Known bug fixed for why
                # this matters: guessing STANDING here previously caused a
                # clip that opens mid-movement (e.g. bending to pick up
                # equipment) to silently corrupt the first rep's boundaries.
                self.state = SquatPhase.UNKNOWN
                return self.state
            self.state = candidate_initial
            self._initialized = True
            self._candidate_state = None
            self._candidate_count = 0
            return self.state

        candidate = self._determine_candidate(knee_angle)

        if candidate == self.state:
            self._candidate_state = None
            self._candidate_count = 0
            return self.state

        if candidate == self._candidate_state:
            self._candidate_count += 1
        else:
            self._candidate_state = candidate
            self._candidate_count = 1

        if self._candidate_count >= self.config.min_consecutive_frames_for_transition:
            self.state = candidate
            self._candidate_state = None
            self._candidate_count = 0

        return self.state

    def reset(self) -> None:
        """Return the machine to its pre-first-frame state, e.g. before
        starting a new, unrelated video/track."""
        self.state = SquatPhase.UNKNOWN
        self._candidate_state = None
        self._candidate_count = 0
        self._invalid_count = 0
        self._initialized = False

    def _classify_initial(self, knee_angle: float) -> SquatPhase:
        """No transition history exists yet (first usable frame, or
        recovering from UNKNOWN) — classify directly from the angle using
        BOTH thresholds. An angle in the ambiguous middle zone (neither
        clearly standing nor clearly at the bottom) returns UNKNOWN rather
        than guessing — see the caller in `update()` for how that is
        handled (re-attempted every subsequent frame until it resolves).

        This was previously a single-threshold check (only compared
        against `bottom_knee_angle_deg`, defaulting everything else to
        STANDING) which silently mis-started rep tracking whenever a clip
        opened mid-movement — fixed after being caught by
        notebooks/04_squat_rep_counting.ipynb producing an implausibly long
        first rep on real video. See docs/PHASE_02_RESULTS.md §Known bug
        fixed.
        """
        cfg = self.config
        if knee_angle <= cfg.bottom_knee_angle_deg:
            return SquatPhase.BOTTOM
        if knee_angle >= cfg.standing_knee_angle_deg:
            return SquatPhase.STANDING
        return SquatPhase.UNKNOWN

    def _determine_candidate(self, knee_angle: float) -> SquatPhase:
        cfg = self.config
        if self.state == SquatPhase.STANDING:
            return SquatPhase.DESCENDING if knee_angle < cfg.standing_knee_angle_deg else SquatPhase.STANDING

        if self.state == SquatPhase.DESCENDING:
            if knee_angle <= cfg.bottom_knee_angle_deg:
                return SquatPhase.BOTTOM
            if knee_angle >= cfg.standing_knee_angle_deg:
                return SquatPhase.STANDING  # aborted descent, never reached bottom
            return SquatPhase.DESCENDING

        if self.state == SquatPhase.BOTTOM:
            return SquatPhase.ASCENDING if knee_angle > cfg.bottom_knee_angle_deg else SquatPhase.BOTTOM

        if self.state == SquatPhase.ASCENDING:
            if knee_angle >= cfg.standing_knee_angle_deg:
                return SquatPhase.STANDING
            if knee_angle <= cfg.bottom_knee_angle_deg:
                return SquatPhase.BOTTOM  # re-descended without fully standing (e.g. a pulse rep)
            return SquatPhase.ASCENDING

        # UNKNOWN or anything unexpected: classify fresh.
        return self._classify_initial(knee_angle)
