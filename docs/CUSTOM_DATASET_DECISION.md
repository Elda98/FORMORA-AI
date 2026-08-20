# FORMORA AI — Phase 4A.5 Final Custom-Training Dataset Decision

Status: Phase 4A.5. Last updated: 2026-08-20. This document supersedes
`docs/DATASET_AUDIT.md` §7.5's decision matrix (Phase 4A) where it
conflicts — Phase 4A's matrix was built before the Roboflow blocker was
conclusively confirmed and before alternative candidates were researched.
**No training has occurred.** `model.train()` was not called.

---

## 1. Roboflow access — conclusively verified blocked

Phase 4A already found Roboflow Universe project pages return HTTP 403 to
automated fetch tools but HTTP 200 to a plain browser-User-Agent `curl`
request. This phase went one step further and called Roboflow's own public
data-export REST endpoint directly (the same endpoint the "Download
Dataset" button on the website itself calls) with no API key, to get an
unambiguous, official answer rather than inferring one from page metadata:

```
GET https://api.roboflow.com/highlight-84ih7/exercise-pose/1/yolov8?api_key=&format=yolov8
→ HTTP 401
→ {"error":{"message":"This method requires your API key.", "type":"OAuthException", ...}}
```

**Finding: `ROBOFLOW_ACCESS_BLOCKED`.** This is Roboflow's own official API
declining the request for lack of credentials — not a scraping attempt, not
a bypass, not a rate-limit issue. No further time was spent trying to route
around it (no unofficial workarounds, no scraping of protected endpoints,
no borrowed credentials), per this phase's explicit instruction.

## 2. Public datasets researched this phase

Beyond Phase 4A's already-documented candidates (Exercise-Pose, SquatDetect,
Workout Pose Estimation, GYM Dataset, Exercise Pose Detection — all
Roboflow, all re-confirmed still blocked or unsuitable, not re-litigated
here), this phase searched specifically for candidates NOT gated behind an
account/API key:

| Candidate | Source | Verdict |
|---|---|---|
| **MM-Fit** | Zenodo + direct S3 mirror | **Selected as primary** — see §3-6 |
| TrainingDataPro/pose_estimation | Hugging Face | **Rejected** — license is CC-BY-NC-ND-4.0 (non-commercial, **no-derivatives**, which specifically prohibits fine-tuning a model on it — a fine-tuned model is a derivative work); the public HF page is explicitly "just an example," full dataset requires purchase/contact |
| FormCoach | Referenced in arXiv 2508.07501, hosting unclear | **Rejected** — wrong annotation type: rubric-based expert-vs-user video-pair labels for form-correction feedback, not raw image+keypoint annotations; would need this project to first run its own pose estimator on the videos to generate pseudo-labels, which is a fundamentally different (and much weaker-evidence) undertaking than using a real annotated keypoint dataset |
| EC3D | GitHub (`Jacoo-Zhao/3D-Pose-Based-Feedback-For-Physical-Exercises`) | **Rejected** — wrong modality entirely: 3D skeleton coordinate sequences `(29789, 3, 25)` from what is described as a Kinect-like capture system, not RGB images with 2D keypoint/bounding-box labels; incompatible with Ultralytics YOLO-Pose's image-based training pipeline regardless of license |
| Leeds Sports Pose (LSP) | Originally leeds.ac.uk, now scattered re-uploads (HF mirrors) | **Rejected** — not squat-specific (Flickr "parkour/gymnastics/athletics" tags, general sports poses); 14-keypoint schema, not COCO-17 (missing eyes/ears/nose, different joint set, would need a lossy mapping); **official source is down**, current copies are third-party re-uploads of uncertain license chain-of-custody — this project's standing rule against using unclear-provenance data applies |
| InfiniteRep / InfiniteForm (Infinity AI marketplace) | `marketplace.infinity.ai` | **UNVERIFIED — site unreachable this session** (`curl`: `Couldn't resolve host`, DNS failure from this environment; `WebFetch`: `getaddrinfo ENOTFOUND`). Not rejected on the merits — genuinely could not be checked. Flagged for a future re-check from a different network/environment, not silently dropped |

