# FORMORA AI — Decisions Log

A running log of non-obvious technical/product decisions and their
rationale, in chronological order. Append-only; do not rewrite past
entries — add a new entry if a decision changes.

---

## 2026-08-19 — D001: CPU-only training scope

**Decision:** All model training and inference will target CPU execution.
No GPU-dependent code paths will be assumed available.

**Why:** Environment audit confirmed only an integrated Intel Iris Xe GPU is
present — no NVIDIA GPU, no CUDA toolkit, no `nvidia-smi`. PyTorch installed
is the `+cpu` build. This is a hardware fact, not a preference.

**Consequence:** Custom training (Phase 5) will use transfer learning from
pretrained COCO-Pose weights rather than training from scratch, with a
deliberately scoped epoch count/dataset size/image size to keep CPU training
time reasonable. This constraint will be stated explicitly in the training
notebook's analysis section, not hidden.

---

## 2026-08-19 — D002: Python 3.14.4 accepted as the project's Python version

**Decision:** Use the already-installed Python 3.14.4 rather than
downgrading to an older, more "battle-tested" version.

**Why:** Verified directly (not assumed) that both `torch` (CPU build) and
`ultralytics` resolve and install cleanly under 3.14.4 via `pip download`
against PyPI. No compatibility blocker was found. Downgrading would add
environment-management overhead (installing/managing a second Python
version) without a demonstrated need.

**Consequence:** If a future dependency lacks a 3.14-compatible wheel, this
will be diagnosed and reported at that point, and this decision revisited —
not pre-emptively worked around now.

---

## 2026-08-19 — D003: Git identity will be set locally (repo-scoped), not globally

**Decision:** Configure `user.name`/`user.email` for this repository only.

**Why:** `git config --global user.name`/`user.email` are unset on this
machine. Setting them globally would change behavior for other repositories
on this machine, which was not requested. A repo-local config avoids that
side effect.

**Consequence:** Every clone of this repo (or a fresh machine) will need
local git identity configured before committing — this is normal and will
be noted in `README.md` setup instructions.

---

## 2026-08-19 — D004: SQLite over PostgreSQL for MVP persistence

**Decision:** If/when session persistence is needed, use SQLite. Do not
introduce PostgreSQL or other external database infrastructure for the MVP.

**Why:** Directed by project requirements to avoid unnecessary
infrastructure; MVP scope (single-user, local video analysis sessions) does
not need a networked database.

**Consequence:** Revisit only if a genuine multi-user/concurrent-write
requirement emerges post-MVP.

---

## 2026-08-19 — D005: Squat-only MVP; exercise architecture kept extensible but unused beyond Squat

**Decision:** Implement only Squat under `cv_engine/formora_cv/exercises/`.
Do not build Push-up or any other exercise now.

**Why:** Explicit project scope. Building a second exercise before the
first is proven end-to-end (inference → tracking → geometry → state machine
→ scoring → evaluation → training) would dilute effort across an unverified
pipeline.

**Consequence:** The `exercises/<name>/` package boundary exists specifically
so a second exercise is an additive change later, not a refactor.

---

## 2026-08-19 — D006: Python virtual environment on D:, never install into the global/system Python

**Decision:** Created `.venv` inside `D:\FORMORA AI` for all project Python
dependencies. All `pip install` commands for this project target that venv.

**Why:** Attempting to `pip install ultralytics pandas matplotlib` into the
global Python (installed on `C:`) failed with `OSError: [Errno 28] No space
left on device` — `C:` was reported at 0 bytes free (120GB/120GB used).
Confirmed with the user before acting (see conversation) rather than
deleting anything on `C:` to free space. A venv on `D:` (541GB free)
sidesteps the problem entirely without touching the user's system drive.

**Consequence:** Ultralytics' own settings (`weights_dir`, `datasets_dir`,
`runs_dir`, normally under the user's `AppData` on `C:`) were also
explicitly redirected to `D:\FORMORA AI\...` paths to prevent the same
failure recurring the first time a model/dataset download is triggered. Its
tiny `settings.json` itself still lives under `C:\Users\...\AppData\Roaming`
(a few bytes — the only thing that still touches `C:`, and unavoidable
since Ultralytics hard-codes that location for the settings file itself).

