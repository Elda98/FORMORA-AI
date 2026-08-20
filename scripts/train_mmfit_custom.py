"""Phase 4B: MMFIT_CUSTOM_V1 training run.

Fine-tunes the SAME yolo26n-pose.pt checkpoint already deployed in the
product pipeline on the prepared MM-Fit squat dataset. Must only be run
after scripts/validate_mmfit_dataset.py has passed with zero CRITICAL
issues.
"""

from __future__ import annotations

import json
import platform
import subprocess
from pathlib import Path

import torch
import ultralytics
from ultralytics import YOLO

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_YAML = REPO_ROOT / "data" / "datasets" / "mmfit" / "mmfit-squat-pose.yaml"
BASELINE_CHECKPOINT = REPO_ROOT / "models" / "pretrained" / "yolo26n-pose.pt"
RUNS_DIR = REPO_ROOT / "runs" / "phase_04_training"
EVIDENCE_DIR = REPO_ROOT / "evidence" / "phase_04_training"

TRAIN_CONFIG = dict(
    data=str(DATA_YAML),
    epochs=40,
    imgsz=640,
    batch=8,
    device="cpu",
    workers=2,
    seed=42,
    patience=15,
    project=str(RUNS_DIR),
    name="MMFIT_CUSTOM_V1",
    exist_ok=True,
    plots=True,
    verbose=True,
)


def git(cmd):
    try:
        return subprocess.check_output(["git"] + cmd, cwd=REPO_ROOT, text=True).strip()
    except Exception as e:
        return f"UNVERIFIED ({e})"


def main():
    model = YOLO(str(BASELINE_CHECKPOINT))
    print("Starting from checkpoint:", BASELINE_CHECKPOINT)
    print("Training config:", json.dumps(TRAIN_CONFIG, indent=2))

    import time
    t0 = time.perf_counter()
    results = model.train(**TRAIN_CONFIG)
    elapsed = time.perf_counter() - t0
    print(f"\nTraining wall-clock: {elapsed:.1f}s ({elapsed/60:.1f} min)")

    save_dir = Path(results.save_dir)
    best_pt = save_dir / "weights" / "best.pt"
    last_pt = save_dir / "weights" / "last.pt"

    import hashlib
    def file_hash(p: Path) -> str:
        return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else "MISSING"

    manifest = {
        "experiment_id": "MMFIT_CUSTOM_V1",
        "timestamp_utc": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
        "base_checkpoint": str(BASELINE_CHECKPOINT),
        "base_checkpoint_sha256": file_hash(BASELINE_CHECKPOINT),
        "dataset_yaml": str(DATA_YAML),
        "training_config": TRAIN_CONFIG,
        "training_wallclock_s": elapsed,
        "ultralytics_version": ultralytics.__version__,
        "torch_version": torch.__version__,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "hardware": "Intel Iris Xe (integrated, unused), CPU-only PyTorch, 16 GB RAM",
        "git_commit": git(["rev-parse", "HEAD"]),
        "git_branch": git(["rev-parse", "--abbrev-ref", "HEAD"]),
        "git_dirty": git(["status", "--porcelain"]) != "",
        "save_dir": str(save_dir),
        "best_checkpoint": str(best_pt),
        "best_checkpoint_sha256": file_hash(best_pt),
        "last_checkpoint": str(last_pt),
        "last_checkpoint_sha256": file_hash(last_pt),
    }
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    with open(EVIDENCE_DIR / "MMFIT_CUSTOM_V1_MANIFEST.json", "w") as f:
        json.dump(manifest, f, indent=2, default=str)

    print(json.dumps(manifest, indent=2, default=str))
    print("\nTRAINING COMPLETE. best.pt at:", best_pt)


if __name__ == "__main__":
    main()
