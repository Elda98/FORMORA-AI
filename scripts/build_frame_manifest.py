"""Build data/datasets/mmfit/manifests/frame_manifest.csv from the actual
extracted image files on disk -- every row corresponds to a real file,
none fabricated."""

from __future__ import annotations

import csv
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = REPO_ROOT / "data" / "datasets" / "mmfit" / "processed"
MANIFEST_DIR = REPO_ROOT / "data" / "datasets" / "mmfit" / "manifests"

PATTERN = re.compile(r"^(w\d\d)_set(\d\d)_frame(\d{6})\.jpg$")


def main():
    set_manifest = list(csv.DictReader(open(MANIFEST_DIR / "squat_set_manifest.csv")))
    source_url = {row["session"]: row["source_video_url"] for row in set_manifest}

    img_root = PROCESSED_DIR / "images"
    lbl_root = PROCESSED_DIR / "labels"

    rows = []
    missing_labels = []
    unexpected_names = []

    for split in ("train", "val", "test"):
        for img_path in sorted((img_root / split).glob("*.jpg")):
            m = PATTERN.match(img_path.name)
            if not m:
                unexpected_names.append(img_path.name)
                continue
            session, set_idx, frame_idx = m.group(1), int(m.group(2)), int(m.group(3))
            lbl_path = lbl_root / split / f"{img_path.stem}.txt"
            if not lbl_path.is_file():
                missing_labels.append(str(img_path))
                continue
            rows.append({
                "image": img_path.name,
                "image_path": (Path("images") / split / img_path.name).as_posix(),
                "label_path": (Path("labels") / split / f"{img_path.stem}.txt").as_posix(),
                "session": session,
                "set_index": set_idx,
                "frame_index": frame_idx,
                "split": split,
                "source_video_url": source_url.get(session, "UNKNOWN"),
            })

    print("Total frame_manifest rows (real, from actual files):", len(rows))
    print("Images missing a label file:", len(missing_labels), missing_labels[:5])
    print("Unexpected filenames:", len(unexpected_names), unexpected_names[:5])

    out_path = MANIFEST_DIR / "frame_manifest.csv"
    with open(out_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("Saved", out_path)

    if missing_labels or unexpected_names:
        print("\nWARNING: inconsistencies found -- see counts above.")


if __name__ == "__main__":
    main()
