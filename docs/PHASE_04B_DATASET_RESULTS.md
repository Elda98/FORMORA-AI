# FORMORA AI — Phase 4B Dataset Preparation Results

Status: Phase 4B. Last updated: 2026-08-20. Every number below comes from
an executed script or a command run in this session — nothing is
estimated or hand-entered. See `evidence/phase_04_training/` and
`data/datasets/mmfit/manifests/` for raw artifacts.

---

## 1. Acquisition method — why this is NOT a 39 GB sequential download

Phase 4A.5 flagged MM-Fit's RGB video (~39 GB across 21 sessions) as the
next real cost of using this dataset. Before committing to that download,
this phase measured actual achievable throughput from this environment
against Zenodo's video host directly: a 50 MB range-request sample
completed in 30.0s (≈0.8 MB/s), and a 3-way-parallel test reached
≈1.35 MB/s aggregate. At those measured rates, a full 39 GB sequential
download would take on the order of **8-13+ hours** — not a reasonable
cost for a first training experiment, and mostly wasted, since only
~38,876 of a session's ~70,000 raw frames are squat-labeled at all.

**What was done instead:** `ffprobe`/`ffmpeg` (already part of this
project's toolchain since Phase 0) can seek directly into the remote MP4
via HTTP range requests without downloading the file sequentially first —
confirmed by a live test: seeking to timestamp 134.6s of `w00_rgb.mp4`
and extracting 2 seconds of frames completed in 11.6s total, and the
resulting frame was manually inspected and confirmed to show a real
person mid-squat, at exactly the position the corresponding MM-Fit label
(`frame 4040-4500 = squats`) says it should. This is the SAME real,
required video data — fetched precisely, not skipped.

`scripts/prepare_mmfit_dataset.py` uses this approach: **one `ffmpeg`
seek+decode call per labeled squat SET** (not per frame, not per session)
— 64 calls total, each fetching only that set's own byte range from
Zenodo.

## 2. Session-level manifest and split

Built from the real, already-downloaded MM-Fit label CSVs (21 sessions),
cross-referenced against each session's actual `pose_2d.npy` frame-index
availability (not assumed dense — see §4).

`data/datasets/mmfit/manifests/split_manifest.json` (seed=42, real,
reproducible `random.Random(42).shuffle()` over the 21 session IDs):

| Split | Sessions | Count |
|---|---|---|
| Train | w01, w02, w04, w05, w06, w09, w10, w11, w12, w13, w14, w15, w17, w18, w19 | 15 |
| Val | w07, w08, w16 | 3 |
| Test | w00, w03, w20 | 3 |

**Rationale:** session-level (never frame-level) to prevent adjacent-frame
leakage — no two frames from the same recording ever appear in different
roles. Squat volume is near-uniform across sessions (every session has 3
squat sets of 10 reps, except `w17` with 4 sets/39 reps, which landed in
train), so this split gives balanced squat coverage in every role without
the unreasonably thin val/test session counts a literal 80/10/10 split of
only 21 total sessions would produce (a literal 80/10/10 split would give
~2 sessions each to val/test — this design gives 3 each, a modest but
real improvement, chosen deliberately rather than mechanically applying a
percentage).

## 3. Squat set manifest (real, from actual label files)

`data/datasets/mmfit/manifests/squat_set_manifest.csv` — 64 real squat
sets (one row per set), each recording: session, set index, labeled
frame range, ACTUAL usable frame range (intersected against real pose
data availability, §4), rep count, split assignment, and source video URL.

| Split | Sets | Usable frames (sum) | Reps (sum) |
|---|---|---|---|
| Train | 46 | 28,087 | 459 |
| Val | 9 | 5,489 | 90 |
| Test | 9 | 5,344 | 90 |

## 4. Handling real gaps in the source pose data

8 of 21 sessions' `pose_2d.npy` files are NOT perfectly frame-dense (a
real finding, discovered by an assertion failing during manifest-building,
not assumed) — `w03`, `w04`, `w09`, `w10`, `w12`, `w16`, `w19`, `w20` each
have a small number of missing frame indices (tracking dropouts), ranging
from a handful of 2-15-frame gaps to one 615-frame gap in `w03` outside
the squat-labeled ranges. **Every squat set's usable frame range was
computed as the exact intersection of the labeled range with the real
available-frame set for that session** (a proper lookup, not an
offset/density assumption) — only 20 frames total, across all 64 sets
combined, were excluded this way. No frame was ever assigned fabricated
pose data to paper over a gap.

## 5. Frame sampling strategy

**20 evenly-spaced frames per labeled squat set**, sampled from the
REAL usable-frame list (not a numeric linspace between min/max, which
could land on a gap frame) via `numpy.linspace` over list *positions*.
Deterministic and reproducible (no randomness). Chosen because: MM-Fit
labels sets, not individual repetitions, so exact per-rep phase
boundaries aren't available — even spacing across a whole set's real
duration naturally samples a spread of standing/descending/bottom/
ascending phases across the set's ~10 repetitions without requiring
per-rep boundary detection this phase does not have the data to do
reliably. This is intentionally the SIMPLEST strategy that satisfies the
"do not use every adjacent frame" requirement, not an invented
sophisticated one.

