"""Phase 4B dataset validation gate. Run AFTER scripts/prepare_mmfit_dataset.py,
BEFORE any training. Exits non-zero (and prints CRITICAL issues) if the
dataset is not safe to train on.
"""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = REPO_ROOT / "data" / "datasets" / "mmfit" / "processed"
MANIFEST_DIR = REPO_ROOT / "data" / "datasets" / "mmfit" / "manifests"
EVIDENCE_DIR = REPO_ROOT / "evidence" / "phase_04_training"
SPLITS = ("train", "val", "test")
EXPECTED_FIELDS = 5 + 17 * 3


def parse_label_line(line: str) -> dict | None:
    parts = line.strip().split()
    if len(parts) != EXPECTED_FIELDS:
        return None
    try:
        vals = [float(x) for x in parts]
    except ValueError:
        return None
    if any(v != v for v in vals):  # NaN check (NaN != NaN)
        return None
    class_id = int(vals[0])
    cx, cy, w, h = vals[1:5]
    kpts = vals[5:]
    return {"class_id": class_id, "box": (cx, cy, w, h), "kpts": kpts}


def main():
    report = {"critical": [], "warnings": [], "stats": {}}

    session_of_image = {}
    with open(MANIFEST_DIR / "frame_manifest.csv") as f:
        for row in csv.DictReader(f):
            session_of_image[row["image"]] = (row["session"], row["split"])

    split_manifest = json.loads((MANIFEST_DIR / "split_manifest.json").read_text())
    train_sessions = set(split_manifest["train_sessions"])
    val_sessions = set(split_manifest["val_sessions"])
    test_sessions = set(split_manifest["test_sessions"])
    overlap_tv = train_sessions & val_sessions
    overlap_tt = train_sessions & test_sessions
    overlap_vt = val_sessions & test_sessions
    if overlap_tv or overlap_tt or overlap_vt:
        report["critical"].append(f"SESSION SPLIT OVERLAP: train/val={overlap_tv} train/test={overlap_tt} val/test={overlap_vt}")

    image_hashes: dict[str, list[str]] = {}
    per_split_counts = {}

    for split in SPLITS:
        img_dir = PROCESSED_DIR / "images" / split
        lbl_dir = PROCESSED_DIR / "labels" / split
        images = sorted(img_dir.glob("*.jpg")) if img_dir.is_dir() else []
        per_split_counts[split] = len(images)

        for img_path in images:
            stem = img_path.stem
            lbl_path = lbl_dir / f"{stem}.txt"

            if not lbl_path.is_file():
                report["critical"].append(f"MISSING LABEL for image {img_path.name}")
                continue

            try:
                with Image.open(img_path) as im:
                    im.verify()
                with Image.open(img_path) as im:
                    width, height = im.size
            except Exception as e:
                report["critical"].append(f"CORRUPT IMAGE {img_path.name}: {e}")
                continue

            h = hashlib.md5(img_path.read_bytes()).hexdigest()
            image_hashes.setdefault(h, []).append(f"{split}/{img_path.name}")

            lines = [l for l in lbl_path.read_text().splitlines() if l.strip()]
            if len(lines) != 1:
                report["warnings"].append(f"{img_path.name}: expected 1 label line (1 person), found {len(lines)}")
            for line in lines:
                parsed = parse_label_line(line)
                if parsed is None:
                    report["critical"].append(f"MALFORMED LABEL in {lbl_path.name}: {line[:80]}")
                    continue
                if parsed["class_id"] != 0:
                    report["critical"].append(f"INVALID CLASS ID {parsed['class_id']} in {lbl_path.name}")
                cx, cy, w, h_box = parsed["box"]
                if not (0.0 <= cx <= 1.0 and 0.0 <= cy <= 1.0 and 0.0 < w <= 1.0 and 0.0 < h_box <= 1.0):
                    report["critical"].append(f"INVALID BOX in {lbl_path.name}: {parsed['box']}")
                kpts = parsed["kpts"]
                if len(kpts) != 51:
                    report["critical"].append(f"WRONG KEYPOINT COUNT in {lbl_path.name}: {len(kpts)//3}")
                for k in range(17):
                    kx, ky, kv = kpts[k*3], kpts[k*3+1], kpts[k*3+2]
                    if not (0.0 <= kx <= 1.0 and 0.0 <= ky <= 1.0):
                        report["critical"].append(f"KEYPOINT {k} OUT OF RANGE in {lbl_path.name}: ({kx},{ky})")
                    if kv not in (0.0, 1.0, 2.0):
                        report["critical"].append(f"INVALID VISIBILITY CODE {kv} for keypoint {k} in {lbl_path.name}")

    # duplicate images across splits (leakage signal)
    cross_split_dupes = {h: names for h, names in image_hashes.items() if len({n.split('/')[0] for n in names}) > 1}
    if cross_split_dupes:
        report["critical"].append(f"DUPLICATE IMAGES ACROSS SPLITS: {cross_split_dupes}")
    within_split_dupes = {h: names for h, names in image_hashes.items() if len(names) > 1 and h not in cross_split_dupes}
    if within_split_dupes:
        report["warnings"].append(f"{len(within_split_dupes)} exact-duplicate image group(s) within the same split")

    report["stats"] = {
        "per_split_image_count": per_split_counts,
        "train_sessions": sorted(train_sessions),
        "val_sessions": sorted(val_sessions),
        "test_sessions": sorted(test_sessions),
        "unique_image_hashes": len(image_hashes),
        "cross_split_duplicate_groups": len(cross_split_dupes),
    }

    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    with open(EVIDENCE_DIR / "dataset_validation_report.json", "w") as f:
        json.dump(report, f, indent=2)

    print(json.dumps(report["stats"], indent=2))
    print(f"\nCRITICAL issues: {len(report['critical'])}")
    for c in report["critical"][:20]:
        print("  CRITICAL:", c)
    print(f"Warnings: {len(report['warnings'])}")
    for w in report["warnings"][:10]:
        print("  WARNING:", w)

    if report["critical"]:
        print("\nVALIDATION GATE: FAILED -- fix critical issues before training.")
        sys.exit(1)
    print("\nVALIDATION GATE: PASSED")


if __name__ == "__main__":
    main()
