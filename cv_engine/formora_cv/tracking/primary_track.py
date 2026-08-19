"""Primary-person continuity across frames.

Phase 1's `select_primary_person` (largest bounding box) runs independently
on every frame — nothing stops it from picking a *different* person if the
original subject briefly leaves frame and someone else becomes the largest
detection. For rep counting that would silently blend two different
people's movement into one "session," which is worse than just losing
track. `PrimaryTrackSelector` adds continuity on top of the existing
per-frame selection:

- Once a primary person's track ID is established, prefer that SAME track
  ID on subsequent frames, even if another detection now has a larger box.
- If the original track ID is missing for up to `config.max_invalid_frame_gap`
  consecutive frames, keep waiting for it rather than immediately adopting
  a different person.
- Only after that gap expires does it fall back to Phase 1's largest-bbox
  selection among whoever is currently visible — and this is reported via
  `track_switched=True` so callers (the rep counter / session pipeline)
  can flag the analysis as uncertain around that point, rather than
  silently continuing as if nothing happened.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..config.settings import PoseConfig, DEFAULT_POSE_CONFIG
from ..config.squat_config import SquatConfig, DEFAULT_SQUAT_CONFIG
from ..inference.keypoints import PersonPose, select_primary_person


@dataclass(frozen=True)
class PrimarySelection:
    person: PersonPose | None
    track_switched: bool  # True if the primary identity changed THIS frame
    frames_since_seen: int  # consecutive frames the current primary track has been missing (0 if present this frame)


class PrimaryTrackSelector:
    """Stateful — construct one instance per video."""

    def __init__(
        self,
        pose_config: PoseConfig = DEFAULT_POSE_CONFIG,
        squat_config: SquatConfig = DEFAULT_SQUAT_CONFIG,
    ):
        self.pose_config = pose_config
        self.squat_config = squat_config
        self.primary_track_id: int | None = None
        self._frames_missing = 0

    def select(self, people: list[PersonPose]) -> PrimarySelection:
        # Try to keep following the established track ID first.
        if self.primary_track_id is not None:
            match = next((p for p in people if p.track_id == self.primary_track_id), None)
            if match is not None:
                self._frames_missing = 0
                return PrimarySelection(person=match, track_switched=False, frames_since_seen=0)

            self._frames_missing += 1
            if self._frames_missing < self.squat_config.max_invalid_frame_gap:
                # Still within the grace period — do not adopt a different
                # person yet, even if one is visible this frame.
                return PrimarySelection(person=None, track_switched=False, frames_since_seen=self._frames_missing)

        # No established track (first frame), or the grace period expired —
        # fall back to the Phase 1 largest-bbox selection strategy.
        new_primary = select_primary_person(people, self.pose_config)
        if new_primary is None:
            self._frames_missing += 1
            return PrimarySelection(person=None, track_switched=False, frames_since_seen=self._frames_missing)

        switched = self.primary_track_id is not None and new_primary.track_id != self.primary_track_id
        self.primary_track_id = new_primary.track_id
        self._frames_missing = 0
        return PrimarySelection(person=new_primary, track_switched=switched, frames_since_seen=0)

    def reset(self) -> None:
        self.primary_track_id = None
        self._frames_missing = 0
