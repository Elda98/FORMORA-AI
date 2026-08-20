"""Phase 4A regression tests: dataset parsing, annotation validation,
keypoint schema compatibility, split separation, configuration loading.

Tests that depend on the actual downloaded COCO-Pose cache
(`datasets/coco-pose/`, ~460 MB, gitignored, not committed) skip gracefully
if it isn't present locally, mirroring the existing pattern in
`test_session_pipeline.py` for real video fixtures. Tests that don't need
the download (schema/config/parsing-logic tests) always run.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from formora_cv.config.settings import DEFAULT_POSE_CONFIG, find_repo_root
from formora_cv.inference.keypoints import COCO_KEYPOINT_NAMES

REPO_ROOT = find_repo_root()
COCO_POSE_ROOT = REPO_ROOT / "datasets" / "coco-pose"


def _coco_pose_yaml_path() -> Path:
    import ultralytics

    return Path(ultralytics.__file__).parent / "cfg" / "datasets" / "coco-pose.yaml"


# --- keypoint schema compatibility (no download needed) ---


def test_coco_pose_yaml_kpt_shape_matches_product_keypoint_count():
    """The installed Ultralytics package's own coco-pose.yaml is the
    source of truth for what the loaded model was pretrained on
    (docs/KEYPOINT_SCHEMA.md). This must never silently drift from
    cv_engine's COCO_KEYPOINT_NAMES contract."""
    with open(_coco_pose_yaml_path()) as f:
        cfg = yaml.safe_load(f)
    n_kpts, n_dims = cfg["kpt_shape"]
    assert n_kpts == len(COCO_KEYPOINT_NAMES) == 17
    assert n_dims == 3  # x, y, visibility


def test_coco_pose_yaml_kpt_names_match_product_keypoint_order():
    with open(_coco_pose_yaml_path()) as f:
        cfg = yaml.safe_load(f)
    yaml_names = tuple(cfg["kpt_names"][0])
    assert yaml_names == COCO_KEYPOINT_NAMES


def test_coco_pose_yaml_single_person_class():
    with open(_coco_pose_yaml_path()) as f:
        cfg = yaml.safe_load(f)
    assert cfg["names"] == {0: "person"}


# --- annotation parsing/validation logic (synthetic fixtures, no dataset needed) ---


def _parse_yolo_pose_line(line: str, n_kpts: int = 17) -> dict | None:
    """Minimal, self-contained YOLO-pose label-line validator, mirroring
    the parsing logic used in notebooks/06_dataset_audit.ipynb. Returns
    None for a malformed line rather than raising -- annotation audits
    must survive real-world messy data, not crash on it."""
    parts = line.strip().split()
    expected_fields = 5 + n_kpts * 3
    if len(parts) != expected_fields:
        return None
    vals = [float(x) for x in parts]
    class_id = int(vals[0])
    cx, cy, w, h = vals[1:5]
    kpts = vals[5:]
    visibilities = kpts[2::3]
    return {
        "class_id": class_id,
        "box": (cx, cy, w, h),
        "n_visible": sum(1 for v in visibilities if v == 2),
        "n_occluded": sum(1 for v in visibilities if v == 1),
        "n_unlabeled": sum(1 for v in visibilities if v == 0),
    }


def test_parse_yolo_pose_line_valid_full_visibility():
    line = "0 0.5 0.5 0.2 0.4 " + " ".join(["0.5 0.5 2.0"] * 17)
    result = _parse_yolo_pose_line(line)
    assert result is not None
    assert result["class_id"] == 0
    assert result["n_visible"] == 17
    assert result["n_occluded"] == 0
    assert result["n_unlabeled"] == 0


def test_parse_yolo_pose_line_mixed_visibility():
    kpts = ["0.5 0.5 2.0"] * 10 + ["0.5 0.5 1.0"] * 4 + ["0.0 0.0 0.0"] * 3
    line = "0 0.5 0.5 0.2 0.4 " + " ".join(kpts)
    result = _parse_yolo_pose_line(line)
    assert result["n_visible"] == 10
    assert result["n_occluded"] == 4
    assert result["n_unlabeled"] == 3


def test_parse_yolo_pose_line_wrong_field_count_is_malformed_not_crash():
    line = "0 0.5 0.5 0.2 0.4 0.1 0.1 2.0"  # only 1 keypoint, not 17
    assert _parse_yolo_pose_line(line) is None


def test_parse_yolo_pose_line_empty_string_is_malformed_not_crash():
    assert _parse_yolo_pose_line("") is None


# --- configuration loading ---


def test_default_pose_config_model_path_is_the_baseline_checkpoint():
    """The baseline evaluated in notebooks/07_model_baseline_evaluation.ipynb
    must be the exact same checkpoint the product pipeline actually loads
    -- otherwise 'baseline' and 'deployed model' silently diverge."""
    assert DEFAULT_POSE_CONFIG.model_path == REPO_ROOT / "models" / "pretrained" / "yolo26n-pose.pt"


def test_default_pose_config_device_is_cpu():
    # docs/PROJECT_BLUEPRINT.md: no NVIDIA GPU on this machine.
    assert DEFAULT_POSE_CONFIG.device == "cpu"


# --- split separation / leakage (skips if the ~460MB download isn't present) ---


@pytest.fixture
def coco_pose_available():
    if not COCO_POSE_ROOT.is_dir():
        pytest.skip(f"COCO-Pose dataset not downloaded locally: {COCO_POSE_ROOT}")
    return COCO_POSE_ROOT


def test_coco_val2017_train2017_zero_image_id_overlap(coco_pose_available):
    val_ids = {Path(p.strip()).stem for p in open(coco_pose_available / "val2017.txt")}
    train_ids = {Path(p.strip()).stem for p in open(coco_pose_available / "train2017.txt")}
    overlap = val_ids & train_ids
    assert overlap == set(), f"data leakage: {len(overlap)} image IDs appear in both train2017 and val2017"


def test_coco_val2017_label_files_match_val_list_exactly(coco_pose_available):
    val_list_stems = {Path(p.strip()).stem for p in open(coco_pose_available / "val2017.txt")}
    label_stems = {p.stem for p in (coco_pose_available / "labels" / "val2017").glob("*.txt")}
    assert val_list_stems == label_stems


def test_coco_val2017_every_label_file_has_well_formed_lines(coco_pose_available):
    label_dir = coco_pose_available / "labels" / "val2017"
    label_files = list(label_dir.glob("*.txt"))
    assert len(label_files) > 0
    malformed = []
    for lbl_path in label_files:
        for line in open(lbl_path):
            if not line.strip():
                continue
            if _parse_yolo_pose_line(line) is None:
                malformed.append(lbl_path.name)
    assert malformed == [], f"{len(malformed)} malformed label files, e.g. {malformed[:5]}"
