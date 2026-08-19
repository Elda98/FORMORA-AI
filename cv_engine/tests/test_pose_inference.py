import numpy as np
import pytest

from formora_cv.exceptions import (
    InputNotFoundError,
    UnreadableMediaError,
    UnsupportedInputError,
)
from formora_cv.inference.pose_inference import run_image_inference, run_frame_inference


def test_run_image_inference_missing_file_raises():
    with pytest.raises(InputNotFoundError):
        run_image_inference("data/images/raw/does_not_exist.jpg", model=None)


def test_run_image_inference_unsupported_extension_raises(tmp_path):
    bad_file = tmp_path / "not_an_image.txt"
    bad_file.write_text("hello")
    with pytest.raises(UnsupportedInputError):
        run_image_inference(bad_file, model=None)


def test_run_image_inference_unreadable_file_raises(tmp_path):
    fake_image = tmp_path / "corrupt.jpg"
    fake_image.write_bytes(b"not a real jpeg")
    with pytest.raises(UnreadableMediaError):
        run_image_inference(fake_image, model=None)


def test_run_frame_inference_none_frame_raises():
    with pytest.raises(UnreadableMediaError):
        run_frame_inference(None, model=None)


def test_run_frame_inference_empty_frame_raises():
    with pytest.raises(UnreadableMediaError):
        run_frame_inference(np.zeros((0, 0, 3), dtype=np.uint8), model=None)


# --- Integration tests: real model, real image, no mocks ---


def test_real_inference_on_sample_image_returns_plausible_result(real_pose_model, sample_image_path):
    outcome = run_image_inference(sample_image_path, real_pose_model)
    assert outcome.inference_seconds > 0
    assert outcome.pose_result.person_count >= 1
    # sanity: every detected person has exactly 17 keypoints
    for person in outcome.pose_result.people:
        assert len(person.keypoints) == 17
        assert 0.0 <= person.bbox_confidence <= 1.0
