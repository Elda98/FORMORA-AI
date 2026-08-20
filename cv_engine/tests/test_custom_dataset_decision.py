"""Phase 4A.5 regression tests: the OpenPose-18-to-COCO-17 keypoint mapping
documented as the plan for converting MM-Fit's pose data
(docs/CUSTOM_DATASET_DECISION.md §5), and integrity checks on the decision
evidence itself. These test DOCUMENTED LOGIC/CLAIMS, not a training
pipeline -- no dataset ingestion code exists in cv_engine yet, and this
phase does not add any (no Phase 4B work).
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from formora_cv.config.settings import find_repo_root
from formora_cv.inference.keypoints import COCO_KEYPOINT_NAMES

REPO_ROOT = find_repo_root()
EVIDENCE_DIR = REPO_ROOT / "evidence" / "phase_04_dataset"

# The OpenPose BODY-18 joint order, as confirmed directly from
# github.com/KDMStromback/mm-fit's utils/plotting.py skeleton-drawing
# limb connectivity graph (docs/CUSTOM_DATASET_DECISION.md §5) -- not
# assumed from a generic OpenPose reference.
MMFIT_OPENPOSE18_ORDER = (
    "nose", "neck", "right_shoulder", "right_elbow", "right_wrist",
    "left_shoulder", "left_elbow", "left_wrist", "right_hip", "right_knee",
    "right_ankle", "left_hip", "left_knee", "left_ankle", "right_eye",
    "left_eye", "right_ear", "left_ear",
)


def openpose18_to_coco17_indices(openpose_order: tuple[str, ...] = MMFIT_OPENPOSE18_ORDER) -> list[int]:
    """Returns, for each COCO_KEYPOINT_NAMES position, the index into the
    OpenPose-18 array to read from. Drops 'neck' (no COCO-17 equivalent).
    This is the exact mapping docs/CUSTOM_DATASET_DECISION.md §5 and
    docs/CUSTOM_TRAINING_PLAN.md §2 describe -- encoded here as a tested
    function so the documented claim is verifiable, not just asserted."""
    name_to_openpose_index = {name: i for i, name in enumerate(openpose_order)}
    return [name_to_openpose_index[coco_name] for coco_name in COCO_KEYPOINT_NAMES]


def test_openpose18_to_coco17_mapping_covers_every_coco17_joint_exactly_once():
    mapping = openpose18_to_coco17_indices()
    assert len(mapping) == len(COCO_KEYPOINT_NAMES) == 17
    assert len(set(mapping)) == 17, "mapping must not reuse or skip any OpenPose joint"


def test_openpose18_to_coco17_mapping_drops_only_neck():
    mapping = openpose18_to_coco17_indices()
    used_openpose_indices = set(mapping)
    all_openpose_indices = set(range(18))
    dropped = all_openpose_indices - used_openpose_indices
    assert dropped == {MMFIT_OPENPOSE18_ORDER.index("neck")}


def test_openpose18_to_coco17_mapping_produces_correct_names_in_correct_order():
    mapping = openpose18_to_coco17_indices()
    mapped_names = [MMFIT_OPENPOSE18_ORDER[i] for i in mapping]
    assert tuple(mapped_names) == COCO_KEYPOINT_NAMES


def test_mapping_is_defensible_not_inventing_missing_landmarks():
    # Every COCO-17 joint must come from a REAL OpenPose-18 joint with the
    # same anatomical name -- never a placeholder/invented value.
    mapping = openpose18_to_coco17_indices()
    for coco_name, openpose_idx in zip(COCO_KEYPOINT_NAMES, mapping):
        assert MMFIT_OPENPOSE18_ORDER[openpose_idx] == coco_name


# --- decision evidence integrity (skip if evidence not present) ---


@pytest.fixture
def decision_matrix_csv():
    path = EVIDENCE_DIR / "dataset_decision_matrix.csv"
    if not path.is_file():
        pytest.skip(f"decision matrix evidence not present: {path}")
    return path


def test_decision_matrix_mmfit_has_highest_score_among_scored_candidates(decision_matrix_csv):
    rows = list(csv.DictReader(open(decision_matrix_csv)))
    scored = [r for r in rows if r["weighted_score"] not in ("", "UNVERIFIED")]
    assert len(scored) > 1
    best = max(scored, key=lambda r: float(r["weighted_score"]))
    assert best["candidate"] == "MM-Fit"
    assert best["decision"] == "PRIMARY"


def test_decision_matrix_blocked_roboflow_candidates_marked_backup_not_primary(decision_matrix_csv):
    rows = {r["candidate"]: r for r in csv.DictReader(open(decision_matrix_csv))}
    for name in ("Exercise-Pose (Roboflow)", "SquatDetect (Roboflow)"):
        assert rows[name]["accessibility_5"] == "0"
        assert rows[name]["decision"] == "BACKUP"


@pytest.fixture
def roboflow_verification_json():
    path = EVIDENCE_DIR / "roboflow_401_verification.json"
    if not path.is_file():
        pytest.skip(f"Roboflow verification evidence not present: {path}")
    return json.loads(path.read_text())


def test_roboflow_blocker_verification_is_a_real_401_not_a_403_page_block(roboflow_verification_json):
    # Distinguishes "the page is bot-blocked" (403, seen since Phase 4A)
    # from "the actual data export requires credentials" (401, verified
    # this phase directly against Roboflow's own API) -- these are
    # different findings and the evidence must reflect the stronger one.
    assert roboflow_verification_json["http_status"] == 401
    assert roboflow_verification_json["finding"] == "ROBOFLOW_ACCESS_BLOCKED"
    assert roboflow_verification_json["no_workaround_attempted"] is True


@pytest.fixture
def mmfit_squat_sets_csv():
    path = EVIDENCE_DIR / "mmfit_squat_set_frame_ranges.csv"
    if not path.is_file():
        pytest.skip(f"MM-Fit squat evidence not present: {path}")
    return path


def test_mmfit_squat_sets_present_across_all_sessions(mmfit_squat_sets_csv):
    rows = list(csv.DictReader(open(mmfit_squat_sets_csv)))
    assert len(rows) > 0
    sessions = {r["session"] for r in rows}
    assert len(sessions) == 21, "expected squats labeled in all 21 MM-Fit sessions"
    for row in rows:
        assert int(row["end_frame"]) > int(row["start_frame"])
        assert int(row["reps"]) > 0
