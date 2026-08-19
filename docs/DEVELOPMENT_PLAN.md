# FORMORA AI — Development Plan

Status: Planning document. Only Phase 0 has begun.
Last updated: 2026-08-19

## Guiding rule

No phase begins until the previous phase's acceptance criteria (defined per-
phase below, and consolidated for Phase 0 at the end of this document) are
actually met and evidenced — not assumed complete.

## Phase 0 — Foundation (current)

**Goal:** Environment verified, architecture defined, documentation written,
repository structured, Git initialized. No application code.

**Acceptance criteria:**
- Environment audit completed and reported with real observed values.
- Repository skeleton exists with documented folder purposes.
- All Phase 0 docs (`PROJECT_BLUEPRINT`, `CAPSTONE_MAPPING`, `ARCHITECTURE`,
  `DATASET_RESEARCH`, `MEDIA_RESEARCH`, `UI_UX_DIRECTION`, `DEVELOPMENT_PLAN`,
  `DECISIONS`, `EVIDENCE_MATRIX`) exist and are internally consistent.
- `.gitignore` and `.env.example` exist and are correct.
- Git initialized with a local (repo-scoped) identity and one meaningful
  first commit.
- No fabricated metrics, results, or placeholder ML outputs exist anywhere
  in the repo.

## Phase 1 — CV Core: Pose Inference

**Goal:** Prove real Ultralytics YOLO Pose inference works in this
environment, on real images/video frames.

**Planned work:**
- Add `ultralytics`, `pandas`, `matplotlib` to a tracked `requirements.txt`
  and install them.
- Build `cv_engine/formora_cv/inference/` — a thin, tested wrapper around
  `YOLO(...).predict()`.
- Acquire at least a handful of real test images (self-provided or from a
  permissively licensed source, per `docs/MEDIA_RESEARCH.md`).
- Execute `notebooks/01_pose_inference.ipynb`: run inference, render
  keypoint overlays, capture real logs.

**Acceptance criteria:** Real pretrained COCO-Pose YOLO Pose weights load
and run in this environment; keypoint overlays are visibly correct on real
human images; evidence captured in `evidence/phase_01_pose/`.

## Phase 2 — Video Pipeline & Tracking

**Goal:** Process a real video end-to-end through OpenCV + YOLO Pose +
Ultralytics tracking.

**Planned work:**
- Build `cv_engine/formora_cv/tracking/` wrapping `model.track()`.
- Build the OpenCV video ingestion loop (frame-by-frame reading, output
  video writing with overlay).
- Acquire real squat video footage per `docs/MEDIA_RESEARCH.md`.
- Execute `notebooks/02_video_pose_tracking.ipynb`.

**Acceptance criteria:** A real squat video is processed frame-by-frame,
person track ID stays stable, an annotated output video is produced;
evidence in `evidence/phase_02_video/`.

## Phase 3 — Squat Geometry, State Machine & Rep Counting

**Goal:** Turn keypoints into joint angles, detect squat phases, count reps.

**Planned work:**
- Build `cv_engine/formora_cv/geometry/`.
- Build `cv_engine/formora_cv/exercises/squat/state_machine.py` and
  `rep_counter.py`.
- Calibrate initial thresholds against real recorded footage (see
  `docs/PROJECT_BLUEPRINT.md` §5.3).
- Execute `notebooks/03_squat_rep_counting.ipynb`, manually verify counted
  reps against the source video.

**Acceptance criteria:** Rep count matches manual count on at least several
real evaluation videos; evidence in `evidence/phase_03_rep_count/`.

## Phase 4 — Form Analysis & Scoring

**Goal:** Convert geometry + phase data into rule evaluations, feedback, and
a form score.

**Planned work:**
- Build `rules.py`, `scoring.py`, `feedback.py` under
  `cv_engine/formora_cv/exercises/squat/`.
- Define initial rule set (depth, symmetry, torso lean) with documented
  thresholds (recorded in `docs/DECISIONS.md` once set).
- Execute `notebooks/04_squat_form_analysis.ipynb`.

**Acceptance criteria:** Rule outputs are traceable to specific measured
angles; score is deterministic and reproducible on the same input; evidence
in `evidence/phase_04_form`.

## Phase 5 — Custom Training

**Goal:** Real fine-tuning of a YOLO Pose model on a real, license-verified
dataset.

**Planned work:**
- Finalize dataset selection from `docs/DATASET_RESEARCH.md` (verify license
  and format directly on the source page before committing).
- Configure training (`scripts/train.py` / `notebooks/05_custom_training.ipynb`)
  scoped for CPU-only hardware (see `docs/PROJECT_BLUEPRINT.md` §3.1).
- Capture logs, curves, `best.pt`.

**Acceptance criteria:** Training runs to completion (or justified early
stop); results compared honestly to the pretrained baseline; evidence in
`evidence/phase_05_training/`.

## Phase 6 — Model Evaluation

**Goal:** Real `model.val()` metrics, threshold reasoning, error analysis.

**Planned work:**
- Run `model.val()` against a held-out split.
- Plot metrics with Matplotlib.
- Review and document failure cases.
- Execute `notebooks/06_model_evaluation.ipynb`.

**Acceptance criteria:** Real metrics captured (never invented); confidence/
IoU operating point justified; at least 3 concrete failure examples
analyzed; evidence in `evidence/phase_06_evaluation/`.

## Phase 7 — Backend API

**Goal:** Expose the CV pipeline through FastAPI.

**Planned work:**
- Build `backend/app/` — upload endpoint, session result endpoint, Pydantic
  schemas wrapping `cv_engine` data contracts.
- Manual/automated API tests.

**Acceptance criteria:** A real HTTP request triggers real CV processing and
returns a real, non-fabricated result.

## Phase 8 — Deployment & Export

**Goal:** Demonstrate a working deployment path and attempt ONNX export.

**Planned work:**
- Verify the FastAPI service runs the trained model end-to-end locally.
- Attempt `model.export(format="onnx")` and validate output parity.
- Execute `notebooks/07_deployment_validation.ipynb`.

**Acceptance criteria:** Documented, evidenced working deployment; evidence
in `evidence/phase_07_deployment/`.

## Phase 9 — Frontend

**Goal:** Build the Next.js product UI per `docs/UI_UX_DIRECTION.md`, wired
to the real backend API (never mock data).

**Planned work:** Landing, dashboard, session start/upload, analysis view
with skeleton overlay, session result view — MVP page set only (see
UI_UX_DIRECTION §5 for the "stretch" pages deferred beyond MVP).

**Acceptance criteria:** UI displays real API-driven results end-to-end for
at least one real uploaded video, tested manually in-browser.

## Phase 10 — Polish, README, Final Evidence Pass

**Goal:** Finalize documentation, ensure every capstone deliverable in
`docs/CAPSTONE_MAPPING.md` has evidence, clean commit history.

**Acceptance criteria:** `docs/EVIDENCE_MATRIX.md` shows every row
satisfied with a real artifact path.

---

## Immediate next step after Phase 0 sign-off

Phase 1 begins with installing `ultralytics`, `pandas`, `matplotlib` and
running the first real pose-inference notebook. This is explicitly **not**
started as part of Phase 0.
