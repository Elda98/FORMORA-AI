# FORMORA AI — Capstone Rubric Mapping

Status: Phase 3 complete (pose inference + video tracking + squat
geometry/movement analytics/rep counting + form metrics/scoring/feedback),
plus its corrective pass. Phase 4A (dataset audit + pretrained-baseline
evaluation) complete. Phase 4A.5 (final custom-training dataset decision)
complete — training dataset ready for Phase 4B. This document defines HOW
each deliverable will be satisfied and what evidence proves it. See status
notes inline and the summary table at the end for current per-deliverable
progress — most work is still ahead. Last updated: 2026-08-20

Rubric total: 100 points across 6 categories.

---

## 1. Core Vision Tasks & Inference — 25 points

**Status: substantially satisfied (Phase 1).** Real `yolo26n-pose` inference
verified on 4 real images + 2 real videos (1,579 + 576 frames), CPU-only,
with captured timing and honest failure-mode notes. See
`docs/PHASE_01_RESULTS.md` and `evidence/phase_01_pose/`.

**Requirement:** Real Ultralytics inference; at least one task beyond plain
object detection.

**FORMORA implementation:** YOLO Pose (17-keypoint COCO human pose
estimation) run on real video frames via `cv_engine/formora_cv/inference/`.
Pose estimation is inherently beyond plain object detection (it localizes a
person AND estimates a full keypoint skeleton).

**Exact API/function:** `cv_engine.formora_cv.inference.pose_predictor` (name
to be finalized at implementation) wrapping `YOLO(<pose-weights>).predict()`
/ `.track()`.

**Evidence:** `notebooks/01_pose_inference.ipynb` executed with real images/
frames, rendered keypoint-overlay outputs, captured terminal/log output of
inference calls (class, confidence, keypoint coordinates).

**Expected artifact:** `evidence/phase_01_pose/` — rendered pose images,
notebook HTML/PDF export or committed executed `.ipynb`, raw inference logs.

**Acceptance criteria:** Model loads real Ultralytics YOLO Pose weights,
runs on real (non-synthetic) images/frames, produces keypoints with
confidence scores, and the visualized skeleton overlay is visibly correct on
at least several real human images.

---

## 2. Real-World Solution & Video Analytics — 25 points

**Status: substantially strengthened (Phase 2 + Phase 3) — still not
formally claimed complete (not 25/25).** Real video processing +
Ultralytics ByteTrack tracking (Phase 1), real squat movement analytics
(Phase 2: geometry signals, calibrated state machine, repetition counter —
100% exact-match rep-count accuracy on a 2-video set), and now real
form-quality analytics on top of that (Phase 3: calibrated depth/knee-
alignment/torso-control/symmetry metrics, a transparent weighted Form
Score, and prioritized feedback — see `docs/PHASE_03_RESULTS.md` §7-8 for
real session results and an 8-rep ground-truth comparison). **What's still
open before calling this deliverable fully complete:** evaluation breadth
remains the central gap and is now better quantified, not just flagged —
of the 6 videos Phase 3 attempted, only 2 produced counted reps at all (the
other 4 either failed Phase 2's rep-detection thresholds on
out-of-distribution footage, or had front-view framing too tight to
support full-body metrics — see `docs/FORM_ERROR_ANALYSIS.md`). A real,
disclosed measurement-reliability issue (symmetry values implausible on
the side/near-side camera view despite passing its data-sufficiency gate)
was found and documented rather than hidden or patched without evidence.

**Corrective pass (2026-08-20):** an independent audit found that Phase
3's calibrated thresholds had only ever been applied inside the notebook
(a local `CALIBRATED_CONFIG` object), never to the shipped
`DEFAULT_FORM_CONFIG` that the library and its tests actually run against
— meaning `analyze_session(data)` would have returned pre-calibration
placeholder behavior for any real caller. This has been fixed:
`DEFAULT_FORM_CONFIG` now holds the calibrated values directly, the
symmetry false-positive risk above is now structurally gated
`NOT_ASSESSABLE` by default, and `form_score` now requires a minimum
number of assessable components before returning a number. See
`docs/PHASE_03_RESULTS.md` §4-6 and `docs/FORM_ERROR_ANALYSIS.md` §4 for
full detail. This corrective pass did not touch Deliverables 3-5 and does
not change their status below.

