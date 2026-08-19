# FORMORA AI — System Architecture

Status: Phase 2 complete. `cv_engine/formora_cv/inference/`, `tracking/`,
`geometry/`, and `exercises/squat/` (§3.1-3.4 below) are all implemented,
tested, and verified against real data — see `docs/PHASE_01_RESULTS.md` and
`docs/PHASE_02_RESULTS.md`. One addition beyond the original design:
`tracking/primary_track.py` (`PrimaryTrackSelector`) adds cross-frame
person-identity continuity on top of §3.2's per-frame tracking, added in
Phase 2 — see `docs/DECISIONS.md` D013. `session/`, `backend/`, and
`frontend/` remain unimplemented as originally designed below.
Last updated: 2026-08-19 (Phase 2)

## 1. Purpose

This document defines the technical architecture of FORMORA AI: an AI-powered
squat form analysis system built on Ultralytics YOLO Pose. It establishes
module boundaries before any implementation begins, so that CV logic, product
logic, and delivery (API/UI) never become entangled.

## 2. Conceptual Pipeline

```
USER VIDEO / CAMERA
       │
       ▼
VIDEO INPUT            (file upload or camera stream ingestion)
       │
       ▼
OPENCV FRAME PROCESSING (decode, resize, color convert, frame iteration)
       │
       ▼
YOLO POSE INFERENCE     (Ultralytics YOLO Pose model, per-frame keypoints)
       │
       ▼
KEYPOINTS               (17 COCO keypoints + confidence, per person, per frame)
       │
       ▼
TRACKING                (Ultralytics built-in tracker: ByteTrack/BoT-SORT — persistent person ID across frames)
       │
       ▼
MOVEMENT ENGINE          (smoothing/filtering of keypoint trajectories over time)
       │
       ▼
JOINT ANGLES             (geometry layer: knee, hip, torso angles per frame)
       │
       ▼
SQUAT STATE DETECTION    (finite state machine: STANDING → DESCENDING → BOTTOM → ASCENDING → STANDING)
       │
       ▼
REP COUNTER              (counts full state-machine cycles)
       │
       ▼
FORM ANALYZER            (rule evaluation against measured signals: depth, symmetry, torso lean, etc.)
       │
       ▼
FORM SCORE                (aggregation of rule evaluations into a 0–100 score per rep and per session)
       │
       ▼
SESSION ENGINE            (aggregates reps, scores, feedback into a session summary)
       │
       ▼
API                        (FastAPI: exposes session analysis as HTTP endpoints)
       │
       ▼
FORMORA UI                 (Next.js: uploads video, displays skeleton overlay, score, feedback)
```

## 3. Module Boundaries

Each stage above maps to an isolated, independently testable module. No stage
reaches into another stage's internals — they communicate through typed data
objects (Python dataclasses / Pydantic models), not shared mutable state.

### 3.1 `cv_engine/formora_cv/inference/`
**Responsibility:** Run Ultralytics YOLO Pose on a frame or batch of frames.
Returns raw keypoints + bounding boxes + confidences. Knows nothing about
squats, reps, or scoring.

**Depends on:** Ultralytics, PyTorch, OpenCV.
**Used by:** tracking, movement engine.

### 3.2 `cv_engine/formora_cv/tracking/`
**Responsibility:** Assign persistent track IDs to detected people across
frames using Ultralytics' built-in tracker integration (`model.track()`).
Ensures the system follows one specific person through a video even if
multiple people are visible. **Phase 2 addition:** `primary_track.py`
(`PrimaryTrackSelector`) adds cross-frame continuity on top of this —
Phase 1's `select_primary_person` re-selects independently every frame,
which `PrimaryTrackSelector` wraps to prefer the previously-established
person and avoid silently switching identity mid-video (see
`docs/DECISIONS.md` D013).

**Depends on:** inference output.
**Used by:** movement engine (`exercises/squat/`).