## 3. MM-Fit — direct verification

**Source:** https://mmfit.github.io/ · data: Zenodo record
https://zenodo.org/records/7672767 (video-only, 39.1 GB across 21 session
videos) and https://zenodo.org/records/7607736 (video+depth) · mirrored at
`https://s3.eu-west-2.amazonaws.com/vradu.uk/mm-fit.zip` (confirmed via
direct `HEAD` request: HTTP 200, `Content-Length: 1,742,309,258` bytes
≈ 1.66 GB, no authentication required, no redirect to a login page) ·
code: https://github.com/KDMStromback/mm-fit (MIT-licensed code; the DATA
itself is separately CC BY 4.0, confirmed directly on the Zenodo record
page, not a secondary source).

**Downloaded and verified this phase** (`datasets/mm-fit-inspect/mm-fit.zip`,
~1.66 GB). Direct inspection (`unzip -l`, 324 files) found this S3 mirror
contains **sensor and pose numpy arrays plus label CSVs only — zero video
or image files** (no `.mp4`/`.jpg`/`.png` anywhere in the archive). The RGB
video is a SEPARATE download, per session: verified directly via `HEAD`
request that `zenodo.org/records/7672767`'s `w00_rgb.mp4` alone is HTTP
200, 2,169,262,910 bytes (~2.02 GB), no authentication — confirming the
full video set (21 sessions) is genuinely accessible, just not yet
downloaded this session (≈39 GB total, not needed to make this dataset
decision). **This is a real, disclosed limitation, not a blocker**: using
MM-Fit for YOLO-Pose image training requires downloading the video
separately and extracting/aligning frames — more engineering than a
ready-made image+label dataset, honestly stated as future Phase 4B work.

## 4. MM-Fit — real dataset statistics (from actual extracted files)

Full evidence: `evidence/phase_04_dataset/mmfit_all_exercise_sets.csv`,
`mmfit_squat_set_frame_ranges.csv`, `mmfit_structure_verification.json`.

- **21 workout sessions** (`w00`-`w20`), each a single continuous recording
  (session `w00`: 63,918 frames in its pose arrays — a long multi-exercise
  circuit, not 21 separate short clips).
- **10 exercise classes** + a `non_activity` background class, confirmed by
  parsing every real `*_labels.csv` file (616 labeled sets total across all
  sessions): `squats`, `lunges`, `bicep_curls`, `situps`, `pushups`,
  `tricep_extensions`, `dumbbell_rows`, `jumping_jacks`,
  `dumbbell_shoulder_press`, `lateral_shoulder_raises`.
- **Squats specifically:** present in **21 of 21 sessions** (every
  participant/session did squats), **64 total labeled squat sets, 639 total
  squat repetitions**, spanning **38,876 raw frames** across all squat sets
  combined (mean ≈607 frames per set) — real, rep-level, per-set ground
  truth (start frame, end frame, rep count), not just a static image count.
- **No participant-count figure was directly verified this session** — the
  session-folder naming (`w00`-`w20`, 21 sessions) does not by itself
  confirm 21 distinct people (could be fewer participants across multiple
  sessions each); the source paper likely states this exactly but was not
  successfully text-extracted this session (PDF fetch failed, see §3).
  **UNVERIFIED: exact participant count.**

## 5. MM-Fit — annotation format and keypoint schema (source-code-verified, not inferred)

Verified directly from the actual downloaded `.npy` arrays AND the
dataset authors' own `utils/plotting.py` docstrings + skeleton-drawing
code (`github.com/KDMStromback/mm-fit`) — not assumed from the array shape
alone:

- `pose_2d.npy`: shape `(2, n_frames, 19)` — column 0 of the last axis is a
  frame-index/timestamp, leaving **18 real (x, y) keypoints per frame**.
