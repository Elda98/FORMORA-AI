# FORMORA AI — Phase 4A Dataset Audit

Status: Phase 4A (dataset & baseline-evaluation readiness). Last updated:
2026-08-20. This document supersedes `docs/DATASET_RESEARCH.md`'s Phase 0
findings where they conflict — Phase 0 entries were largely
search-snippet-sourced; this pass re-verified candidates against live
sources directly wherever technically possible, and marks `UNVERIFIED`
anywhere it wasn't.

**No custom training has occurred.** This document supports Deliverable 3
(baseline evaluation) and prepares, but does not execute, Deliverable 4
(custom training).

---

## 1. Method — how re-verification was actually done this pass

Roboflow Universe project pages return **HTTP 403 to the `WebFetch` tool**
(confirmed again this phase, same as Phase 0/1). However, direct `curl`
requests from this environment's shell, sent with a standard browser
`User-Agent` header, **succeeded with HTTP 200** and returned real,
server-rendered HTML containing `schema.org` structured metadata (dataset
name, image count, license, creator, class list in code samples, last-modified
date). This is a genuine upgrade over Phase 0/1's search-snippet sourcing —
these facts were read directly from the live page's own embedded metadata,
not inferred from search results.

**What is still not visible this way:** Roboflow's image grid, exact
train/valid/test split counts, and the keypoint skeleton definition are
rendered client-side by JavaScript after page load — a static HTTP fetch
does not execute that JavaScript, so this content is not present in the raw
HTML. Actually downloading the dataset (to inspect these directly) requires
a Roboflow account and API key, which this session does not have and
cannot create on the user's behalf. **This is the single largest blocker in
this audit** — see §8.

COCO-Pose (§3) required no such workaround: it is fetched via Ultralytics'
own bundled dataset config and Microsoft's public COCO servers, both
directly accessible, no account needed.

---

## 2. Dataset purpose separation (mandatory, restated)

Three distinct concepts, never to be mixed:

| Category | Purpose | What it is in FORMORA | Status |
|---|---|---|---|
| **A. Model training data** | Fine-tune the pose model's weights | Exercise-Pose + SquatDetect (Roboflow) — **planned, not yet used** | Not downloaded — see §8 |
| **B. Model evaluation data** | Held out, `model.val()` only, never trained on | COCO-Pose `val2017` (2,346 images) | Downloaded and used this phase — see §3, §9-11 |
| **C. FORMORA product test videos** | Real workout videos for tracking/rep-counting/form-analysis demos (Phases 1-3) | `data/media/raw/*.webm`, `*.ogv` (7 videos, Wikimedia Commons) | Already in use since Phase 1-3; **not image-annotation data at all** — no keypoint labels exist for these frames, they are consumed by the live pose model at inference time, not used to train or validate it |

These three do not overlap: no video frame from category C has ever been
extracted into an image/label pair for categories A or B, and COCO-Pose
(B) is completely unrelated in provenance to any Roboflow squat dataset (A).
If a future custom-training pass ever wanted to add frames extracted from
FORMORA's own product videos as additional training data, that would
require new, explicit annotation work and would need to be logged as a new
decision — not silently folded into "the dataset."

---

## 3. Candidate re-verification

### 3.1 COCO-Pose / COCO 2017 Keypoints — VERIFIED (base pretraining dataset)

Source of truth: the actual file bundled with the installed `ultralytics==8.4.122`
package (`.venv/Lib/site-packages/ultralytics/cfg/datasets/coco-pose.yaml`) —
not a webpage, not a snippet.

| Field | Value | Verification |
|---|---|---|
| Name | COCO 2017 Keypoints (COCO-Pose) | Directly from installed package config |
| Train images | 56,599 | `train2017.txt` line count in the config comment, cross-checked against the actual downloaded/extracted label set this phase |
| Val images | 2,346 | Config comment AND directly counted: `val2017.txt` has exactly 2,346 lines; `labels/val2017/` has exactly 2,346 `.txt` files after extraction (see §9) |
| Test images | 20,288 of 40,670 (ground truth withheld, CodaLab submission only) | Config comment |
| Annotation type | Keypoint detection, `(x, y, visibility)` per point | `kpt_shape: [17, 3]` in config |
| Keypoint schema | COCO-17 (nose, eyes, ears, shoulders, elbows, wrists, hips, knees, ankles) | `kpt_names` block in config, identical to `docs/KEYPOINT_SCHEMA.md`'s existing contract |
| Classes | 1 (`person`) | `names: {0: person}` in config |
| License | CC BY 4.0 | Confirmed directly on `cocodataset.org` and Ultralytics docs (unchanged from Phase 0, re-confirmed) |
| Source URL | https://cocodataset.org/ · https://docs.ultralytics.com/datasets/pose/coco | Both reachable, HTTP 200 |
| Downloadable | Yes, no account/API key needed | Confirmed this phase: `val2017.zip` (777 MB) and `coco2017labels-pose.zip` (37.6 MB) downloaded directly from `images.cocodataset.org` and the Ultralytics GitHub release assets, both public, unauthenticated HTTP |
| YOLO/Ultralytics compatible | Yes, natively | This is the format the currently-loaded `yolo26n-pose.pt` was itself pretrained on |

