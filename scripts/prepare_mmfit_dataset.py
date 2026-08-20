"""Phase 4B: MM-Fit dataset preparation pipeline.

Extracts sampled squat frames directly from MM-Fit's remote RGB video
(via ffmpeg HTTP-range seeking -- see docs/PHASE_04B_DATASET_RESULTS.md
for why this replaces a full ~39GB sequential download), converts the
matching OpenPose-BODY-18 pose data to COCO-17 (cv_engine.formora_cv.data.mmfit_mapping),
derives bounding boxes, and writes an Ultralytics YOLO-Pose dataset to
data/datasets/mmfit/processed/.

Run from the repo root: .venv/Scripts/python scripts/prepare_mmfit_dataset.py
"""

from __future__ import annotations

import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "cv_engine"))

from formora_cv.data.mmfit_mapping import (  # noqa: E402
    convert_pose_2d_frame,
    derive_bounding_box,
    to_yolo_pose_label_line,
)

MMFIT_ANNOTATIONS_ROOT = REPO_ROOT / "datasets" / "mm-fit-inspect" / "mm-fit"
MANIFEST_DIR = REPO_ROOT / "data" / "datasets" / "mmfit" / "manifests"
PROCESSED_DIR = REPO_ROOT / "data" / "datasets" / "mmfit" / "processed"
IMAGE_WIDTH, IMAGE_HEIGHT = 1280, 720
SAMPLES_PER_SET = 20  # see docs/PHASE_04B_DATASET_RESULTS.md for rationale
FFMPEG_TIMEOUT_S = 180


def load_squat_set_manifest() -> list[dict]:
    with open(MANIFEST_DIR / "squat_set_manifest.csv") as f:
        return list(csv.DictReader(f))


def usable_frames_for_set(session: str, start: int, end: int, available: set[int]) -> list[int]:
    return sorted(f for f in range(start, end + 1) if f in available)


def sample_evenly(frames: list[int], n: int) -> list[int]:
    """Deterministic, evenly-spaced sampling across the usable frame list
    -- not a fixed numeric stride, so it self-adjusts to each set's real
    (possibly gap-affected) usable length. See docs/PHASE_04B_DATASET_RESULTS.md
    §Frame sampling strategy."""
    if len(frames) <= n:
        return frames
    idx = np.linspace(0, len(frames) - 1, n)
    idx = sorted(set(int(round(i)) for i in idx))
    return [frames[i] for i in idx]


def extract_clip_frames(session: str, start_frame: int, end_frame: int, out_dir: Path, url: str) -> list[Path]:
    """One ffmpeg call per squat set: seek to the set's start timestamp
    and decode every frame through the set's end timestamp, writing
    sequential JPEGs. Frames not selected by sample_evenly() are deleted
    by the caller after pose-index alignment is confirmed."""
    out_dir.mkdir(parents=True, exist_ok=True)
    start_s = start_frame / 30.0
    duration_s = (end_frame - start_frame + 1) / 30.0
    pattern = str(out_dir / "raw_%06d.jpg")
    cmd = [
        "ffmpeg", "-y", "-ss", f"{start_s:.4f}", "-i", url,
        "-t", f"{duration_s:.4f}", "-qscale:v", "2", "-vsync", "0", pattern,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=FFMPEG_TIMEOUT_S)
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg failed for {session} [{start_frame}-{end_frame}]: {result.stderr[-2000:]}")
    return sorted(out_dir.glob("raw_*.jpg"))