---

## 2026-08-19 — D007: yolo26n-pose as the Phase 1 baseline pose model

**Decision:** Use Ultralytics' official pretrained `yolo26n-pose.pt` as the
pose model for Phase 1 (and as the transfer-learning base for later custom
training), rather than an older generation (e.g. YOLOv8-pose, YOLO11-pose)
or a larger size variant.

**Why:** Inspecting the installed Ultralytics version (8.4.122) showed
YOLO26 is the newest bundled model generation (`ultralytics/cfg/models/26/`).
Its `n` (nano) scale is the smallest official pose variant (~3.68M
parameters as loaded, 10.7 GFLOPs at config), appropriate for the CPU-only
constraint (D001). Keypoint layout is COCO-17 `[17, 3]` (x, y, visibility),
verified directly against the `kpt_names` block of the Ultralytics-bundled
`coco-pose.yaml` rather than assumed from memory.

**Consequence:** If Phase 1/2 CPU performance or accuracy proves
insufficient, the next size up (`yolo26s-pose`) is a documented, easy
substitution — the model is fully config-driven via `PoseConfig.model_path`
(`cv_engine/formora_cv/config/settings.py`), not hard-coded elsewhere.

---

## 2026-08-19 — D008: ByteTrack (not BoT-SORT) for video tracking, `largest_bbox` for primary-person selection

**Decision:** Use Ultralytics' bundled `bytetrack.yaml` tracker config for
video tracking, called via `model.track(..., persist=True)` once per
OpenCV-read frame. For selecting which detected person is the "primary"
subject when multiple people appear in frame, default to
`largest_bbox` (the person with the largest bounding-box area).

**Why (tracker):** ByteTrack is motion-only (IoU + Kalman-filter based) and
does not load/run an appearance re-identification model, making it
noticeably cheaper on CPU than BoT-SORT (which can optionally use a ReID
model). For a single-user home-workout use case this tradeoff is
appropriate — global appearance re-identification across long occlusions
isn't a core requirement yet.

**Why (primary-person selection):** FORMORA's MVP analyzes one user
filming themselves; that person is expected to be the largest, closest-to-
camera subject in frame, which is a more robust heuristic than raw
detection confidence (confidence can be high for a small, clear background
person too). Configurable to `highest_confidence` via `PoseConfig` if this
assumption doesn't hold for a given setup — see
`cv_engine/formora_cv/inference/keypoints.py::select_primary_person`.

**Consequence (observed, Phase 1):** On the primary Phase 1 test video
(`squat_demo_proper_form.webm`), ByteTrack assigned 9 different track IDs
to the primary subject over 1,579 processed frames (254 of which had zero
detections — the clip's framing is inconsistent, often cropping to
feet/legs only). On a cleaner clip (`squat_kettlebell_goblet.webm`, 576
frames), tracking was perfectly stable (1 track ID for the entire clip).
This is documented honestly in `docs/PHASE_01_RESULTS.md` rather than
hidden — real tracking quality depends heavily on framing/occlusion, and
this is useful signal for selecting/recording better evaluation footage in
later phases.

---

## Deferred decisions (explicitly NOT made yet)

These are intentionally left open until the relevant phase, and must not be
treated as decided:

- **Final squat state-machine angle thresholds** — deferred to Phase 3,
  pending calibration against real recorded footage (see
  `docs/PROJECT_BLUEPRINT.md` §5.3).
- **Final training dataset selection** — candidates listed in
  `docs/DATASET_RESEARCH.md`, but final choice deferred until licenses/
  formats are manually verified on the live source pages (several
  candidates are flagged unverified).
- **UI accent color and exact typography** — deferred to frontend
  implementation (Phase 9); `docs/UI_UX_DIRECTION.md` sets direction only.
- **ONNX export as a hard requirement vs. best-effort** — deployment
  deliverable is only 5 points; native PyTorch/FastAPI serving is the
  primary target, ONNX is attempted but not guaranteed if it proves time-
  costly relative to its point value.
