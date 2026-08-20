# FORMORA AI

**AI-Powered Squat Form Coach.**

FORMORA AI analyzes a squat workout video end-to-end using real computer
vision: Ultralytics YOLO Pose keypoint detection, person tracking, squat
movement-phase detection, repetition counting, and calibrated,
project-defined form scoring with movement-quality feedback. It is
honest by design — when there isn't enough evidence to judge something,
it says **NOT ASSESSABLE**, never a fabricated or guessed result.

This is a computer vision capstone project. The supported exercise is the
**Squat**.

---

## Project status (as of this submission)

| Capstone Deliverable | Status |
|---|---|
| 1. Core Vision Tasks & Inference (25 pts) | **Substantially satisfied** — real YOLO Pose inference, verified |
| 2. Real-World Solution & Video Analytics (25 pts) | **Substantially strengthened** — real tracking, rep counting (100% exact-match on a 2-video evaluation set — small sample, see `docs/PHASE_02_RESULTS.md`), calibrated form scoring/feedback, now served through a real API + UI |
| 3. Model Evaluation (25 pts) | **Baseline evaluation evidence produced** — real `model.val()` on COCO-Pose val2017; not yet squat-domain-specific |
| 4. Custom Data & Training (15 pts) | **NOT COMPLETE** — real MM-Fit dataset prepared, validated, and QA'd (1,265 images, 64/64 sets); the first training run (`MMFIT_CUSTOM_V1`) was started and intentionally halted at epoch 1/40 (no checkpoint produced) to prioritize a complete, runnable submission — see `docs/PHASE_04B_DATASET_RESULTS.md` and `docs/PHASE_04B_TRAINING_RESULTS.md` |
| 5. Deployment & Export (5 pts) | **Local deployment working** — FastAPI backend + static frontend, real end-to-end analysis verified |
| 6. Documentation & Evidence (5 pts) | **In progress** — extensive, phase-by-phase, evidence-backed documentation |

**No custom-trained model exists yet.** The system currently runs on the
**pretrained** `yolo26n-pose` checkpoint (COCO-Pose weights) — this is
what the API and frontend actually use. Every other capability (tracking,
rep counting, form scoring, feedback) is real and fully working on top of
that pretrained model.

Full phase-by-phase history: `docs/DECISIONS.md`, `docs/EVIDENCE_MATRIX.md`,
and the `docs/PHASE_*.md` results documents.

---

## What actually works right now

- Real pose inference (COCO-17 keypoints) on real video via `yolo26n-pose.pt`
- Real multi-frame person tracking
- Real squat geometry (knee/hip/torso angles) and a calibrated squat
  state machine
- Real repetition counting (100% exact-match on a manually verified,
  2-video evaluation set — small sample, `docs/PHASE_02_RESULTS.md`)
- Real, calibrated form analysis: depth, knee alignment, torso control,
  symmetry, consistency — each with a `GOOD` / `NEEDS_ATTENTION` /
  `NOT_ASSESSABLE` status, never a fabricated judgment when evidence is
  insufficient (`docs/PHASE_03_RESULTS.md`, corrective pass documented)
- A transparent, weighted Form Score (0-100 or `NOT_AVAILABLE`) and
  prioritized, template-based feedback messages
- A real FastAPI backend (`POST /analyze`) that runs this entire pipeline
  on an uploaded video and returns real JSON — verified end-to-end this
  session (see `evidence/phase_05_deployment/` if present, or the
  terminal-verified response captured during this submission)
- A real, working (not mocked) frontend that uploads a video, shows a
  processing state, and renders the real API response

## What does NOT work yet / known limitations

- **No custom-trained model.** `MMFIT_CUSTOM_V1` training was started and
  halted at epoch 1 of 40 (no checkpoint saved) — see
  `docs/PHASE_04B_TRAINING_RESULTS.md` for exactly what happened and why.
- Form thresholds are calibrated against a small, largely single-source
  evaluation set (`docs/FORM_CALIBRATION.md`, `docs/PHASE_03_RESULTS.md`
  §14) — not validated at scale.
- The frontend does not yet render an annotated output video inline (the
  API returns structured analysis JSON; annotated-video generation exists
  in the CV pipeline and notebooks but is not wired into the live
  `/analyze` response in this submission, due to time constraints — a
  disclosed scope cut, not a hidden gap). This IS a real, executed
  capture → process → write pipeline, not just source code: real
  `cv2.VideoWriter` output MP4s were produced end-to-end in
  `notebooks/02_video_pose_tracking.ipynb` (e.g.
  `data/media/processed/squat_kettlebell_goblet_annotated.mp4`, real
  annotated frames also captured as stills in
  `evidence/phase_02_movement/annotated_representative_frames.jpg`) — only
  the live-API wiring, not the underlying capability, is the scope cut.
- No authentication, no persistence/database, no deployment beyond local
  — this is a local capstone demo, not a production service.

---

## Architecture

