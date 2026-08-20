"""Phase 4B regression tests: split-isolation integrity on the real
generated manifests (skips gracefully if the pipeline hasn't been run
locally), plus the label-line validator reused from scripts/validate_mmfit_dataset.py
against synthetic fixtures covering the exact failure modes the gate must
catch.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pytest

from formora_cv.config.settings import find_repo_root

REPO_ROOT = find_repo_root()
MANIFEST_DIR = REPO_ROOT / "data" / "datasets" / "mmfit" / "manifests"
sys.path.insert(0, str(REPO_ROOT / "scripts"))


@pytest.fixture
def split_manifest():
    path = MANIFEST_DIR / "split_manifest.json"
    if not path.is_file():
        pytest.skip(f"MM-Fit split manifest not present: {path}")
    return json.loads(path.read_text())


def test_split_manifest_sessions_do_not_overlap(split_manifest):
    train = set(split_manifest["train_sessions"])
    val = set(split_manifest["val_sessions"])
    test = set(split_manifest["test_sessions"])
    assert train & val == set()
    assert train & test == set()
    assert val & test == set()


def test_split_manifest_covers_all_21_sessions_exactly_once(split_manifest):
    train = set(split_manifest["train_sessions"])
    val = set(split_manifest["val_sessions"])
    test = set(split_manifest["test_sessions"])
    all_sessions = train | val | test
    assert len(all_sessions) == 21
    assert len(train) + len(val) + len(test) == 21  # no duplicates across the three lists


@pytest.fixture
def squat_set_manifest():
    path = MANIFEST_DIR / "squat_set_manifest.csv"
    if not path.is_file():
        pytest.skip(f"MM-Fit squat set manifest not present: {path}")
    return list(csv.DictReader(open(path)))


def test_squat_set_manifest_split_assignment_matches_split_manifest(squat_set_manifest, split_manifest):
    train = set(split_manifest["train_sessions"])
    val = set(split_manifest["val_sessions"])
    test = set(split_manifest["test_sessions"])
    for row in squat_set_manifest:
        session, split = row["session"], row["split"]
        if split == "train":
            assert session in train
        elif split == "val":
            assert session in val
        elif split == "test":
            assert session in test
        else:
            pytest.fail(f"unknown split {split!r} for session {session}")


def test_squat_set_manifest_usable_frames_never_exceed_labeled_frames(squat_set_manifest):
    for row in squat_set_manifest:
        assert int(row["usable_frame_count"]) <= int(row["label_frame_count"])


@pytest.fixture
def frame_manifest():
    path = MANIFEST_DIR / "frame_manifest.csv"
    if not path.is_file():
        pytest.skip(f"MM-Fit frame manifest not present: {path}")
    return list(csv.DictReader(open(path)))


def test_frame_manifest_no_image_appears_in_two_splits(frame_manifest):
    by_image = {}
    for row in frame_manifest:
        by_image.setdefault(row["image"], set()).add(row["split"])
    multi_split = {img: splits for img, splits in by_image.items() if len(splits) > 1}
    assert multi_split == {}


def test_frame_manifest_session_split_consistent_with_split_manifest(frame_manifest, split_manifest):
    train = set(split_manifest["train_sessions"])
    val = set(split_manifest["val_sessions"])
    test = set(split_manifest["test_sessions"])
    lookup = {"train": train, "val": val, "test": test}
    for row in frame_manifest:
        assert row["session"] in lookup[row["split"]]


# --- label-line validator (imported from scripts/validate_mmfit_dataset.py) ---


def _import_validator():
    import importlib
    return importlib.import_module("validate_mmfit_dataset")


def test_validator_accepts_well_formed_line():
    mod = _import_validator()
    line = "0 0.5 0.5 0.2 0.4 " + " ".join(["0.5 0.5 2"] * 17)
    result = mod.parse_label_line(line)
    assert result is not None
    assert result["class_id"] == 0
    assert len(result["kpts"]) == 51


def test_validator_rejects_wrong_field_count():
    mod = _import_validator()
    assert mod.parse_label_line("0 0.5 0.5 0.2 0.4 0.1 0.1 2") is None


def test_validator_rejects_nan():
    mod = _import_validator()
    line = "0 nan 0.5 0.2 0.4 " + " ".join(["0.5 0.5 2"] * 17)
    assert mod.parse_label_line(line) is None


def test_validator_rejects_non_numeric():
    mod = _import_validator()
    line = "0 abc 0.5 0.2 0.4 " + " ".join(["0.5 0.5 2"] * 17)
    assert mod.parse_label_line(line) is None
