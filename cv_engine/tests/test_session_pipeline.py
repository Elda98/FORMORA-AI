import pytest

from formora_cv.config.settings import find_repo_root
from formora_cv.session import run_squat_session


@pytest.fixture
def goblet_video_path():
    path = find_repo_root() / "data" / "media" / "raw" / "squat_kettlebell_goblet.webm"
    if not path.is_file():
        pytest.skip(f"Sample video not present: {path}")
    return path


def test_run_squat_session_real_video_matches_known_rep_count(goblet_video_path):
    """Regression test: this refactor (extracting notebooks/04's processing
    loop into cv_engine/formora_cv/session/video_pipeline.py) must not
    change behavior. 2 reps is the manually-verified ground truth for this
    video from Phase 2 (docs/PHASE_02_RESULTS.md)."""
    data = run_squat_session(goblet_video_path)

    assert data.rep_count == 2
    assert len(data.frames) == 576
    assert data.dropped_incomplete_reps == 0
    assert len(data.reps) == 2
    for frame in data.frames:
        assert frame.frame_index >= 0
        assert frame.timestamp_s >= 0.0

    # frames_for_rep() should return a contiguous, correctly-bounded slice
    rep1_frames = data.frames_for_rep(data.reps[0])
    assert all(data.reps[0].start_frame <= f.frame_index <= data.reps[0].end_frame for f in rep1_frames)
    assert len(rep1_frames) > 0