### 3.3 `cv_engine/formora_cv/geometry/` — **implemented, Phase 2**
**Responsibility:** Converts keypoint coordinates into joint angles (knee,
hip, torso), a normalized depth signal, and temporal smoothing. Angle math
(`angles.py`) is pure point/vector geometry with no keypoint concepts;
everything above it (`landmarks.py`, `normalization.py`, `squat_geometry.py`)
is squat-specific by design (contrary to the original "no knowledge of
squats" framing below this line) since Phase 2 found no benefit in
deferring that coupling — see `docs/PHASE_02_RESULTS.md` §1 for what was
actually built.

**Depends on:** NumPy is not used at all (kept to the standard library —
`math` — since the vector math needed turned out simple enough not to
justify the dependency); `inference.keypoints.Keypoint` (the raw keypoint
type) and `config.squat_config.SquatConfig`.
**Used by:** `exercises/squat/`.

### 3.4 `cv_engine/formora_cv/exercises/squat/` — **partially implemented, Phase 2**
**Responsibility:** Exercise-specific logic, isolated so other exercises
(push-up, later) can be added as sibling packages without touching this one.

Subcomponents:
- `state_machine.py` **(implemented)** — STANDING/DESCENDING/BOTTOM/ASCENDING/
  UNKNOWN state transitions driven by geometry signals, with hysteresis and
  temporal-continuity handling. See `docs/PHASE_02_RESULTS.md` §5 and
  `docs/SQUAT_CALIBRATION.md` for threshold calibration.
- `rep_counter.py` **(implemented)** — counts completed state-machine
  cycles (STANDING→...→STANDING only), producing structured, purely
  technical `RepRecord` metadata per rep — no form judgment.
- `overlay.py` **(implemented)** — developer/evaluation debug overlay
  (state/rep/angle text), not part of the original design, added in Phase 2
  for notebook 04's annotated output video.
- `rules.py`, `scoring.py`, `feedback.py` **(not yet built — future
  Form Analyzer phase)** — declarative measurable rules evaluated per rep,
  a deterministic numeric form score, and plain-language non-medical
  feedback strings, respectively. Deliberately out of scope through Phase 2
  (see `docs/PHASE_02_RESULTS.md` §14 and `docs/DECISIONS.md` D014) —
  `RepRecord`'s existing technical fields are this future phase's input
  contract.

**Depends on:** geometry, tracking output (`PrimaryTrackSelector`).
**Used by:** session engine (not yet built).

### 3.5 `cv_engine/formora_cv/session/`
**Responsibility:** Orchestrates a full video/stream through inference →
tracking → geometry → exercise logic, and aggregates results into a
`SessionResult` (rep count, per-rep scores, overall score, feedback list,
annotated output video path). This is the single entry point the API calls.

**Depends on:** all of the above.
**Used by:** backend API.

### 3.6 `cv_engine/formora_cv/config/`
**Responsibility:** Centralized, versioned configuration — model paths,
confidence/IoU thresholds, angle thresholds, scoring weights. No thresholds
are hard-coded inside logic modules; they are loaded from here so they can be
calibrated and documented in one place (see DECISIONS.md for threshold
rationale as it is established).

### 3.7 `backend/app/`
**Responsibility:** FastAPI HTTP layer. Accepts video uploads, invokes
`cv_engine`'s session engine, returns structured JSON + references to output
artifacts (annotated video, plots). Contains no CV logic itself — it is a
thin delivery layer over `cv_engine`.

- `api/` — route handlers (e.g. `POST /sessions`, `GET /sessions/{id}`).
- `schemas/` — Pydantic request/response models.
- `core/` — settings, startup config, shared FastAPI wiring.

### 3.8 `frontend/`
**Responsibility:** Next.js product UI. Not implemented in Phase 0. Consumes
the backend API only — no direct CV logic, no direct model calls.

### 3.9 `notebooks/`
**Responsibility:** Executed, evidence-producing notebooks that exercise
`cv_engine` modules for capstone deliverables (inference, tracking, rep
counting, form analysis, training, evaluation, deployment validation). Import
from `cv_engine` rather than duplicating logic — notebooks are evidence and
exploration, not a second implementation.

### 3.10 `scripts/`
**Responsibility:** Standalone CLI scripts for repeatable operational tasks
(e.g. running training, exporting a model, batch-processing evaluation
videos) that wrap `cv_engine` functionality for use outside notebooks/API.

### 3.11 `models/`
**Responsibility:** Local storage for model weights. `pretrained/` (stock
Ultralytics weights), `trained/` (our fine-tuned weights), `exports/` (ONNX
etc.). Large binaries — excluded from Git; tracked by documentation instead.

### 3.12 `data/` and `datasets/`
**Responsibility:** `data/` holds our own video assets (raw/processed/demo/
evaluation) per docs/MEDIA_RESEARCH.md. `datasets/` holds any downloaded
third-party training datasets per docs/DATASET_RESEARCH.md. Both excluded
from Git; documented instead.

### 3.13 `evidence/`
**Responsibility:** Captured proof that each phase actually ran (logs,
output videos, screenshots, metrics, plots). One subfolder per capstone
phase. See docs/EVIDENCE_MATRIX.md.

## 4. Data Contracts (high-level)

These are the typed objects that cross module boundaries. Exact field
definitions will be finalized as Pydantic/dataclass models when each module
is implemented — listed here to fix the architecture, not the final schema.

- `FrameKeypoints`: frame index, timestamp, person track ID, 17 (x, y, conf)
  keypoints, bounding box.
- `JointAngles`: derived per-frame angles (left/right knee, left/right hip,
  torso lean) computed from `FrameKeypoints`.
- `SquatPhase`: enum {STANDING, DESCENDING, BOTTOM, ASCENDING}.
- `RepResult`: rep index, start/end frame, min depth reached, per-rule pass/
  fail, rep score.
- `SessionResult`: list of `RepResult`, total rep count, overall form score,
  aggregated feedback, path to annotated output video.

## 5. Threshold & Calibration Strategy

Angle/depth thresholds (e.g. "what knee angle counts as BOTTOM") are NOT
hard-coded as magic numbers inside state-machine or rule logic. They live in
`cv_engine/formora_cv/config/` as named, documented constants with a
provenance note (literature-derived default vs. empirically calibrated
against our own recorded/evaluation footage). Calibration work happens
against real recorded video in later phases, not guessed in Phase 0 — see
docs/DEVELOPMENT_PLAN.md for when this happens.

## 6. Explicit Non-Goals (Phase 0)

- No frontend implementation.
- No model training.
- No hard-coded final thresholds.
- No fabricated/simulated outputs anywhere in the codebase.
- No multi-exercise support yet (architecture allows it via
  `exercises/<name>/` siblings, but only `squat/` is built now).

## 7. Why This Structure

- `cv_engine` is a standalone, importable Python package — it can be unit
  tested, used from notebooks, and called from the API without duplication.
- Splitting `geometry` from `exercises/squat` means the angle math is reused
  if/when push-up or other exercises are added — only state machine/rules/
  scoring need to be new.
- `backend` stays a thin layer so CV correctness can be verified independent
  of any web framework concerns.
- Evidence and documentation are first-class folders, not an afterthought,
  because the capstone rubric requires proof, not claims.
