import pytest

from formora_cv.exceptions import (
    InputNotFoundError,
    UnreadableMediaError,
    UnsupportedInputError,
)
from formora_cv.tracking.video_io import open_video, read_video_metadata, iterate_frames


def test_open_video_missing_file_raises():
    with pytest.raises(InputNotFoundError):
        open_video("data/media/raw/does_not_exist.webm")


def test_open_video_unsupported_extension_raises(tmp_path):
    bad_file = tmp_path / "clip.txt"
    bad_file.write_text("not a video")
    with pytest.raises(UnsupportedInputError):
        open_video(bad_file)


def test_open_video_corrupt_file_raises(tmp_path):
    fake_video = tmp_path / "corrupt.mp4"
    fake_video.write_bytes(b"not a real video file")
    with pytest.raises(UnreadableMediaError):
        open_video(fake_video)


def test_read_video_metadata_missing_file_raises():
    with pytest.raises(InputNotFoundError):
        read_video_metadata("data/media/raw/does_not_exist.webm")


# --- Integration tests: real downloaded video, no mocks ---


@pytest.fixture
def real_video_path():
    from pathlib import Path

    from formora_cv.config.settings import find_repo_root

    path = find_repo_root() / "data" / "media" / "raw" / "squat_kettlebell_goblet.webm"
    if not path.is_file():
        pytest.skip(f"Sample video not present: {path}")
    return path


def test_read_video_metadata_real_file(real_video_path):
    meta = read_video_metadata(real_video_path)
    assert meta.width > 0 and meta.height > 0
    assert meta.fps > 0
    assert meta.frame_count > 0
    assert meta.orientation in ("landscape", "portrait")


def test_iterate_frames_real_file_yields_expected_count(real_video_path):
    meta = read_video_metadata(real_video_path)
    count = 0
    for frame_index, frame in iterate_frames(real_video_path):
        assert frame.ndim == 3
        count += 1
        if count >= 10:  # don't decode the whole clip in a unit test
            break
    assert count == 10
