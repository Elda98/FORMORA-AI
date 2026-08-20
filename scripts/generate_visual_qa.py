"""Phase 4B visual QA: render bbox + 17-keypoint skeleton over sampled
train/val/test images so the prepared dataset can be manually inspected
before training."""

from __future__ import annotations

from pathlib import Path

import cv2
import matplotlib.pyplot as plt

REPO_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = REPO_ROOT / "data" / "datasets" / "mmfit" / "processed"
EVIDENCE_DIR = REPO_ROOT / "evidence" / "phase_04_training"

# COCO-17 skeleton edges (index pairs), matching cv_engine's SKELETON_EDGES.
COCO17_SKELETON = [
    (5, 6), (5, 7), (7, 9), (6, 8), (8, 10), (5, 11), (6, 12), (11, 12),
    (11, 13), (13, 15), (12, 14), (14, 16), (0, 5), (0, 6),
]


def draw_annotated(img_path: Path, lbl_path: Path):
    img = cv2.imread(str(img_path))
    h, w = img.shape[:2]
    line = lbl_path.read_text().strip().splitlines()[0]
    vals = [float(x) for x in line.split()]
    cx, cy, bw, bh = vals[1:5]
    x1, y1 = int((cx - bw / 2) * w), int((cy - bh / 2) * h)
    x2, y2 = int((cx + bw / 2) * w), int((cy + bh / 2) * h)
    cv2.rectangle(img, (x1, y1), (x2, y2), (0, 255, 0), 2)

    kpts = vals[5:]
    pts = [(kpts[k*3] * w, kpts[k*3+1] * h, kpts[k*3+2]) for k in range(17)]
    for a, b in COCO17_SKELETON:
        if pts[a][2] > 0 and pts[b][2] > 0:
            cv2.line(img, (int(pts[a][0]), int(pts[a][1])), (int(pts[b][0]), int(pts[b][1])), (255, 128, 0), 2)
    for x, y, v in pts:
        if v > 0:
            cv2.circle(img, (int(x), int(y)), 4, (0, 0, 255), -1)
    return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)


def main():
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    for split in ("train", "val", "test"):
        img_dir = PROCESSED_DIR / "images" / split
        lbl_dir = PROCESSED_DIR / "labels" / split
        images = sorted(img_dir.glob("*.jpg"))
        if not images:
            print(f"No images for split {split}, skipping")
            continue
        sample = images[:: max(1, len(images) // 6)][:6]

        fig, axes = plt.subplots(2, 3, figsize=(16, 10))
        for ax, img_path in zip(axes.flat, sample):
            lbl_path = lbl_dir / f"{img_path.stem}.txt"
            annotated = draw_annotated(img_path, lbl_path)
            ax.imshow(annotated)
            ax.set_title(img_path.stem, fontsize=8)
            ax.axis("off")
        for ax in axes.flat[len(sample):]:
            ax.axis("off")
        plt.suptitle(f"MM-Fit prepared dataset -- {split} ({len(images)} images)")
        plt.tight_layout()
        out_path = EVIDENCE_DIR / f"visual_qa_{split}.jpg"
        plt.savefig(out_path, dpi=110)
        plt.close()
        print(f"Saved {out_path} ({len(sample)} samples shown, {len(images)} total in split)")


if __name__ == "__main__":
    main()