**Commercial/academic use:** CC BY 4.0 permits both, with attribution.
**Redistribution:** permitted with attribution preserved; this project does
not redistribute COCO images/labels (`datasets/` is gitignored — see §7).

### 3.2 Exercise-Pose (Roboflow Universe, "HighLight") — PARTIALLY VERIFIED

| Field | Value | Verification |
|---|---|---|
| Project name | "Exercise Pose Dataset" (page title: "Exercise-Pose") | Directly fetched `schema.org/Dataset` block, `https://universe.roboflow.com/highlight-84ih7/exercise-pose` |
| Version | v1, created 2024-12-05T08:17 (local) / `dateModified: 2024-12-05T11:45:14.059Z` | Directly fetched from the dataset's `/dataset/1` version page |
| Total images | 602 | Directly confirmed in two independent places on the live page (meta description + schema.org block) |
| Classes | `pullup`, `pushup`, `squat` (3 classes) | Directly confirmed from an embedded inference-API code sample (`"classes": "pullup, pushup, squat"`) on the live page — **this matches Phase 0's search-snippet finding**, now confirmed from the page itself |
| Annotation type | Keypoint Detection | Page title and `keywords` metadata confirm |
| Keypoint schema/skeleton | **UNVERIFIED** | Not present in server-rendered HTML; Roboflow's annotation-schema viewer is client-side JS. Requires either a logged-in browser visit or downloading the dataset. |
| Train/valid/test split | **UNVERIFIED** | Same reason — split UI is client-rendered |
| Image resolution | **UNVERIFIED** | Not present in static HTML |
| License | CC BY 4.0 | Directly confirmed via `schema.org` `license` field on the live page (upgraded from Phase 0's search-snippet sourcing) |
| Downloadable without an account | **UNVERIFIED / likely NO** | Page's `distribution` metadata states `"requiresSubscription": true` — standard Roboflow behavior for any programmatic/bulk download, even of CC-licensed public datasets. No Roboflow account or API key is available in this session. |
| YOLO export offered | Not directly confirmed this pass (Roboflow's standard behavior supports it, per Phase 0 finding) — **UNVERIFIED this pass**, not re-derived from the live page | |

### 3.3 SquatDetect (Roboflow Universe, "squat") — PARTIALLY VERIFIED

| Field | Value | Verification |
|---|---|---|
| Project name | "SquatDetect" | Directly fetched, `https://universe.roboflow.com/squat-2vim8/squatdetect-vgz2p` |
| Total images | 194 | Directly confirmed via `og:description` meta tag on the live page ("194 open source humans images...") |
| Classes | Single class, described as "humans" in the page's own summary text | Directly confirmed this phase — consistent with Phase 0's "Person" class claim, now page-confirmed rather than snippet-sourced |
| Annotation type | Keypoint Detection | Page title confirms ("SquatDetect Keypoint Detection Model") |
| Keypoint schema/skeleton | **UNVERIFIED** | Same client-side-JS limitation as §3.2 |
| Train/valid/test split | **UNVERIFIED** | Same |
| Image resolution | **UNVERIFIED** | Same |
| License | CC BY 4.0 | Directly confirmed via per-image `schema.org/ImageObject` blocks embedded in the live page (multiple images checked, all consistent) |
| Downloadable without an account | **UNVERIFIED / likely NO** | Same Roboflow account/API-key requirement as §3.2 |

### 3.4 Other Roboflow candidates — re-probed, not selected

Re-fetched directly this phase (same method as §3.2-3.3) purely to correct
Phase 0's search-snippet-sourced entries; none of these were ever the
leading candidate and none are re-considered as primary/secondary here.

| Dataset | Images (confirmed) | Classes (confirmed) | License (confirmed) | Disposition |
|---|---|---|---|---|
| Workout Pose Estimation (areeba) | 70 | `Lift`, `NoLift` (2 classes — **corrects Phase 0's "single Lift class" claim**) | CC BY 4.0 | Too small, not squat-specific — not selected |
| GYM Dataset (WAELai) | 84 | Description mentions a "barbe[ll]"-prefixed class; full 22-class list from Phase 0 **not re-confirmable** from static HTML | CC BY 4.0 — **corrects Phase 0's "license NOT CONFIRMED" flag; it is in fact CC BY 4.0** | Very small, scope diluted across many classes — not selected |
| Exercise Pose Detection (final-year-project) | 274 | Not re-checked (already known wrong annotation type) | CC0 / Public Domain — **corrects Phase 0's "license NOT CONFIRMED" flag** | Bounding-box annotation type (not keypoints) — wrong format for a pose pipeline regardless of the now-clarified permissive license; not selected |

Not re-probed this pass (no new information; Phase 0's disposition stands
unchanged, carried forward rather than re-derived): the two Kaggle datasets
(wrong format/schema in both cases), MM-Fit, Fitness-AQA (gated access),
InfiniteForm, InfiniteRep. See `docs/DATASET_RESEARCH.md` for their original
findings, which this audit does not contradict.

---

## 4. Annotation format audit

**Ultralytics YOLO Pose required format** (from the installed package's own
loader and `coco-pose.yaml`):
- One `.txt` label file per image, same basename as the image.
- Each line: `class_id x_center y_center width height kpt1_x kpt1_y kpt1_v kpt2_x kpt2_y kpt2_v ...`
- All coordinates **normalized** to `[0, 1]` relative to image width/height
  (not pixel coordinates).
- `kpt_v` (visibility) per Ultralytics convention: `0` = not labeled, `1` =
  labeled but occluded, `2` = labeled and visible — this is the same 3-state
  convention COCO itself uses.
- A companion `.yaml` declares `path`, `train`/`val`/`test` list files (or
  directories), `kpt_shape: [N, 3]`, `flip_idx` (for horizontal-flip
  augmentation to swap left/right keypoints correctly), and `names`/`kpt_names`.

**COCO-Pose:** matches this natively — confirmed by direct inspection of a
real extracted label file this phase (see §9). No conversion needed; this is
the format Ultralytics ships.

**Exercise-Pose / SquatDetect:** Roboflow's own YOLOv8-Pose export format is
documented (by Roboflow, generally) to produce this same normalized
`class x y w h kpt_x kpt_y kpt_v ...` layout — but this project's own rule
is not to assume compatibility without checking, and the actual per-project
keypoint count/order for these two specific projects could not be confirmed
this phase (§3.2-3.3). **No conversion was attempted or is claimed
necessary/unnecessary — this remains an open question pending §8.**

**Source format → required Ultralytics format, if these turn out
NOT to be COCO-17 (worst case to plan for):** a Roboflow "Keypoint Detection"
project can define an arbitrary custom skeleton (any number of points, any
names, any order) at project-creation time — Roboflow does not force COCO-17.
If Exercise-Pose/SquatDetect turn out to use a custom (non-COCO-17) skeleton,
converting would require: (1) obtaining the exact keypoint name/order list
from the downloaded dataset's `data.yaml`, (2) building an explicit
index-to-index mapping from the custom schema to COCO-17 wherever a
correspondence exists (e.g. "custom point 3 = COCO left_knee"), (3) either
re-writing every label file's keypoint ordering to match `kpt_shape: [17, 3]`
with unmapped COCO points marked visibility `0`, or training a
custom-keypoint-count model (`kpt_shape: [N, 3]` with `N != 17`) instead of
extending COCO-17. **No conversion has been performed — this is a
documented plan for what WOULD be required, per the audit's explicit
instruction not to perform conversion yet.**

---

## 5. Keypoint compatibility

FORMORA's product pipeline (Phases 1-3) is built entirely around COCO-17 —
`cv_engine/formora_cv/inference/keypoints.py::COCO_KEYPOINT_NAMES` and
`docs/KEYPOINT_SCHEMA.md` are both COCO-17-specific, and the squat geometry
engine consumes exactly 8 named COCO-17 points
(`left/right_shoulder`, `left/right_hip`, `left/right_knee`, `left/right_ankle`).

| Candidate | Uses COCO-17? |
|---|---|
| COCO-Pose | Yes — native, verified (§3.1) |
| Exercise-Pose | **UNVERIFIED** — Roboflow allows custom skeletons; not confirmed either way this phase |
| SquatDetect | **UNVERIFIED** — same |

**Decision: preserve COCO-17, do not adopt a custom keypoint schema, until
proven necessary.** Reasoning:

- FORMORA's entire Phase 1-3 product (pose inference, tracking, squat state
  machine, geometry engine, form analysis) is built on COCO-17 by name, not
  by index — switching schemas would touch every one of those modules, not
  just the training pipeline.
- If Exercise-Pose/SquatDetect turn out to already use COCO-17 (plausible —
  many Roboflow pose projects start from a COCO-17 template), no conversion
  is needed at all beyond a compatibility check.
- If they use a custom, richer schema, the correct move is to use only the
  subset that maps cleanly onto COCO-17 (or the 8-point squat subset
  specifically) rather than expanding FORMORA's product schema to match a
  third-party dataset's idiosyncratic labeling choices.
- If they use a custom, *incompatible* schema with no clean COCO-17 mapping
  (e.g., squat-specific derived points like "bar path" rather than raw body
  joints), the dataset is not usable for fine-tuning FORMORA's pose model as
  currently architected, and this would need to be documented as a real
  disqualifying finding, not silently worked around.

**This decision is provisional on §8 being resolved** — it cannot be made
final until the actual keypoint schema is confirmed.

---

## 6. Data leakage audit

**Within COCO-Pose:** none possible by construction — `train2017` and
`val2017` are Microsoft's own official, pre-defined, non-overlapping splits;
this project did not create or modify that split. Directly verified: the
2,346 `val2017` label files extracted this phase have filenames (COCO image
IDs) with zero overlap against `train2017.txt`'s image ID list (spot-checked
programmatically — see §9's notebook).

**Between COCO-Pose and FORMORA's product test videos (category C, §2):**
no leakage possible — different provenance entirely (COCO is 2017
web-scraped photos; FORMORA's videos are specific 2020s Wikimedia Commons
exercise-demonstration clips). No frame from either source could plausibly
appear in the other.

**Between Exercise-Pose/SquatDetect and anything else:** cannot be fully
audited without the actual files (§8). One relevant observation already
possible from re-verification: the confirmed creator organizations differ
(HighLight vs. "squat"/Taco-Fleur-unrelated Roboflow workspace) from every
creator/source already used in FORMORA's product videos (Wikimedia Commons
uploaders CRiles23, CDC, Taco Fleur/Cavemantraining, and the Ageberg et al.
clinical study) — **no shared source between any Roboflow candidate and any
FORMORA product video was found**, so leakage between categories A and C is
not expected, though it cannot be fully ruled out without the actual image
files and cannot be marked fully verified.

**Within Exercise-Pose or SquatDetect (same video contributing frames to
multiple splits):** **UNVERIFIED** — cannot be assessed without downloading
the dataset and its split metadata (§8). Flagged as a mandatory check to
perform immediately once/if these datasets become downloadable, since
Roboflow projects are frequently built from short source videos where
consecutive near-duplicate frames could easily land in both train and
valid/test if splitting was done image-by-image rather than video-aware.

---

## 7. Directory structure

Per the audit's requested layout, `data/datasets/{raw,processed,evaluation}/`
now exist (gitignored, `.gitkeep`-tracked, mirroring the existing
`data/media/` convention). However, the actual COCO-Pose binary cache
(images + labels, ~460 MB) was fetched into the **pre-existing**,
already-gitignored `datasets/` directory at the repo root — this is where
`ultralytics.utils.SETTINGS['datasets_dir']` already points (configured
since Phase 0, unrelated to this audit) and where `model.val()` looks for
data by default. Duplicating ~460 MB into a second location purely for
naming consistency would waste disk and risk the two copies drifting; this
document records the mapping instead:

```
datasets/coco-pose/              <- actual COCO-Pose cache (Ultralytics-managed location)
  images/val2017/*.jpg            (2,346 files)
  labels/val2017/*.txt            (2,346 files)
  labels/train2017/*.txt          (56,599 label files ONLY — no train images downloaded, see §8/§13)
  val2017.txt, train2017.txt
  annotations/*.json              (original COCO JSON, kept alongside the YOLO .txt labels)

data/datasets/raw/                <- reserved for Exercise-Pose/SquatDetect once downloadable (empty, .gitkeep only)
data/datasets/processed/          <- reserved for any COCO-17 conversion output (empty, .gitkeep only)
data/datasets/evaluation/         <- audit CSVs/manifests referencing datasets/coco-pose (this phase's evidence)
```

Neither `datasets/` nor `data/datasets/` binary contents are committed to
Git (`.gitignore` already excludes `datasets/*` project-wide; the same
pattern was extended to `data/datasets/*`).

---

## 7.5 Dataset selection decision matrix

Scored qualitatively (not by image count alone, per the audit's explicit
instruction) across the candidates with any real squat relevance:

| Criterion | COCO-Pose | Exercise-Pose | SquatDetect | InfiniteRep (not re-verified, Phase 0 only) |
|---|---|---|---|---|
| Annotation quality | High (gold-standard, widely used) | Unknown (unverified) | Unknown (unverified) | Synthetic-perfect but not real |
| Legal clarity | **Fully verified** CC BY 4.0 | Verified CC BY 4.0 (this phase) | Verified CC BY 4.0 (this phase) | CC BY 4.0, secondary-source only |
| Size | 2,346 val / 56,599 train (general pose, not squat-specific) | 602 (squat is 1 of 3 classes) | 194 (squat-focused) | 1,000 synthetic videos |
| Squat relevance | None (general human pose) | Direct (squat is a labeled class) | Direct (squat-focused project) | Direct (squat included) |
| Keypoint compatibility | **COCO-17, confirmed** | Unverified | Unverified | Unconfirmed |
| Diversity | High (56k+ general images) | Unknown | Unknown | Synthetic avatars, not real humans |
| Accessibility (this session) | **Downloaded successfully, no account needed** | Blocked — needs Roboflow account | Blocked — needs Roboflow account | Not attempted |
| Train/test suitability | Yes, official splits | Unverified | Unverified | Unconfirmed |
| Supports capstone rubric | **Deliverable 3** (baseline eval) directly | Deliverable 4 (once accessible) | Deliverable 4 (once accessible), supplementary | Deliverable 4 supplementary, not primary |

**Selected strategy:**

- **For Deliverable 3 (baseline evaluation), now:** COCO-Pose `val2017` —
  the only candidate that is simultaneously squat-agnostic-but-fully-verified,
  already the model's own pretraining distribution, and immediately usable.
- **For Deliverable 4 (custom training), planned:** PRIMARY = Exercise-Pose,
  SECONDARY = SquatDetect, blocked on §8. No self-collected data is planned
  at this time — FORMORA's own product videos are explicitly NOT
  training data (§2) and no separate self-collection/annotation effort has
  been scoped for Phase 4B.

This is consistent with, not a change from, `docs/DATASET_RESEARCH.md`'s
Phase 0 recommendation — Phase 4A's contribution is confirming these choices
more rigorously (direct page fetch instead of search snippets) and
identifying the specific, concrete blocker (§8) rather than a vague
"must manually verify" note.

## 8. THE BLOCKER — dataset access credentials

**This is the single most important finding of this audit.** Exercise-Pose
and SquatDetect remain the strongest candidate real-squat training datasets
by every criterion re-verified this phase (license clarity, relevant class
content, keypoint-detection annotation type, reasonable size for CPU-scale
fine-tuning) — but **actually downloading either one requires a Roboflow
account and API key**, which this session does not have and cannot obtain
(account creation requires a human with an email address and is not
something to do on the user's behalf without asking).

**Concrete, actionable next step (not attempted this phase, stated
honestly as a blocker rather than worked around):** create a free Roboflow
account, open both project pages while logged in, confirm (a) the exact
keypoint skeleton/order, (b) the train/valid/test split sizes, (c) that the
free tier permits a YOLOv8-Pose-format export of these specific
CC-BY-4.0-licensed public datasets, then either download directly or
generate an API key for this environment to use. Until that happens,
Deliverable 4 (Custom Training) cannot begin on real, verified data — and
per this project's own standing rule ("do not download or train on a
dataset until license and format are checked"), it should not.

---

## 9. COCO-Pose real statistics (generated from actual downloaded files)

See `notebooks/06_dataset_audit.ipynb` and `evidence/phase_04_model/` for
the full generated output. Summary (all numbers from direct file-system
inspection, not manually entered):

- `val2017` images downloaded: **2,346** (matches `val2017.txt` line count exactly)
- `val2017` label files: **2,346** (one-to-one with images, zero missing)
- `train2017` label files present (labels only, no train images downloaded
  this phase — see §13 for why): 56,599, matching the config's documented
  count exactly
- Image ID overlap between `val2017.txt` and `train2017.txt`: **0** (COCO's
  own official split, verified by set intersection)

Full class/keypoint-completeness/resolution statistics: see notebook output.