**Requirement:** Real video/image-stream processing; tracking or an
Ultralytics analytics solution.

**FORMORA implementation:** Full video pipeline — OpenCV frame ingestion →
YOLO Pose per frame → Ultralytics tracker (`model.track()`, ByteTrack/BoT-
SORT) for persistent person ID → geometry/state machine → rep counting →
form scoring → annotated output video. This is the actual product: squat
form analysis from a real workout video.

**Exact API/function:** `cv_engine.formora_cv.session.analyze_video()` (name
to be finalized), which orchestrates `inference` → `tracking` →
`exercises.squat`.

**Evidence:** `notebooks/02_video_pose_tracking.ipynb` and
`notebooks/03_squat_rep_counting.ipynb` executed on real recorded squat
video; annotated output video with skeleton + rep counter + phase label
burned in or overlaid; analytics summary (rep count, timestamps, phase
durations).

**Expected artifact:** `evidence/phase_02_video/` and
`evidence/phase_03_rep_count/` — output video files (or frame samples if
video is large), rep-count logs, tracking ID continuity demonstration.

**Acceptance criteria:** System processes a real, non-trivial-length squat
video end-to-end, maintains a stable track ID on the lifter throughout,
correctly counts a verifiable number of reps (manually cross-checked against
the source video), and produces a viewable annotated output.

---

## 3. Model Evaluation — 25 points

**Status (Phase 4A, 2026-08-20): BASELINE EVALUATION EVIDENCE PRODUCED —
not claimed complete (not 25/25).** `model.val()` was run against the real,
verified, held-out COCO-Pose `val2017` split (2,346 images) using the exact
`yolo26n-pose.pt` checkpoint already deployed in the product pipeline. Real
metrics were captured under their actual Ultralytics API names (never
invented) — see `docs/PHASE_04A_RESULTS.md` for the exact numbers and
`evidence/phase_04_model/` for raw output. Real failure examples were
inspected (detection-count mismatches on a 200-image sample, visualized).
**What's still open:** this evaluates general human-pose accuracy, not
squat-specific accuracy — a squat-specific held-out evaluation (once
Exercise-Pose/SquatDetect become accessible, `docs/DATASET_AUDIT.md` §8) is
needed before this deliverable is complete, and confidence/IoU thresholds
for the product's live inference path remain carried forward from Phase 1,
not newly tuned/justified this phase (`docs/MODEL_EVALUATION_PLAN.md` §4).

**Requirement:** Real model validation; concrete evaluation metrics; error
analysis; confidence/IoU threshold reasoning.

**FORMORA implementation:** `model.val()` run against a held-out validation
set (either COCO-Pose validation subset for baseline pose accuracy, and/or
our own annotated squat validation split after custom training). Metrics
captured: mAP50, mAP50-95 (pose), precision/recall, per-keypoint OKS where
available. Confidence and IoU thresholds chosen deliberately and justified
against precision/recall tradeoffs observed in validation, not left at
library defaults without comment. Error analysis reviews false
negatives/positives and failure frames (occlusion, unusual angles, motion
blur).

**Exact API/function:** `model.val(data='coco-pose.yaml', split='val', device='cpu')`
invoked from `notebooks/07_model_baseline_evaluation.ipynb` (renumbered
from the originally planned `06_model_evaluation.ipynb` — notebook 05 was
already used for Phase 3's form analysis, and notebook 06 for Phase 4A's
dataset audit); results parsed and plotted with Matplotlib.

**Evidence:** Real, executed `model.val()` output — see
`evidence/phase_04_model/baseline_metrics.json`/`.csv`, real failure
examples in `baseline_detection_count_mismatch_sample.csv` and
`baseline_failure_examples.jpg`, reproducibility manifest in
`experiment_manifest.json`.

**Expected artifact:** `evidence/phase_04_model/` (superseding the
originally planned `evidence/phase_06_evaluation/` path — see
`docs/EVIDENCE_MATRIX.md`) — metrics JSON/CSV, plots (PNG/JPG), the
executed notebook, a written analysis section (`docs/PHASE_04A_RESULTS.md`).

**Acceptance criteria status:** Metrics are real numbers from an actual
`model.val()` run — **met**. Failure examples shown and explained — **met**
(real detection-count-mismatch sample, not manufactured). Confidence/IoU
operating point justified with a tradeoff rationale — **not yet met**:
`docs/MODEL_EVALUATION_PLAN.md` §4 documents candidate values and why they
aren't finalized, which is short of a validated justification; this
requires a squat-specific validation set that doesn't exist yet.