- The authors' own docstring: `"numpy array (2 x 18) with x, y coordinates
  with COCO keypoint format"` — and the skeleton-drawing function's limb
  list (`(0,1),(0,14),(0,15),(14,16),(15,17),(1,2),(2,3),(3,4),(1,5),(5,6),
  (6,7),(1,8),(1,11),(8,9),(9,10),(11,12),(12,13)`) matches the classic
  **OpenPose BODY-18** joint graph exactly (nose, **neck**, R/L
  shoulder/elbow/wrist, R/L hip/knee/ankle, R/L eye/ear) — confirmed by
  connectivity, not guessed from the count alone.
- `pose_3d.npy`: shape `(3, n_frames, 18)` → 17 real (x,y,z) keypoints,
  and the authors' docstring for this one says `"(3 x 17) ... COCO keypoint
  format"` — the 3D data is already in true 17-joint order (no neck).
- **Keypoint mapping required for the 2D data FORMORA would actually use:**
  drop joint index 1 (`neck` — has no COCO-17 equivalent, so this is
  omitting a joint that genuinely doesn't exist in the target schema, not
  inventing or discarding a real COCO-17 landmark), then reorder the
  remaining 17 joints into COCO-17's index order. This is a standard,
  widely-documented OpenPose-18-to-COCO-17 conversion (the two schemas are
  the same 17 body joints plus OpenPose's extra "neck" point) — **a
  defensible mapping exists**, per the project's requirement not to
  proceed if one didn't.
- **No visibility/confidence channel**: `pose_2d.npy` stores only (x, y) —
  no third dimension marking occluded vs. visible. Ultralytics'
  `kpt_shape=[17,3]` expects a visibility value per keypoint; converting
  this data would require assigning a **default** visibility (e.g.
  uniformly "visible") rather than a real per-keypoint occlusion label
  from the source. Disclosed as a real annotation-quality limitation.
- **No bounding box provided.** A YOLO-Pose label needs one; it would need
  to be **derived** from the 2D keypoint extent (min/max x, y + padding) —
  a standard, common technique when a dataset provides keypoints but not a
  separate detector-quality box, but an approximation nonetheless,
  disclosed rather than presented as a real annotated box.

**Net assessment:** the keypoint SCHEMA is compatible (clean, standard,
well-documented mapping), but the ANNOTATION is machine-generated
(originally produced by an off-the-shelf pose estimator, not
human-verified) and incomplete relative to a purpose-built YOLO-Pose
dataset (no box, no visibility flag). This is real, usable training
signal — not the same quality tier as a hand-annotated dataset, and this
document does not pretend otherwise.

## 6. MM-Fit — leakage audit

- **Zero relationship to COCO-Pose:** completely independent provenance
  (a 2020 university-recorded multimodal exercise dataset vs. 2017
  web-scraped COCO photos) — no risk of contaminating the held-out
  COCO-Pose `val2017` baseline (`docs/PHASE_04A_RESULTS.md`), which
  remains untouched and is NOT used as training data, per this phase's
  explicit requirement.
- **Zero relationship to FORMORA's own product test videos** (Wikimedia
  Commons clips, Phases 1-3) — different provenance entirely.
- **Within MM-Fit itself:** sessions are the natural person/recording-level
  unit (each `wNN` session is one continuous recording). **Person-level
  split separation is possible and is the recommended design**: assign
  entire sessions to train/val/test (never split a single session's frames
  across two roles) — this avoids the classic near-duplicate-frame leakage
  risk of splitting a continuous video by individual frame. **Not yet
  designed in detail** (which specific sessions go where) — deferred to
  Phase 4B once frame extraction actually happens, per this phase's rule
  against finalizing a split before the data pipeline exists. Exact
  participant identity per session is unverified (§4), so true
  cross-session person-level independence cannot be fully confirmed, only
  session-level independence.

## 7. MM-Fit — license and attribution

