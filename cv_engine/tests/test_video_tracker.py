import numpy as np
import pytest

from formora_cv.exceptions import UnreadableMediaError
from formora_cv.tracking.video_tracker import track_frame


def test_track_frame_none_raises():
    with pytest.raises(UnreadableMediaError):
        track_frame(None, model=None)


def test_track_frame_empty_array_raises():
    with pytest.raises(UnreadableMediaError):
        track_frame(np.zeros((0, 0, 3), dtype=np.uint8), model=None)


# --- Integration test: real model, real frames, real persistent tracking ---


def test_real_tracking_assigns_track_ids_on_real_clip(real_pose_model):
    from formora_cv.config.settings import find_repo_root
    from formora_cv.tracking.video_io import iterate_frames

    video_path = find_repo_root() / "data" / "media" / "raw" / "squat_kettlebell_goblet.webm"
    if not video_path.is_file():
        pytest.skip(f"Sample video not present: {video_path}")

    track_ids_seen = set()
    for i, (frame_index, frame) in enumerate(iterate_frames(video_path)):
        if i >= 10:  # keep the unit test fast
            break
        outcome = track_frame(frame, real_pose_model, frame_index=frame_index)
        for person in outcome.pose_result.people:
            if person.track_id is not None:
                track_ids_seen.add(person.track_id)

    assert len(track_ids_seen) >= 1, "Expected at least one track ID over 10 real frames"
