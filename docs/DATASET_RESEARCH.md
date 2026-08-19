# FORMORA AI — Dataset Research

Status: Research complete for Phase 0 planning purposes. **No dataset has
been downloaded or trained on yet.** Several entries below are flagged
UNVERIFIED because automated fetch tools were blocked by the source site
(Roboflow returns HTTP 403 to bots; Kaggle pages are JS-rendered) — these
must be manually opened and confirmed (license text, image count, keypoint
schema) before any download or training happens, per the project rule
"do not download or train on a dataset until license and format are
checked."
Last updated: 2026-08-19 (re-verification pass added in Phase 1, same date)

## Phase 1 re-verification note (2026-08-19)

Before Phase 1 concluded, Exercise-Pose and SquatDetect (the two leading
Roboflow candidates below) were re-checked to see if anything had changed
since the original Phase 0 research pass, per the project rule to
re-verify before any download. **No download occurred in Phase 1 — this
was a re-verification checkpoint only, not a decision to use these
datasets** (Phase 1 does not require training data at all).

Result: Roboflow Universe still returns HTTP 403 to automated fetch for
both project pages (confirmed again, same failure mode as before — bot
protection at the HTTP layer, not a CAPTCHA or JS-rendering gap). Fresh
search snippets reproduced the same figures as the original pass (602 /
194 images, CC BY 4.0) rather than providing independent new confirmation
— so this counts as **"could not independently verify beyond prior
snippet-sourced findings,"** not as fresh confirmation. Keypoint schema
(COCO-17 vs. a custom Roboflow skeleton) and train/valid/test split remain
fully unverified for both datasets. **Both still require a manual, logged-in
visit to the Roboflow page before any download**, unchanged from the
original recommendation below.

## Method note

Roboflow Universe pages could not be directly fetched (HTTP 403 to
automated requests); entries below are compiled from cross-checked
search-engine snippets, not a direct page read. Kaggle dataset pages are
JS-rendered and only returned titles to automated fetch; details come from
search snippets. Both are marked "search-snippet sourced" below and require
a manual visit before being relied on.

---

## Base pretraining dataset (not squat-specific)

### COCO-Pose / COCO Keypoints 2017
- **URL:** https://docs.ultralytics.com/datasets/pose/coco/ · https://cocodataset.org/
- **License:** CC BY 4.0 — confirmed directly on Ultralytics docs.
- **Size:** 58,945 images, 156,165 annotated people. Splits: train2017 =
  56,599 images, val2017 = 2,346 images, test-dev2017 = 20,288 images
  (ground truth withheld).
- **Annotation type:** 17-keypoint COCO format `(x, y, visibility)` — this
  is exactly the schema Ultralytics YOLO Pose models (e.g. `yolo11n-pose`)
  are pretrained on.
- **Keypoint format:** COCO-17, native Ultralytics support via
  `coco-pose.yaml`.
- **Classes:** Single "person" class, general everyday activities/poses.
- **Suitability for Ultralytics:** Native — this is the default pretraining
  set for YOLO Pose.
- **Suitability for Squat MVP:** Not squat-specific; used as the pretrained
  backbone starting point (transfer learning base), not as the fine-tuning
  set.
- **Limitations:** No gym/exercise context, no phase or rep labels.

---

## Squat/exercise-specific candidates

### 1. Exercise-Pose (Roboflow Universe, by "HighLight")
- **URL:** https://universe.roboflow.com/highlight-84ih7/exercise-pose
- **License:** CC BY 4.0 (search-snippet sourced — verify on live page)
- **Size:** 602 images across 3 exercise classes (pullup, pushup, squat)
- **Annotation type:** Keypoint detection (Roboflow pose project)
- **Keypoint format:** Not confirmed — Roboflow allows custom skeletons;
  alignment with COCO-17 must be checked manually
- **Split:** Not stated
- **Classes:** pullup, pushup, squat
- **YOLO export:** Yes — Roboflow natively exports YOLO pose format
- **Limitations:** Multi-exercise (squat is a subset, not the whole set);
  keypoint schema unverified; UNVERIFIED — manual check required