**CC BY 4.0**, confirmed directly on the Zenodo record page (both the
video-only record `7672767` and the video+depth record `7607736`).
Permits commercial and academic use, modification (including training a
derivative model), and redistribution, provided attribution is given.
**Required attribution** (from the dataset's own citation, Zenodo/GitHub):
Ström­bäck, D., Huang, S., & Radu, V. (2020). *MM-Fit: Multimodal Deep
Learning for Automatic Exercise Logging across Sensing Devices.*
Proceedings of the ACM on Interactive, Mobile, Wearable and Ubiquitous
Technologies (IMWUT), 4(4). To be added to `data/media/metadata/CREDITS.md`
(or an equivalent dataset-credits file) if/when this data is actually
incorporated into a training run in Phase 4B — not yet added, since no
training or dataset incorporation has occurred.

---

## 8. Final decision matrix

Weighted per the phase's fixed criteria (A=20%, B=20%, C=20%, D=15%,
E=10%, F=5%, G=5%, H=5%). Scores 0-10, real judgment based on the
verification above, not a size-driven ranking.

| Candidate | A Legal (20%) | B Annotation quality (20%) | C Squat relevance (20%) | D Keypoint compat (15%) | E Diversity (10%) | F Size (5%) | G Accessibility (5%) | H CPU feasibility (5%) | **Weighted score** | Decision |
|---|---|---|---|---|---|---|---|---|---|---|
| **MM-Fit** | 10 | 5 (machine-generated, no box/visibility, needs derivation) | 9 (squats in 21/21 sessions, 639 real reps, rep-level labels) | 7 (18-joint OpenPose, standard mapping to COCO-17 exists, but not native) | 4 (single lab, unconfirmed but likely small participant count, fixed camera rig) | 7 (639 squat reps / ~38.9k frames far exceeds the blocked candidates' 602/194 static images) | 9 (fully downloadable, no auth; video is a large but real separate download) | 6 (moderate — frame extraction + bbox derivation + remap needed before any training) | **7.35** | **PRIMARY** |
| Exercise-Pose (Roboflow) | 9 | 5 (unverified, assumed reasonable) | 7 (squat 1 of 3 classes) | 3 (schema unverified, real risk of non-COCO-17) | 4 (602 images, one small creator) | 5 | 0 (blocked) | 7 | **5.65** | **BACKUP** (re-attempt if Roboflow access is ever obtained) |
| SquatDetect (Roboflow) | 9 | 5 (unverified) | 6 (squat-scoped project, generic "Person" class) | 3 (unverified) | 3 (194 images) | 3 | 0 (blocked) | 8 | **5.30** | **BACKUP** |
| EC3D | 6 (unverified license) | 4 (real 3D skeleton sequences, but wrong modality) | 8 (squat/lunge/plank specific) | 0 (3D skeleton, not 2D image+keypoint; incompatible modality) | 4 | 4 | 8 (direct GitHub download) | 2 | **4.70** | **REJECTED** |
| Leeds Sports Pose | 3 (official source down, uncertain re-upload provenance) | 6 (real human-annotated, historically well-regarded) | 1 (not exercise-specific) | 4 (14-kpt, different joint set) | 6 (varied sports photos) | 6 | 5 (mirrored on HF, but chain-of-custody unclear) | 8 | **4.15** | **REJECTED** |
| FormCoach | 5 (license unclear) | 3 (wrong annotation type — video pairs/rubric, not keypoints) | 8 (squat included, real exercise-form focus) | 0 (no raw keypoint labels at all) | 6 | 5 | 3 (hosting unclear) | 3 | **4.35** | **REJECTED** |
| TrainingDataPro/pose_estimation | 1 (NC-ND, no derivatives) | 4 | 2 (general pose, not exercise) | 4 (18-kpt, non-COCO order) | 5 | 3 | 2 (sample-only, full set requires purchase) | 6 | **3.05** | **REJECTED** |
| InfiniteRep / InfiniteForm | — | — | — | — | — | — | — | — | **UNVERIFIED** | **UNVERIFIED** (site unreachable this session, not scored) |

Ranked by weighted score: MM-Fit (7.35) > Exercise-Pose (5.65) > SquatDetect
(5.30) > EC3D (4.70) > FormCoach (4.35) > Leeds Sports Pose (4.15) >
TrainingDataPro (3.05). The two Roboflow candidates score respectably
(legal clarity and CPU feasibility are both fine) but are dragged to
`BACKUP` by a hard `0` on accessibility (§1) — a real blocker, not a
score-tuning choice.

**MM-Fit wins clearly on the criteria that matter most for this project's
actual goal** (legal clarity, real squat-specific volume with genuine
rep-level structure, a defensible keypoint mapping) even though it is not
the most "ready to train on tomorrow" option — consistent with the
instruction not to let convenience or size alone drive the decision.

## 9. Self-collection fallback assessment

**Not selected as the sole path**, but recommended as a genuine
supplement (§12/Final Decision) rather than rejected outright, because
MM-Fit's real, disclosed weakness is diversity (§4, §8 column E): it is a
single-lab, fixed-camera-rig recording, which does not resemble FORMORA's
actual real-world use case (varied home/gym settings, varied camera
angles, varied body types/clothing — the same diversity Phase 1-3's
Wikimedia-sourced product videos already demonstrate matters). Public data
alone (MM-Fit) resolves the "do we have ANY real, legally-clear,
squat-relevant, rep-labeled training data" problem; self-collection would
specifically resolve the diversity gap MM-Fit cannot.

Full proposed protocol (not started, no recording has occurred):
`docs/SELF_COLLECTION_PROTOCOL.md`.

## 10. Training/validation/test separation (final)

| Category | Content | Role |
|---|---|---|
| Custom training data | MM-Fit squat-labeled frame ranges (a subset of sessions, TBD in Phase 4B) | Fine-tuning |
| Custom validation data | MM-Fit squat-labeled frame ranges from DIFFERENT sessions than training (session-level split, never frame-level) | Early stopping / hyperparameter checks during Phase 4B |
| Custom test data | MM-Fit squat-labeled frame ranges from sessions held out from BOTH training and validation, OR self-collected data if pursued (§9) — a genuinely independent-source test set is preferred if self-collection happens | Final, one-time comparison against the pretrained baseline |
| COCO baseline evaluation | `datasets/coco-pose/val2017` (Phase 4A) | **Held out, never used as training data — untouched by this phase** |
| FORMORA product videos | 7 Wikimedia Commons clips (Phases 1-3) | Product demonstration only — never training or evaluation image/label data |

No dataset has been split yet (no frames have been extracted from MM-Fit
video, which itself has not been downloaded this phase — §3). This table
states the DESIGN, not an executed split, per the phase's explicit rule
against splitting after looking at results, and against finalizing before
the actual data pipeline exists.

---

## 11. Evidence generated this phase

`evidence/phase_04_dataset/`:
- `mmfit_all_exercise_sets.csv` — all 616 labeled exercise sets across all 21 sessions, real, parsed from the actual downloaded label files.
- `mmfit_squat_set_frame_ranges.csv` — all 64 real squat sets with exact frame ranges and rep counts.
- `mmfit_structure_verification.json` — real array shapes, docstring quotes, skeleton connectivity, and the keypoint-mapping/limitation notes (§5).
- `roboflow_401_verification.json` — the exact API response confirming `ROBOFLOW_ACCESS_BLOCKED` (§1).
- `dataset_decision_matrix.csv` — the scored table from §8, machine-readable.

---

## 12. FINAL DECISION

**OPTION B: PUBLIC DATASET + SELF-COLLECTED DATA RECOMMENDED**

MM-Fit is selected as the **primary public training-data source** —
legally clear (CC BY 4.0, directly confirmed), genuinely squat-relevant
(639 real reps across all 21 sessions, not a handful of static images),
technically accessible without authentication (verified by actual
download and HTTP HEAD checks, not assumed), and keypoint-compatible via
a standard, defensible mapping. Its real, disclosed weakness — single-lab
diversity — is why self-collected data is recommended as a supplement,
not why MM-Fit is rejected. `docs/SELF_COLLECTION_PROTOCOL.md` defines a
concrete, realistic protocol for that supplement; no collection has
started.