def main():
    rows = load_squat_set_manifest()
    print(f"Loaded {len(rows)} squat sets from manifest")

    frame_manifest_rows = []
    label_stats = {"train": 0, "val": 0, "test": 0}
    skipped_sets = []

    for i, row in enumerate(rows):
        session, set_index, split = row["session"], row["set_index"], row["split"]
        start_frame, end_frame = int(row["label_start_frame"]), int(row["label_end_frame"])
        print(f"[{i+1}/{len(rows)}] {session} set {set_index} ({split}) frames {start_frame}-{end_frame}...", flush=True)

        p2 = np.load(MMFIT_ANNOTATIONS_ROOT / session / f"{session}_pose_2d.npy")
        frame_idx_arr = p2[0, :, 0].astype(int)
        available = set(frame_idx_arr.tolist())
        frame_to_row = {int(f): r for r, f in enumerate(frame_idx_arr.tolist())}

        usable = usable_frames_for_set(session, start_frame, end_frame, available)
        if len(usable) < 2:
            skipped_sets.append({"session": session, "set_index": set_index, "reason": "too few usable frames"})
            continue
        sampled = sample_evenly(usable, SAMPLES_PER_SET)

        tmp_dir = PROCESSED_DIR / "_tmp_extract" / f"{session}_set{set_index}"
        clip_start, clip_end = usable[0], usable[-1]
        try:
            clip_files = extract_clip_frames(session, clip_start, clip_end, tmp_dir, row["source_video_url"])
        except Exception as e:
            skipped_sets.append({"session": session, "set_index": set_index, "reason": str(e)[:300]})
            continue

        n_expected = clip_end - clip_start + 1
        if len(clip_files) < n_expected * 0.9:
            skipped_sets.append({
                "session": session, "set_index": set_index,
                "reason": f"ffmpeg produced {len(clip_files)} frames, expected ~{n_expected}",
            })
            # still proceed with what we have if enough for sampling, else skip
            if len(clip_files) < 2:
                continue

        img_out_dir = PROCESSED_DIR / "images" / split
        lbl_out_dir = PROCESSED_DIR / "labels" / split
        img_out_dir.mkdir(parents=True, exist_ok=True)
        lbl_out_dir.mkdir(parents=True, exist_ok=True)

        for frame_num in sampled:
            offset = frame_num - clip_start
            if offset < 0 or offset >= len(clip_files):
                continue
            src_img = clip_files[offset]
            if not src_img.is_file():
                continue

            row_idx = frame_to_row[frame_num]
            openpose_xy = [(float(p2[0, row_idx, k + 1]), float(p2[1, row_idx, k + 1])) for k in range(18)]
            coco17_xy = convert_pose_2d_frame(openpose_xy)

            bbox = derive_bounding_box(coco17_xy, IMAGE_WIDTH, IMAGE_HEIGHT)
            if bbox is None:
                skipped_sets.append({"session": session, "set_index": set_index, "reason": f"no valid bbox at frame {frame_num}"})
                continue

            out_name = f"{session}_set{int(set_index):02d}_frame{frame_num:06d}"
            dst_img = img_out_dir / f"{out_name}.jpg"
            src_img.replace(dst_img)
            label_line = to_yolo_pose_label_line(bbox, coco17_xy, IMAGE_WIDTH, IMAGE_HEIGHT)
            (lbl_out_dir / f"{out_name}.txt").write_text(label_line + "\n")

            label_stats[split] += 1
            frame_manifest_rows.append({
                "image": f"{out_name}.jpg", "session": session, "set_index": set_index,
                "frame_index": frame_num, "split": split,
                "bbox_w": round(bbox.width, 1), "bbox_h": round(bbox.height, 1),
            })

        # clean up any leftover unsampled frames for this set
        for f in tmp_dir.glob("raw_*.jpg"):
            f.unlink(missing_ok=True)
        try:
            tmp_dir.rmdir()
        except OSError:
            pass

    MANIFEST_DIR.mkdir(parents=True, exist_ok=True)
    with open(MANIFEST_DIR / "frame_manifest.csv", "w", newline="") as f:
        if frame_manifest_rows:
            w = csv.DictWriter(f, fieldnames=list(frame_manifest_rows[0].keys()))
            w.writeheader()
            w.writerows(frame_manifest_rows)

    with open(MANIFEST_DIR / "skipped_sets.json", "w") as f:
        json.dump(skipped_sets, f, indent=2)

    print("\n=== DONE ===")
    print("Frames written per split:", label_stats)
    print("Skipped/problem entries:", len(skipped_sets))
    if skipped_sets:
        for s in skipped_sets[:10]:
            print("  ", s)


if __name__ == "__main__":
    main()