### 2. SquatDetect (Roboflow Universe, "squat-2vim8")
- **URL:** https://universe.roboflow.com/squat-2vim8/squatdetect-vgz2p
- **License:** CC BY 4.0 (search-snippet sourced)
- **Size:** 194 images
- **Annotation type:** Keypoint detection, single class ("Person")
- **Keypoint format:** Not confirmed
- **Split:** Not stated
- **Classes:** Person (single class; squat-specific by project scope, not
  by labeled class)
- **YOLO export:** Likely yes (Roboflow standard)
- **Limitations:** Small (194 images); no phase/rep labeling; UNVERIFIED —
  manual check required

### 3. Workout Pose Estimation (Roboflow Universe, by "areeba")
- **URL:** https://universe.roboflow.com/areeba-fmpau/workout-pose-estimation
- **License:** CC BY 4.0 (search-snippet sourced)
- **Size:** 70 images
- **Annotation type:** Keypoint detection, single class ("Lift")
- **Limitations:** Very small; generic "Lift" label, not squat-specific;
  UNVERIFIED

### 4. GYM Dataset (Roboflow Universe, by "WAELai")
- **URL:** https://universe.roboflow.com/waelai/gym-n5rkv
- **License:** NOT CONFIRMED — do not assume CC BY 4.0
- **Size:** 84 images, 22 exercise classes (includes squat, barbell bicep
  curl, others)
- **Limitations:** Very small; scope diluted across 22 classes; license
  unverified — UNVERIFIED, do not use without confirming license

### 5. Exercise Pose Detection (final-year-project, Roboflow Universe)
- **URL:** https://universe.roboflow.com/final-year-project-uyw4z/exercise-pose-detection
- **License:** NOT CONFIRMED
- **Size:** 274 images, squat-focused
- **Annotation type:** Bounding box (object detection), **not keypoints**
- **Limitations:** Wrong annotation type for our pose pipeline; license
  unverified; UNVERIFIED — likely not usable regardless of license

### 6. Squat Exercise Pose Dataset (Kaggle, thashmiladewmini)
- **URL:** https://www.kaggle.com/datasets/thashmiladewmini/squat-exercise-pose-dataset
- **License:** Not stated in accessible content — UNVERIFIED
- **Format:** Tabular CSV of pose-derived features (joint angles, torso
  lean, symmetry score, hip depth, frame number, label) — **not raw images
  or video**
- **Pose source:** "Correct squat" data extracted from YouTube videos via
  MediaPipe Pose (33-point schema — **not COCO-17**, not directly usable by
  YOLO Pose)
- **"Incorrect squat" data:** Synthetically generated by perturbing joint
  angles — not real bad-form footage
- **Limitations:** Wrong format (tabular, not image/video) for training a
  YOLO Pose detector; wrong keypoint schema; half the negative class is
  synthetic. **Not suitable for our training pipeline as-is**, though the
  feature-engineering approach (which angles they compute) is a useful
  cross-reference for our own geometry design.

### 7. Powerlifting Squat Dataset (Kaggle, ayoobaboosalih)
- **URL:** https://www.kaggle.com/datasets/ayoobaboosalih/powerlifting-squat-dataset
- **License:** UNVERIFIED — page details not retrievable via automated
  fetch
- **Everything else:** UNVERIFIED — requires manual visit before any
  consideration

### 8. MM-Fit
- **URL:** https://mmfit.github.io/ · data: https://zenodo.org/records/7672767 (video-only) / https://zenodo.org/records/7607736 (video+depth) · code: https://github.com/KDMStromback/mm-fit
- **License:** CC BY 4.0 — confirmed on the Zenodo record page
- **Size:** 20 workout sessions, ~50 participants, multi-view RGB(-D) video
  + wearable IMU data
- **Annotation type:** 2D/3D pose estimates + trainer-labeled activity type
  and form mistakes (exact keypoint schema not confirmed — likely not
  COCO-17)
- **Classes:** Includes free squats, shoulder press, push-ups, lunges, and
  other full-body exercises
- **YOLO export:** None native; would require reformatting
- **Limitations:** Primarily a sensor-fusion/activity-recognition dataset,
  not a pose-annotation-first dataset; fixed gym camera setup; keypoint
  schema needs verification

### 9. Fitness-AQA (squat, barbell row, overhead press)
- **URL:** https://github.com/ParitoshParmar/Fitness-AQA (ECCV 2022) ·
  access request: https://forms.gle/PbPTX1eVxGpa3QG88