---

## 4. Custom Data & Training — 15 points

**Status (Phase 4B, 2026-08-20): NOT COMPLETE.** No training points
claimed. `models/trained/` remains empty; no `best.pt`/`last.pt` exists.

**What IS real and complete:** the full MM-Fit dataset pipeline —
download-avoidance via targeted `ffmpeg` remote seeking, BODY-18→COCO-17
keypoint mapping (tested, verified bijective), bounding-box derivation
(tested), a real session-level train/val/test split (15/3/3 sessions),
1,265 real extracted+labeled images, a passing validation gate (0
critical issues), and passing visual QA. Dataset status: **READY FOR
TRAINING** — see `docs/PHASE_04B_DATASET_RESULTS.md`.

**What is NOT complete:** the `MMFIT_CUSTOM_V1` training run was started
against this real dataset (correct config, correct checkpoint, dataset
loaded correctly, losses decreasing normally) but was intentionally
halted at epoch 1 of 40 — before any checkpoint was saved — to prioritize
a complete, runnable, demonstrable submission within a compressed
deadline. **No custom-trained model exists.** No training metrics exist
for it. See `docs/PHASE_04B_TRAINING_RESULTS.md` for the full, honest
account of exactly what happened and why.

Roboflow access was conclusively re-confirmed blocked this phase (an
official 401 from Roboflow's own data-export API —
`docs/CUSTOM_DATASET_DECISION.md` §1); MM-Fit was verified and selected
as the working alternative instead.

**Requirement:** Real custom training on a real dataset; training
configuration and analysis.

**FORMORA implementation:** Fine-tune/train a YOLO Pose model on a real,
license-verified dataset relevant to squat/exercise pose (see
`docs/DATASET_AUDIT.md` for the re-verified candidates and selection
rationale, superseding `docs/DATASET_RESEARCH.md`'s Phase 0 findings where
they conflict). Training run with a documented configuration (epochs, image
size, batch size, optimizer, augmentation) appropriate to available
CPU-only hardware (see `docs/PROJECT_BLUEPRINT.md` §Environment for the
no-GPU constraint and its effect on scope: fewer epochs / smaller subset /
transfer learning from pretrained COCO-Pose weights rather than training
from scratch). Full planned configuration: `docs/CUSTOM_TRAINING_PLAN.md`.

**Exact API/function (planned, not yet invoked):** `model.train(data=..., epochs=..., imgsz=..., ...)`
— to be invoked from a future `notebooks/08_custom_training.ipynb` and/or
`scripts/train.py` (renumbered from the originally planned
`05_custom_training.ipynb`, which conflicts with Phase 3's form-analysis
notebook).

**Evidence (planned, not yet produced):** Training logs (loss curves,
per-epoch metrics), `results.png`/`results.csv` from Ultralytics, the
resulting `best.pt` weights (stored locally, not committed to Git — see
`.gitignore`), and a short written analysis of what the training run shows
(convergence behavior, over/under-fitting signs, comparison to the
pretrained baseline established in `docs/PHASE_04A_RESULTS.md`).

**Expected artifact:** `evidence/phase_04_model/` (same evidence root as
Deliverable 3's baseline, so the two remain directly comparable; supersedes
the originally planned `evidence/phase_05_training/` path).

**Acceptance criteria:** Not evaluated — no training has occurred to
evaluate against. Will require: a real training job executed to completion
(or deliberately early-stopped with justification) on real labeled data
with a verified license; resulting metrics compared, honestly, against the
pretrained baseline this phase established.

---

## 5. Deployment & Export — 5 points

**Status (emergency submission pivot, 2026-08-20): Substantially
satisfied for the local-deployment portion.** Native Ultralytics
inference (the pretrained `yolo26n-pose` checkpoint — no custom model
exists, see Deliverable 4) is served through a real, working FastAPI
backend (`backend/app/main.py`), with a real, working static frontend
(`frontend/public/index.html`) that uploads a video and renders the
actual pipeline output. **Verified this session, not just built:**
`GET /health` returned `{"status":"ok",...}` (`evidence/phase_05_deployment/health_response.json`);
`POST /analyze` on a real sample video
(`squat_kettlebell_goblet.webm`) returned a real, correct result in 56s
(2 reps, Form Score 88.5, torso_control flagged NEEDS_ATTENTION, symmetry
correctly NOT_ASSESSABLE — matching Phase 3's known-correct output
exactly) — full response captured in
`evidence/phase_05_deployment/sample_analyze_response.json`. ONNX export
was **not attempted** this phase (explicitly deprioritized under the
submission deadline — no custom model exists yet to export, and native
PyTorch serving already satisfies the deployment requirement).

