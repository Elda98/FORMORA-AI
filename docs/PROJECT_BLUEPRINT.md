# FORMORA AI — Project Blueprint

**Tagline:** Your Form. Your Progress. Your Coach.
Status: Phase 1 complete (pose inference + video tracking foundation). The
environment audit in §3 below is Phase 0 data and is now superseded in
places by `docs/PHASE_01_RESULTS.md` (e.g., the C: drive space issue and
its venv-on-D: fix, and confirmed working package versions) — kept here
unmodified as a historical record, cross-referenced rather than rewritten.
Last updated: 2026-08-19 (Phase 1).

## 1. Mission

FORMORA AI is an AI-powered exercise form analysis system. It analyzes a
user's real workout video (camera streaming is a later stretch goal) using
Ultralytics YOLO Pose keypoint detection, tracks the lifter through the
video, understands squat movement phases, counts repetitions, analyzes form
against measurable geometric signals, produces a form score, and gives
clear, non-medical movement feedback.

This is a computer vision capstone project. It must be a complete,
technically defensible CV product — not a YOLO demo, and not a UI mockup
wrapped around invented numbers.

## 2. MVP Scope

**In scope (MVP):**
- Squat (single exercise)
- Video upload (not live camera yet)
- YOLO Pose estimation
- Ultralytics tracking (persistent person ID)
- Squat phase detection (state machine)
- Rep counting
- Form analysis against measurable rules
- Form score (0–100, deterministic, explainable)
- Non-medical movement feedback
- Session summary
- Evidence capture for every phase
- Real model evaluation
- Real custom training
- Deployment (local API, optional ONNX export)

**Explicitly out of scope until MVP is stable:**
- Push-up, pull-up, or any second exercise
- Exercise history across sessions / progress charts
- Voice feedback
- LLM-generated explanations
- Live camera mode
- Multi-exercise sessions

The architecture (see `docs/ARCHITECTURE.md`) isolates exercise-specific
logic under `cv_engine/formora_cv/exercises/squat/` specifically so a second
exercise can be added later as a sibling package without refactoring the
pipeline — but no second exercise is built now.

## 3. Environment Audit (Phase 0, executed 2026-08-19)

All values below were directly observed on this machine — none are assumed.

| Component | Status | Detail |
|---|---|---|
| OS | Confirmed | Windows 10 Home, build 19045, x64 |
| Python | Confirmed | 3.14.4 (via `python`/`python3`/`py`) |
| pip | Confirmed | 26.0.1 |
| Node.js | Confirmed | v20.18.0 |
| npm | Confirmed | 10.8.2 |
| pnpm | Confirmed | 10.33.4 |
| Git | Confirmed | 2.46.2.windows.1 — **global user.name/user.email NOT set** |
| FFmpeg | Confirmed | 8.1.1 full build (Gyan.dev), NVENC/CUDA codecs compiled in (irrelevant without NVIDIA GPU, see below) |
| GPU | Confirmed | Intel(R) Iris(R) Xe Graphics (integrated) only — **no discrete/NVIDIA GPU detected** |
| NVIDIA driver / CUDA | Confirmed absent | `nvidia-smi` not found; no CUDA toolkit |
| PyTorch | Already installed | `torch==2.12.0+cpu`, `torchvision==0.27.0+cpu` (CPU-only build) |
| OpenCV | Already installed | `opencv-python-headless==4.13.0.92` |
| NumPy | Already installed | `2.4.4` |
| FastAPI / Pydantic | Already installed | `fastapi==0.136.3`, `pydantic==2.13.4` |
| Ultralytics | **Not installed** | Verified installable — PyPI has `ultralytics==8.4.122`, pure-Python wheel (`py3-none-any`), no Python-version restriction encountered when resolving for 3.14 |
| Pandas | Not installed | Needed later for analytics/eval tabulation |
| Matplotlib | Not installed | Needed later for eval plots |
| Disk space (D:) | Confirmed | 815 GB total, 541 GB available |
| RAM | Confirmed | 16,183 MB total, 6,813 MB available at time of audit |
| Internet connectivity | Confirmed | pypi.org and github.com both reachable (HTTP 200) |
| Existing project files | Confirmed | `D:\FORMORA AI` was completely empty prior to this session |

### 3.1 Critical environment implications

**No NVIDIA GPU / no CUDA.** All training and inference in this project must
run on CPU. This directly shapes the Custom Training deliverable: training
must use transfer learning from pretrained COCO-Pose weights (not from
scratch), a modest epoch count, and a reasonably sized dataset/image size —
not because it's technically impossible to do more, but because CPU training
time is the binding constraint. This will be documented honestly in the
training notebook rather than glossed over — the rubric rewards "training
configuration and analysis," and "we deliberately scoped training to fit
CPU-only hardware" is a legitimate, defensible analysis point.

