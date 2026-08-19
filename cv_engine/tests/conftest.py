from pathlib import Path

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]


class _FakeTensor:
    """Minimal stand-in for a torch.Tensor exposing the .cpu().numpy() chain
    that formora_cv.inference.keypoints.parse_ultralytics_result relies on.
    Lets us unit-test parsing logic without depending on torch/ultralytics
    internals or running real inference.
    """

    def __init__(self, array: np.ndarray):
        self._array = array

    def cpu(self):
        return self

    def numpy(self):
        return self._array


class _FakeBoxes:
    def __init__(self, xyxy, conf, ids=None):
        self.xyxy = _FakeTensor(np.array(xyxy, dtype=np.float32))
        self.conf = _FakeTensor(np.array(conf, dtype=np.float32))
        self.id = _FakeTensor(np.array(ids, dtype=np.float32)) if ids is not None else None

    def __len__(self):
        return self.xyxy._array.shape[0]


class _FakeKeypoints:
    def __init__(self, data):
        self.data = _FakeTensor(np.array(data, dtype=np.float32))


class FakeResult:
    """Stand-in for one Ultralytics `Results` object."""

    def __init__(self, boxes=None, keypoints=None):
        self.boxes = boxes
        self.keypoints = keypoints


@pytest.fixture
def make_fake_result():
    def _make(people: list[dict]):
        """people: list of {"bbox": (x1,y1,x2,y2), "conf": float, "kpts": (17,3) array, "id": int|None}"""
        if not people:
            return FakeResult(boxes=_FakeBoxes(xyxy=np.zeros((0, 4)), conf=np.zeros((0,))), keypoints=_FakeKeypoints(np.zeros((0, 17, 3))))
        xyxy = [p["bbox"] for p in people]
        conf = [p["conf"] for p in people]
        kpts = [p["kpts"] for p in people]
        ids = [p["id"] for p in people] if all(p.get("id") is not None for p in people) else None
        return FakeResult(boxes=_FakeBoxes(xyxy=xyxy, conf=conf, ids=ids), keypoints=_FakeKeypoints(kpts))

    return _make


@pytest.fixture(scope="session")
def real_pose_model():
    """Loads the real yolo26n-pose model once per test session (integration
    tests only) — not a mock, exercises the real Ultralytics load path.
    """
    from formora_cv.inference import load_pose_model

    return load_pose_model()


@pytest.fixture
def sample_image_path():
    path = REPO_ROOT / "data" / "images" / "raw" / "squat_marine_barbell.jpg"
    if not path.is_file():
        pytest.skip(f"Sample image not present: {path}")
    return path