## 6. BODY-18 → COCO-17 mapping

Implemented in `cv_engine/formora_cv/data/mmfit_mapping.py`, using
EXACTLY the mapping verified in Phase 4A.5
(`docs/CUSTOM_DATASET_DECISION.md` §5) — not redefined. Verified by 4
dedicated tests (`cv_engine/tests/test_mmfit_mapping.py`): output count is
17, ordering matches `COCO_KEYPOINT_NAMES` exactly, "neck" is the only
dropped joint, and a synthetic distinct-value test confirms no silent
index-shift.

## 7. Visibility handling

MM-Fit's `pose_2d.npy` carries only (x, y) per joint — no occlusion flag.
**No visibility value was fabricated per-keypoint.** Every converted
keypoint is assigned the SAME documented default
(`DEFAULT_KEYPOINT_VISIBILITY = 2`, "visible") — an explicit, disclosed
approximation applied uniformly, not a per-point judgment presented as
real occlusion ground truth. See `mmfit_mapping.py`'s docstring for the
full rationale.

## 8. Bounding-box derivation

No bounding box is provided by MM-Fit. `derive_bounding_box()` computes
one from the converted COCO-17 keypoints' extent:
- Only points within the image bounds and not NaN are used (missing
  points are ignored, never treated as (0,0)).
- A box is REJECTED (returns `None`, never a fabricated box) if fewer
  than 2 valid points exist, if the padded/clipped box has zero or
  negative area, or if either dimension is below 20px at MM-Fit's native
  1280×720 resolution.
- 15% padding is added around the raw keypoint extent (documented
  rationale: keypoints mark joint centers, not body silhouette edges —
  the real person extends beyond wrists/ankles/head; 15% is a
  conservative, disclosed estimate, not measured against a segmentation
  mask MM-Fit does not provide).
- The box is clipped to image bounds after padding.

Verified by 8 dedicated tests covering the normal case, missing points,
too-few-valid-points, edge-of-image clipping, all-NaN, zero-area, and
below-minimum-size rejection.

## 9. Dataset validation gate

`scripts/validate_mmfit_dataset.py` — run after extraction, before any
training. Checks: image/label pairing, image integrity (corrupt-file
detection via PIL `verify()`), label field count and class ID, keypoint
count (=17) and coordinate range (`[0,1]`), visibility codes restricted to
`{0,1,2}`, box validity, session-level split-overlap (train∩val∩test on
session IDs, not just image filenames), and cross-split exact-duplicate
image detection (MD5 hash). Full report: `evidence/phase_04_training/dataset_validation_report.json`.

**Result:** see §12.

## 10. Visual QA

`scripts/generate_visual_qa.py` — renders bounding box + 17-keypoint
skeleton over a sample of real train/val/test images.
`evidence/phase_04_training/visual_qa_{train,val,test}.jpg`. Manually
inspected before proceeding to training — see §12.

## 11-12. Final dataset statistics (real, executed)

**Extraction was interrupted once** (external process kill, unrelated to
a script error) at 63/64 sets logged, discovered — on systematic
cross-check against actual files, not just the log's last line — to have
left **4 sets** with zero images: `w11 set1` (failed silently mid-run,
cause unconfirmed but likely transient; its source pose data was
independently verified complete with no gaps), `w20 set1`, `w20 set2`,
`w20 set3` (the tail end). All 4 were resumed via
`scripts/resume_mmfit_extraction.py` (reusing the exact same functions,
no logic duplicated) and succeeded on retry.

**Final, verified numbers:**

| | Value |
|---|---|
| Sets complete | **64 / 64** (0 with zero images, min 19 / max 20 frames per set) |
| Total images | **1,265** |
| Train images | 909 |
| Val images | 178 |
| Test images | 178 |
| Unique image hashes | 1,265 (**zero duplicates**, within or across splits) |
| Corrupt images | 0 |
| Missing labels | 0 |
| Critical validation issues | **0** |
| Validation warnings | 0 |

**Validation gate: PASSED** (`scripts/validate_mmfit_dataset.py`,
`evidence/phase_04_training/dataset_validation_report.json`).

**Visual QA:** 18 samples inspected (6 per split) via
`scripts/generate_visual_qa.py`
(`evidence/phase_04_training/visual_qa_{train,val,test}.jpg`), plus a
full-resolution deep-dive on one difficult (dark clothing, deep-squat,
partially self-occluded) frame that looked ambiguous at thumbnail size —
confirmed correct on closer inspection (all 17 keypoint y-coordinates
increase monotonically head→feet as expected; left/right assignment
verified correct against the subject-relative COCO/OpenPose convention).
No mapping or annotation defects found.

**Dataset status: READY FOR TRAINING** — confirmed and approved before
`MMFIT_CUSTOM_V1` was started. See `docs/PHASE_04B_TRAINING_RESULTS.md`
for what happened during training itself.