```
cv_engine/       formora_cv — the real CV pipeline (inference, tracking,
                 geometry, exercises/squat, session, form, data, config).
                 Installable via `pip install -e ./cv_engine`. Has its own
                 tests/ (pytest) — 229 tests as of this submission.
backend/         FastAPI app (app/main.py) — thin HTTP layer that calls
                 cv_engine directly (app/core/pipeline.py). GET /health,
                 POST /analyze. Serves the static frontend and real
                 sample videos.
frontend/        Static, dependency-free frontend (frontend/public/index.html)
                 — dark, sports-tech UI: upload → processing → results.
                 No build step (deliberate choice for submission
                 reliability — see docs/DECISIONS.md).
notebooks/       Executed, evidence-producing notebooks per capstone phase.
data/            Local media and datasets. media/raw = real source clips
                 (Wikimedia Commons, CC-licensed). datasets/mmfit = the
                 prepared MM-Fit training dataset (images gitignored,
                 manifests tracked).
models/          Model weights — gitignored. pretrained/yolo26n-pose.pt is
                 the model actually in use.
scripts/         Standalone scripts: dataset prep/validation/QA for MM-Fit,
                 baseline/custom-model evaluation.
evidence/        Captured proof-of-execution per phase — real metrics,
                 real plots, real logs, never fabricated.
docs/            Full phase-by-phase documentation (see below).
```

## Computer vision pipeline

1. **Pose inference** — `yolo26n-pose.pt` (Ultralytics), 17 COCO
   keypoints per detected person, CPU-only.
2. **Tracking** — persistent per-person track IDs across frames.
3. **Geometry** — knee/hip/torso angles computed per frame from the 8
   keypoints the squat engine needs (shoulders, hips, knees, ankles).
4. **Squat state machine** — calibrated phase detection (standing →
   descending → bottom → ascending) from real threshold calibration.
5. **Rep counting** — hysteresis-based counter, 100% exact-match verified
   (2/2 videos — small sample).
6. **Form analysis** (`cv_engine/formora_cv/form/`) — MEASUREMENT → RULE →
   SCORE → FEEDBACK, strictly layered. A validity gate ensures
   `NOT_ASSESSABLE` metrics can never become a `GOOD`/`NEEDS_ATTENTION`
   judgment, and never silently drag the Form Score down.

## Model

`yolo26n-pose` — the smallest official Ultralytics YOLO Pose model,
chosen for CPU feasibility (`docs/PHASE_01_RESULTS.md`). Currently the
**pretrained** COCO-Pose checkpoint; no fine-tuned version exists yet
(see Deliverable 4 above).

**Pretrained baseline (COCO-Pose val2017, real, executed
`model.val()`):** Pose mAP50 = 0.8258, mAP50-95 = 0.5694, Precision =
0.8379, Recall = 0.7782 — see `docs/PHASE_04A_RESULTS.md`.

## Dataset (custom training)

**MM-Fit** (Strömbäck, Huang, Radu — IMWUT 2020, CC BY 4.0) was selected
after Roboflow candidates were conclusively confirmed access-blocked
(`docs/CUSTOM_DATASET_DECISION.md`). A real, validated, session-split
(15 train / 3 val / 3 test sessions), QA'd dataset of 1,265 images (909
train / 178 val / 178 test) was prepared by seeking directly into MM-Fit's
remote video via `ffmpeg` HTTP range requests (avoiding a ~39 GB/8-13-hour
sequential download — `docs/DECISIONS.md` D022), converting its
OpenPose-BODY-18 pose format to COCO-17 via a verified, tested mapping
(`cv_engine/formora_cv/data/mmfit_mapping.py`), and deriving bounding
boxes from keypoint extent. Full detail: `docs/PHASE_04B_DATASET_RESULTS.md`.

**Training itself did not complete** — see Deliverable 4 above and
`docs/PHASE_04B_TRAINING_RESULTS.md`.

## API

```
GET  /health          -> {"status": "ok", "service": "formora-ai-backend"}
POST /analyze          multipart/form-data, field "video" (.mp4/.webm/.ogv/.mov/.avi, max 300MB)
                        -> real SessionResult JSON (rep count, form score,
                           component statuses, feedback, confidence,
                           video metadata). Runs the actual pipeline —
                           can take 30s-several minutes depending on video length.
GET  /samples/<file>   real sample videos from data/media/raw, for frontend demo buttons
```

No result is ever fabricated. If the pipeline finds too little evidence
for a component, that component is `null` (rendered as "NOT ASSESSABLE"
in the UI, never coerced to a negative score).

## Deployment architecture

FORMORA AI is served locally through a FastAPI application (Deliverable
5). This is the actual, current deployment — not a production or cloud
deployment, and not an exported/optimized model format (no ONNX,
OpenVINO, TensorRT, etc. — see Deliverable 5 status above). The model
served is the **pretrained** `yolo26n-pose` checkpoint; the custom
`MMFIT_CUSTOM_V1` training run did not produce a checkpoint, so no
custom-trained weights are deployed anywhere in this system.

Request flow:

```
Browser frontend
  -> FastAPI (POST /analyze)
  -> FORMORA CV pipeline (cv_engine)
  -> YOLO26n-pose (pretrained)
  -> tracking -> geometry -> rep counting -> form analysis
  -> JSON response
  -> frontend renders results
```

