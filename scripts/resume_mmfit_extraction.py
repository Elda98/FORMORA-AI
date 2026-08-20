"""Phase 4B resume helper: completes ONLY the specific squat sets that are
missing images after a prior interrupted run of prepare_mmfit_dataset.py.
Reuses the exact same functions (no duplicated/drifted logic). Does not
touch any set that already has images.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(REPO_ROOT / "cv_engine"))

from prepare_mmfit_dataset import (  # noqa: E402
    IMAGE_HEIGHT, IMAGE_WIDTH, MANIFEST_DIR, MMFIT_ANNOTATIONS_ROOT,
    PROCESSED_DIR, extract_clip_frames, sample_evenly, usable_frames_for_set,
)
from formora_cv.data.mmfit_mapping import convert_pose_2d_frame, derive_bounding_box, to_yolo_pose_label_line  # noqa: E402


def find_incomplete_sets() -> list[dict]:
    rows = list(csv.DictReader(open(MANIFEST_DIR / "squat_set_manifest.csv")))
    img_root = PROCESSED_DIR / "images"
    incomplete = []
    for row in rows:
        session, set_index, split = row["session"], int(row["set_index"]), row["split"]
        pattern = f"{session}_set{set_index:02d}_frame*.jpg"
        found = list((img_root / split).glob(pattern))
        if len(found) == 0:
            incomplete.append(row)
    return incomplete


def process_one_set(row: dict) -> dict:
    session, set_index, split = row["session"], row["set_index"], row["split"]
    start_frame, end_frame = int(row["label_start_frame"]), int(row["label_end_frame"])
    print(f"RESUME: {session} set {set_index} ({split}) frames {start_frame}-{end_frame}", flush=True)

    p2 = np.load(MMFIT_ANNOTATIONS_ROOT / session / f"{session}_pose_2d.npy")
    frame_idx_arr = p2[0, :, 0].astype(int)
    available = set(frame_idx_arr.tolist())
    frame_to_row = {int(f): r for r, f in enumerate(frame_idx_arr.tolist())}

    usable = usable_frames_for_set(session, start_frame, end_frame, available)
    if len(usable) < 2:
        return {"session": session, "set_index": set_index, "status": "FAILED", "reason": "too few usable frames"}

    from prepare_mmfit_dataset import SAMPLES_PER_SET
    sampled = sample_evenly(usable, SAMPLES_PER_SET)

    tmp_dir = PROCESSED_DIR / "_tmp_extract" / f"{session}_set{set_index}"
    clip_start, clip_end = usable[0], usable[-1]
    try:
        clip_files = extract_clip_frames(session, clip_start, clip_end, tmp_dir, row["source_video_url"])
    except Exception as e:
        return {"session": session, "set_index": set_index, "status": "FAILED", "reason": f"ffmpeg error: {e}"}

    print(f"  ffmpeg produced {len(clip_files)} frames (expected ~{clip_end - clip_start + 1})", flush=True)
    if len(clip_files) < 2:
        return {"session": session, "set_index": set_index, "status": "FAILED", "reason": "ffmpeg produced <2 frames"}

    img_out_dir = PROCESSED_DIR / "images" / split
    lbl_out_dir = PROCESSED_DIR / "labels" / split
    img_out_dir.mkdir(parents=True, exist_ok=True)
    lbl_out_dir.mkdir(parents=True, exist_ok=True)

    written = 0
    bbox_failures = 0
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
            bbox_failures += 1
            continue
        out_name = f"{session}_set{int(set_index):02d}_frame{frame_num:06d}"
        dst_img = img_out_dir / f"{out_name}.jpg"
        src_img.replace(dst_img)
        label_line = to_yolo_pose_label_line(bbox, coco17_xy, IMAGE_WIDTH, IMAGE_HEIGHT)
        (lbl_out_dir / f"{out_name}.txt").write_text(label_line + "\n")
        written += 1

    for f in tmp_dir.glob("raw_*.jpg"):
        f.unlink(missing_ok=True)
    try:
        tmp_dir.rmdir()
    except OSError:
        pass

    status = "OK" if written > 0 else "FAILED"
    return {"session": session, "set_index": set_index, "status": status, "written": written, "bbox_failures": bbox_failures}


def main():
    incomplete = find_incomplete_sets()
    print(f"Found {len(incomplete)} incomplete sets: {[(r['session'], r['set_index']) for r in incomplete]}\n")

    results = []
    for row in incomplete:
        result = process_one_set(row)
        print("  ->", result, "\n", flush=True)
        results.append(result)

    print("=== RESUME SUMMARY ===")
    for r in results:
        print(" ", r)

    failed = [r for r in results if r["status"] == "FAILED"]
    if failed:
        print(f"\n{len(failed)} set(s) still failed after resume attempt -- reporting, not hiding.")
    else:
        print("\nAll previously-incomplete sets now have images.")


if __name__ == "__main__":
    main()