**Requirement:** Deployment/export.

**FORMORA implementation:** Native Ultralytics inference served through
the FastAPI backend as a working local deployment. ONNX export deferred
(not attempted).

**Exact API/function:** `GET /health`, `POST /analyze` (multipart video
upload) — `backend/app/main.py`, wrapping `cv_engine.formora_cv.session.run_squat_session`
and `cv_engine.formora_cv.form.analyzer.analyze_session` directly
(`backend/app/core/pipeline.py`) — no new CV logic, a thin real HTTP layer
over the already-verified pipeline.

**Evidence:** `evidence/phase_05_deployment/health_response.json`,
`evidence/phase_05_deployment/sample_analyze_response.json` — real,
captured HTTP responses from an actually-running server, not
hand-written.

**Expected artifact:** `evidence/phase_05_deployment/` — request/response
logs (present). No `.onnx` export (not attempted, disclosed above).

**Acceptance criteria:** A model is demonstrably callable through a real
deployment path (API), with evidence it was actually invoked and returned
real results — **met**, for the pretrained model. Not met for a
custom-trained model, since none exists.

---

## 6. Documentation & Evidence — 5 points

**Requirement:** Executed notebooks/logs with real captured outputs;
professional README; professional GitHub structure and commit history.

**FORMORA implementation:** This entire `docs/` suite (blueprint,
architecture, dataset/media research, UI/UX direction, development plan,
decisions log, evidence matrix), a professional `README.md`, meaningful
commit history (no dozens of noise commits), and the `evidence/` folder
structure populated as each phase completes.

**Evidence:** The documentation itself, plus `git log` showing a coherent,
professional history.

**Expected artifact:** All `docs/*.md` files, `README.md`, `evidence/`
contents.

**Acceptance criteria:** A reviewer unfamiliar with the project can read
`README.md` + `docs/` and understand what was built, why, how it was
evaluated, and where the proof is — without needing to trust unverified
claims.

---

## Summary Table

| # | Deliverable | Points | Status (after Phase 4B / emergency submission) |
|---|---|---|---|
| 1 | Core Vision Tasks & Inference | 25 | **Substantially satisfied** — real pose inference proven, evidenced |
| 2 | Real-World Solution & Video Analytics | 25 | **Substantially strengthened** — real video+tracking+movement analytics+rep counting+form scoring proven (100% exact-match rep counting; 8-rep ground-truth form comparison, see caveat in `docs/PHASE_03_RESULTS.md` §8); evaluation breadth (2 of 6 attempted videos usable) is a documented, quantified limitation; the calibrated thresholds now ship as the library's actual default (`DEFAULT_FORM_CONFIG`), not just a notebook artifact — see corrective-pass note above |
| 3 | Model Evaluation | 25 | **Baseline evaluation evidence produced** — real `model.val()` run on real, verified, held-out COCO-Pose val2017 (2,346 images), real metrics captured under actual API names, real failure examples inspected; not yet squat-specific, not yet a justified confidence/IoU operating point — see `docs/PHASE_04A_RESULTS.md` |
| 4 | Custom Data & Training | 15 | **NOT COMPLETE.** Real, validated, QA'd MM-Fit dataset (1,265 images, 0 critical issues) — READY FOR TRAINING; `MMFIT_CUSTOM_V1` training started but halted at epoch 1/40 (no checkpoint) to prioritize submission readiness — see `docs/PHASE_04B_TRAINING_RESULTS.md` |
| 5 | Deployment & Export | 5 | **Substantially satisfied (local).** Real FastAPI backend + real frontend, verified end-to-end this session (`GET /health`, `POST /analyze` on a real video, real correct output) — serves the pretrained model only, no custom model to deploy yet; ONNX export not attempted |
| 6 | Documentation & Evidence | 5 | In progress — Phase 0, 1, 2, 3 docs and evidence complete; corrective-pass audit findings reconciled |