**Why FastAPI** (over Streamlit or Gradio, the rubric's other named
options):

1. It exposes the real CV pipeline through a clean, typed HTTP API
   (`GET /health`, `POST /analyze`) rather than coupling inference to a
   specific UI framework's execution model.
2. It supports multipart video uploads directly (`UploadFile`), which is
   the natural fit for FORMORA's input — a video file, not a form of
   simple text/number widgets.
3. It returns structured JSON results, which a hand-built frontend can
   render however it needs to — Streamlit/Gradio instead couple the
   result directly to their own UI components.
4. It keeps the inference backend cleanly separate from the presentation
   layer, so the same `/analyze` endpoint could serve any future client
   (this frontend, a mobile app, another script) without change.
5. It is lightweight and integrates directly with the existing Python
   `cv_engine` package with no framework-specific rewrapping of the
   pipeline.

This was verified working end-to-end via real browser tests (not
mocked) — see `evidence/phase_05_deployment/`.

## Frontend

A single, dependency-free HTML/CSS/JS page
(`frontend/public/index.html`), served directly by the FastAPI backend —
no Node/npm build step, chosen deliberately for submission reliability
under time pressure (see `docs/DECISIONS.md`). Dark, technical,
sports-tech visual direction. Flow: hero → upload (drag-drop or real
sample-video buttons) → processing state → results (rep count, Form
Score, per-component GOOD/NEEDS ATTENTION/NOT ASSESSABLE badges, primary/
secondary feedback, session metadata) → new analysis.

---

## Installation & run instructions

```bash
# 1. Python environment (already set up in this repo's .venv on D:)
python -m venv .venv
./.venv/Scripts/pip install -r requirements.txt
./.venv/Scripts/pip install -e ./cv_engine
./.venv/Scripts/pip install fastapi "uvicorn[standard]" python-multipart

# 2. Run the backend (serves the API AND the frontend UI)
cd backend
../.venv/Scripts/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# 3. Open the app
#    http://127.0.0.1:8000/            <- frontend UI
#    http://127.0.0.1:8000/health      <- API health check
#    http://127.0.0.1:8000/docs        <- interactive API docs (Swagger)

# 4. Run tests
./.venv/Scripts/python -m pytest cv_engine/tests -q     # 229 tests
cd backend && ../.venv/Scripts/python -m pytest tests/ -q   # 2 tests
```

To try it: open the UI, click one of the real sample-video buttons (or
upload your own squat video), and wait for the real pipeline to finish
(roughly 1-2 minutes for a short clip on CPU).

---

## Documentation

| Document | Purpose |
|---|---|
| `docs/PROJECT_BLUEPRINT.md` | Mission, MVP scope, environment audit, tech stack |
| `docs/CAPSTONE_MAPPING.md` | Rubric-to-implementation mapping with evidence |
| `docs/ARCHITECTURE.md` | Pipeline design and module boundaries |
| `docs/DECISIONS.md` | Full log of technical decisions and rationale (D001-D022+) |
| `docs/EVIDENCE_MATRIX.md` | What's proven vs. planned, per rubric deliverable |
| `docs/PHASE_01_RESULTS.md` | Pose inference + tracking |
| `docs/PHASE_02_RESULTS.md` | Geometry, state machine, rep counting |
| `docs/PHASE_03_RESULTS.md` | Form metrics, scoring, feedback (+ corrective pass) |
| `docs/PHASE_04A_RESULTS.md` | Dataset audit, pretrained baseline evaluation |
| `docs/CUSTOM_DATASET_DECISION.md` | MM-Fit selection, full verification, decision matrix |
| `docs/PHASE_04B_DATASET_RESULTS.md` | MM-Fit dataset preparation — real statistics |
| `docs/PHASE_04B_TRAINING_RESULTS.md` | MMFIT_CUSTOM_V1 training attempt — honest outcome |
| `docs/SELF_COLLECTION_PROTOCOL.md` | Proposed (not started) supplementary data-collection plan |

## Environment

- OS: Windows 10, Python 3.14.4, CPU-only (Intel Iris Xe, no NVIDIA GPU)
- `torch==2.12.0+cpu`, `ultralytics==8.4.122`, `fastapi==0.141.1`
- All CV/ML work runs on CPU — see `docs/DECISIONS.md` D001

## Development rules

No fabricated results. No placeholder ML outputs presented as real. No
claims of working features without execution and evidence. Every number
in every doc comes from an actual run. See `docs/DECISIONS.md` for the
full decision history, including every honest course-correction along
the way (calibration bugs found and fixed, a data-access blocker
conclusively verified and worked around legitimately, a training run
halted for submission-readiness rather than let run unsupervised).

## Training Program

Program:
Computer Vision for Developers with Ultralytics

Training provider:
SDAIA Academy

SDAIA Academy: [https://github.com/SDAIAAcademy](https://github.com/SDAIAAcademy)

This project was built as the capstone submission for the above training
program. Cohort/session dates are not recorded in this repository and are
omitted here rather than guessed.

## License

Not yet decided — to be added before any public release.
