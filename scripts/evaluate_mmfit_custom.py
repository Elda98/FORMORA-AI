"""Phase 4B: evaluate MMFIT_CUSTOM_V1's best checkpoint on val and test
splits, and run the pretrained baseline on the SAME MM-Fit test split for
a fair, same-domain comparison. Also re-confirms the baseline's COCO-Pose
number is a DIFFERENT domain and not directly comparable.
"""

from __future__ import annotations

import json
from pathlib import Path

from ultralytics import YOLO

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_YAML = REPO_ROOT / "data" / "datasets" / "mmfit" / "mmfit-squat-pose.yaml"
BASELINE_CHECKPOINT = REPO_ROOT / "models" / "pretrained" / "yolo26n-pose.pt"
EVIDENCE_DIR = REPO_ROOT / "evidence" / "phase_04_training"


def extract_metrics(results) -> dict:
    return {
        "box_map50": results.box.map50, "box_map50_95": results.box.map,
        "box_precision": results.box.mp, "box_recall": results.box.mr,
        "pose_map50": results.pose.map50, "pose_map50_95": results.pose.map,
        "pose_precision": results.pose.mp, "pose_recall": results.pose.mr,
        "fitness": results.results_dict.get("fitness"),
    }


def main(best_checkpoint: str):
    all_results = {}

    custom_model = YOLO(best_checkpoint)
    for split in ("train", "val", "test"):
        print(f"\n=== MMFIT_CUSTOM_V1 on MM-Fit {split} ===")
        r = custom_model.val(data=str(DATA_YAML), split=split, device="cpu", plots=(split == "test"),
                              project=str(REPO_ROOT / "runs" / "phase_04_training"), name=f"custom_v1_on_mmfit_{split}")
        all_results[f"custom_v1_on_mmfit_{split}"] = extract_metrics(r)

    print("\n=== PRETRAINED BASELINE on MM-Fit test (same-domain comparison) ===")
    baseline_model = YOLO(str(BASELINE_CHECKPOINT))
    r_baseline_mmfit_test = baseline_model.val(
        data=str(DATA_YAML), split="test", device="cpu", plots=True,
        project=str(REPO_ROOT / "runs" / "phase_04_training"), name="baseline_on_mmfit_test",
    )
    all_results["pretrained_baseline_on_mmfit_test"] = extract_metrics(r_baseline_mmfit_test)

    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    with open(EVIDENCE_DIR / "mmfit_custom_vs_baseline_metrics.json", "w") as f:
        json.dump(all_results, f, indent=2, default=str)

    print("\n" + json.dumps(all_results, indent=2, default=str))


if __name__ == "__main__":
    import sys
    ckpt = sys.argv[1] if len(sys.argv) > 1 else None
    if not ckpt:
        # default: latest MMFIT_CUSTOM_V1 run
        ckpt = str(REPO_ROOT / "runs" / "phase_04_training" / "MMFIT_CUSTOM_V1" / "weights" / "best.pt")
    main(ckpt)