**Python 3.14.4 is very new.** This is bleeding-edge — newer than most
published compatibility matrices assume. It was verified directly (not
assumed) that `torch` CPU wheels and `ultralytics` both resolve and install
cleanly under 3.14 in this environment. If any downstream package (e.g. a
future dependency of a specific dataset tool) turns out to lack a 3.14 wheel,
that will be diagnosed and reported when it happens — not pre-emptively
worked around.

**Git identity is not configured globally.** Commits from this environment
will need a local (repo-level) `user.name`/`user.email` before the first
commit, since no global identity exists. This will be set for this repo only
— no global git config will be modified.

**RAM is modest for CPU-side deep learning (16 GB total, ~6.8 GB free at
audit time).** Batch sizes and image sizes for training will need to be
chosen conservatively. This will be tuned empirically when the training
phase begins, not guessed now.

## 4. Tech Stack (confirmed for this project)

- **CV:** Python 3.14, Ultralytics (YOLO Pose), OpenCV (headless), NumPy,
  Pandas (to be added), Matplotlib (to be added)
- **Backend:** FastAPI, Pydantic
- **Frontend:** Next.js + TypeScript + Tailwind CSS (not implemented yet)
- **Data/persistence:** SQLite if/when session persistence is needed for the
  MVP — no PostgreSQL, no external infra
- **Model deployment:** Native PyTorch/Ultralytics first; ONNX export as a
  secondary deliverable under "Deployment & Export"
- **Tooling:** Git, GitHub, `.gitignore`, `.env.example`

No dependency in this list was added because it's popular — each maps
directly to a capstone deliverable or a stated product requirement.

## 5. Squat Form Analysis Design

### 5.1 Measurable signals (not AI-generated opinions)

The system will compute geometric signals per frame from YOLO Pose
keypoints, using the geometry layer (`cv_engine/formora_cv/geometry/`):

- **Knee angle** — angle at the knee joint (hip–knee–ankle), left and right.
- **Hip angle** — angle at the hip joint (shoulder–hip–knee), left and right.
- **Torso angle** — lean of the torso relative to vertical (shoulder–hip
  line vs. vertical axis), used to flag excessive forward lean.
- **Squat depth** — normalized vertical hip displacement relative to a
  standing baseline and/or hip-to-knee angle at the lowest point of the rep.
- **Left/right symmetry** — difference between left and right knee/hip
  angles at corresponding phase points, used to flag asymmetric movement.
- **Movement phase** — current state in the squat state machine.
- **Repetition consistency** — variance in depth/tempo/symmetry across reps
  within a session.

### 5.2 State machine

```
STANDING → DESCENDING → BOTTOM → ASCENDING → STANDING
```

Transitions are driven by the geometric signals above (e.g., knee angle
decreasing past a threshold triggers DESCENDING; angle velocity approaching
zero near the minimum triggers BOTTOM), not by raw pixel motion.

### 5.3 Threshold strategy (not finalized in Phase 0)

Thresholds (e.g., "what knee angle = BOTTOM") will NOT be hard-coded from
assumption. The strategy, to be executed in later phases:

1. Start from literature-informed reasonable defaults (e.g., commonly cited
   ~90–100° knee angle as a parallel-squat reference point) as a documented
   *starting point only*, clearly labeled as such.
2. Calibrate against our own recorded evaluation footage (see
   `docs/MEDIA_RESEARCH.md`) by measuring actual angle traces through real
   reps and observing where phase transitions visually occur.
3. Validate thresholds by checking rep-count accuracy against manual counts
   on held-out video.
4. Record the final chosen values and their justification in
   `docs/DECISIONS.md` when they are set — not before.

### 5.4 Separation of concerns

`measurements` (geometry) → `thresholds` (config) → `rules` (pass/fail
logic) → `feedback` (plain-language mapping) → `scoring` (numeric
aggregation) are five distinct code units (see `docs/ARCHITECTURE.md` §3.4),
never merged into one function. This keeps the system auditable: any score
or feedback string can be traced back to the exact measurement that produced
it.

### 5.5 Non-medical framing

FORMORA AI provides **movement-analysis feedback only**. It does not
diagnose injury risk, does not claim clinical validity, and all feedback
copy will be phrased as coaching cues (e.g., "try to keep your chest more
upright") rather than medical statements (e.g., never "you have a herniated
disc risk").

## 6. Product Scope Reference

See `docs/UI_UX_DIRECTION.md` for the full product flow and page list (not
implemented in Phase 0).