- **License:** UNVERIFIED — gated/request-based access, terms not public
- **Size:** 13,049 video clips, 14.9 hours total, sourced from Instagram/
  YouTube public videos
- **Annotation type:** Video/segment-level quality/error labels (Action
  Quality Assessment), not raw pose keypoints
- **Limitations:** Gated access; underlying video scraped from social media
  raises redistribution-rights questions independent of any label license;
  wrong annotation type for a keypoint-training pipeline without
  substantial rework. **Not recommended** given the licensing ambiguity.

### 10. InfiniteForm (Infinity AI)
- **URL:** https://arxiv.org/abs/2110.01330 · marketplace: https://marketplace.infinity.ai/
- **License:** CC BY 4.0 per secondary sources — verify directly on the
  marketplace page
- **Size:** 60,000 fully synthetic images, 15 fitness pose categories,
  SMPL-X synthetic avatars
- **Annotation type:** Pixel-perfect synthetic 2D keypoints + segmentation +
  depth + occlusion maps
- **Limitations:** 100% synthetic (avatar-rendered, not real humans); not
  confirmed whether "squat" is explicitly one of the 15 categories;
  keypoint schema unconfirmed. A real-only-trained-on-synthetic model risks
  poor generalization to real gym video.

### 11. InfiniteRep (Infinity AI)
- **URL:** https://marketplace.infinity.ai/pages/infiniterep-dataset ·
  https://paperswithcode.com/dataset/infiniterep
- **License:** CC BY 4.0 per secondary sources — verify on marketplace page
- **Size:** 1,000 synthetic videos, diverse avatars, 10 common exercises
  (squats included), 7 unique 3D home-workout scenes
- **Annotation type:** Perfect synthetic ground truth (pose, rep counting)
- **Limitations:** 100% synthetic; YOLO-ready export format not directly
  confirmed, though it has been used with YOLOv8-pose in published work.

---

## License clarity summary

**Reasonably confirmed CC BY 4.0** (still recommend a final manual check
before download, per project rule):
- COCO-Pose (confirmed directly on Ultralytics docs)
- MM-Fit (confirmed on Zenodo)
- Exercise-Pose, SquatDetect, Workout Pose Estimation (Roboflow —
  search-snippet sourced, high confidence, not independently fetched)
- InfiniteForm, InfiniteRep (search-snippet sourced)

**AMBIGUOUS / UNVERIFIED — do NOT download or train on until manually
checked:**
- GYM Dataset (WAELai)
- Exercise Pose Detection (final-year-project) — also wrong annotation type
- Squat Exercise Pose Dataset (Kaggle) — also wrong format/schema
- Powerlifting Squat Dataset (Kaggle) — essentially undocumented
- Fitness-AQA — gated access, scraped-video provenance

---

## Recommendation

**Primary path:** Start from Ultralytics' pretrained COCO-Pose YOLO Pose
weights (CC BY 4.0, no download-and-verify step needed beyond the standard
Ultralytics model download) as the backbone, then fine-tune on
**Exercise-Pose** (602 images, CC BY 4.0, squat class present, Roboflow →
native YOLO export) combined with **SquatDetect** (194 images, same
license family) to increase real-squat sample count. Both must be manually
opened on Roboflow (logged in, not via automated fetch) to confirm the
exact keypoint skeleton definition, true class list, and license text
verbatim before any download — this project's rule against training on
unverified data applies even to high-confidence candidates.

**Supplementary path:** If the ~800 combined real images prove too small
for stable fine-tuning, augment with **InfiniteRep** (synthetic, CC BY 4.0,
squat included, varied avatars/scenes) to increase volume and pose
diversity — not as a replacement for real data, since synthetic-only
training risks poor real-world generalization.

**Avoid for now:** Fitness-AQA (gated, ambiguous license, wrong annotation
type), the two under-documented Kaggle datasets, and the bounding-box-only
"Exercise Pose Detection" set (wrong annotation type for a pose pipeline
regardless of license).

**Required action before Phase 5 (Custom Training) begins:** manually visit
and screenshot/record the license text and dataset stats for whichever
dataset(s) are finally selected, and log that confirmation in this document
and in `docs/DECISIONS.md`.
