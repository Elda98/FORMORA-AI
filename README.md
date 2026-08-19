# FORMORA AI

**Your Form. Your Progress. Your Coach.**

FORMORA AI is an AI-powered exercise form analysis system. It analyzes a
workout video using Ultralytics YOLO Pose keypoint detection, tracks the
lifter through the video, detects squat movement phases, counts
repetitions, evaluates form against measurable geometric signals, produces
a form score, and gives clear, non-medical movement feedback.

This is a computer vision capstone project. The first and only supported
exercise in the MVP is the **Squat**.

## Project status

**Phase 2 — Squat movement analytics (geometry, state machine, rep
counting) complete.** Phase 0 (foundation/docs) and Phase 1 (pose inference
+ video tracking) are done. Phase 2 turned tracked keypoints into real
joint-angle/depth signals, a calibrated squat state machine, and a
repetition counter — achieving 100% exact-match rep-count accuracy against
manually verified ground truth on a 2-video real evaluation set. See
`docs/PHASE_02_RESULTS.md` for the full write-up and
`evidence/phase_02_movement/` for captured proof (executed notebooks,
calibration plots, annotated debug video, rep-count evaluation). No model
has been trained yet (that's a later phase), and no form score / feedback
exists yet — Phase 2 deliberately stops at measurable movement information
(see `docs/PHASE_02_RESULTS.md` §14). See `docs/DEVELOPMENT_PLAN.md` for
the full phase plan and `docs/EVIDENCE_MATRIX.md` for what's proven vs.
still planned.

## Why this project exists

Built as a graduation capstone against a rubric covering: core vision
inference, real-world video analytics, model evaluation, custom training,
deployment/export, and documentation/evidence. See
`docs/CAPSTONE_MAPPING.md` for the exact mapping between rubric points and
what FORMORA AI implements, and how each is evidenced.

## Documentation

| Document | Purpose |
|---|---|
| [`docs/PROJECT_BLUEPRINT.md`](docs/PROJECT_BLUEPRINT.md) | Mission, MVP scope, environment audit, tech stack, squat form design |
| [`docs/CAPSTONE_MAPPING.md`](docs/CAPSTONE_MAPPING.md) | Rubric-to-implementation mapping with evidence/acceptance criteria |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | Pipeline design and module boundaries |
| [`docs/DATASET_RESEARCH.md`](docs/DATASET_RESEARCH.md) | Candidate training datasets, license status |
| [`docs/MEDIA_RESEARCH.md`](docs/MEDIA_RESEARCH.md) | Legal video source strategy |
| [`docs/UI_UX_DIRECTION.md`](docs/UI_UX_DIRECTION.md) | Product/brand direction (not yet implemented) |
| [`docs/DEVELOPMENT_PLAN.md`](docs/DEVELOPMENT_PLAN.md) | Phase-by-phase plan and acceptance criteria |
| [`docs/DECISIONS.md`](docs/DECISIONS.md) | Log of technical decisions and rationale |
| [`docs/EVIDENCE_MATRIX.md`](docs/EVIDENCE_MATRIX.md) | What's proven vs. planned, per rubric deliverable |
| [`docs/PHASE_01_RESULTS.md`](docs/PHASE_01_RESULTS.md) | Phase 1 pose inference + tracking results, model choice, CPU performance, limitations |
| [`docs/KEYPOINT_SCHEMA.md`](docs/KEYPOINT_SCHEMA.md) | Formal keypoint contract used by the squat engine |
| [`docs/SQUAT_CALIBRATION.md`](docs/SQUAT_CALIBRATION.md) | Calibration protocol + real threshold derivation (incl. corrections) |
| [`docs/PHASE_02_RESULTS.md`](docs/PHASE_02_RESULTS.md) | Phase 2 geometry/state-machine/rep-counting results, ground-truth evaluation, limitations |

## Repository structure

```
backend/        FastAPI application (thin HTTP layer over cv_engine) — not yet implemented
cv_engine/       formora_cv — the CV pipeline package (inference, tracking,
                 geometry, exercises/squat, session, config). Installable via
                 `pip install -e ./cv_engine`. Has its own tests/ (pytest).
frontend/        Next.js product UI (not yet implemented)
notebooks/       Executed, evidence-producing notebooks per capstone phase
                 (01_pose_inference, 02_video_pose_tracking done)
data/            Local media — images/raw, media/raw (source clips),
                 media/processed (annotated outputs); metadata subfolders are
                 tracked in Git, raw/processed binaries are gitignored
datasets/        Downloaded third-party training datasets — gitignored
models/          Model weights (pretrained/trained/exports) — gitignored
scripts/         Standalone CLI scripts wrapping cv_engine for ops tasks
evidence/        Captured proof-of-execution per capstone phase
docs/            Project documentation (see table above)
```

See `docs/ARCHITECTURE.md` §3 for what belongs in each subfolder and why.

## Environment (as audited 2026-08-19, updated Phase 1)

- OS: Windows 10 Home, build 19045, x64
- Python 3.14.4, pip 26.0.1
- Node.js v20.18.0, npm 10.8.2, pnpm 10.33.4
- Git 2.46.2 (repo-local identity — see setup below)
- FFmpeg 8.1.1 (full build)
- GPU: Intel Iris Xe (integrated) — **no NVIDIA GPU / no CUDA**; all
  CV/ML work targets CPU (see `docs/DECISIONS.md` D001)
- **C: drive is full (0 bytes free)** — all project dependencies and the
  Python virtual environment live on `D:` instead (see `docs/DECISIONS.md`
  D006). Do not `pip install` into the global/system Python; use `.venv`.
- Verified working (Phase 1): `torch==2.12.0+cpu`, `torchvision==0.27.0+cpu`,
  `opencv-python-headless==5.0.0`, `numpy==2.5.2`, `pandas==3.0.5`,
  `matplotlib==3.11.1`, `ultralytics==8.4.122` — see
  `docs/PHASE_01_RESULTS.md` for the full verification log.

## Setup

```bash
# Git identity (repo-local; no global git config was changed)
git config user.name "<your name>"
git config user.email "<your email>"

# Environment variables
cp .env.example .env   # then edit values as needed

# Python environment — MUST be a venv on D:, not the global interpreter
# (see "C: drive is full" note above)
python -m venv .venv
./.venv/Scripts/pip install torch==2.12.0 torchvision==0.27.0 --index-url https://download.pytorch.org/whl/cpu
./.venv/Scripts/pip install -r requirements.txt
./.venv/Scripts/pip install -r requirements-dev.txt   # only needed to run notebooks/tests

# Run tests
./.venv/Scripts/python -m pytest cv_engine/tests -v

# Execute a notebook (mirrors how Phase 1 notebooks were produced)
./.venv/Scripts/python -m ipykernel install --user --name formora-cv --display-name "FORMORA CV (venv)"
./.venv/Scripts/python -m nbconvert --to notebook --execute --inplace \
  --ExecutePreprocessor.kernel_name=formora-cv notebooks/01_pose_inference.ipynb
```

Node/frontend dependency instructions will be added when the frontend phase
begins — no `package.json` exists yet.

## Development rules

See `docs/DECISIONS.md` and the project's governing instructions for the
full list. In short: no fabricated results, no placeholder ML outputs in
final functionality, no claims of working features without execution and
evidence, modular code, centralized configuration, no secrets in Git, no
large binaries in Git, meaningful commits, one phase completed (with
evidence) before the next begins.

## License

Not yet decided — to be added before any public release.
