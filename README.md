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

**Phase 0 — Foundation.** Environment audited, architecture and
documentation established, repository structured, Git initialized. No
application code has been written yet, no model has been trained, and no
metrics or results in this repository are real until a later phase produces
them. See `docs/DEVELOPMENT_PLAN.md` for the full phase plan and
`docs/EVIDENCE_MATRIX.md` for what's actually been proven so far (currently:
nothing beyond this documentation and environment audit).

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

## Repository structure

```
backend/        FastAPI application (thin HTTP layer over cv_engine)
cv_engine/       formora_cv — the CV pipeline package (inference, tracking,
                 geometry, exercises/squat, session, config)
frontend/        Next.js product UI (not yet implemented)
notebooks/       Executed, evidence-producing notebooks per capstone phase
data/            Local video assets (raw/processed/demo/evaluation) — gitignored
datasets/        Downloaded third-party training datasets — gitignored
models/          Model weights (pretrained/trained/exports) — gitignored
scripts/         Standalone CLI scripts wrapping cv_engine for ops tasks
evidence/        Captured proof-of-execution per capstone phase
docs/            Project documentation (see table above)
```

See `docs/ARCHITECTURE.md` §3 for what belongs in each subfolder and why.

## Environment (as audited 2026-08-19)

- OS: Windows 10 Home, build 19045, x64
- Python 3.14.4, pip 26.0.1
- Node.js v20.18.0, npm 10.8.2, pnpm 10.33.4
- Git 2.46.2 (repo-local identity — see setup below)
- FFmpeg 8.1.1 (full build)
- GPU: Intel Iris Xe (integrated) — **no NVIDIA GPU / no CUDA**; all
  CV/ML work targets CPU (see `docs/DECISIONS.md` D001)
- Already installed: `torch==2.12.0+cpu`, `torchvision==0.27.0+cpu`,
  `opencv-python-headless==4.13.0.92`, `numpy==2.4.4`, `fastapi==0.136.3`,
  `pydantic==2.13.4`
- Not yet installed: `ultralytics`, `pandas`, `matplotlib` (added in Phase 1)

## Setup

```bash
# Git identity (repo-local; no global git config was changed)
git config user.name "<your name>"
git config user.email "<your email>"

# Environment variables
cp .env.example .env   # then edit values as needed
```

Python/Node dependency installation instructions will be added when Phase 1
introduces `requirements.txt` / `package.json` — none exist yet because no
application code has been written.

## Development rules

See `docs/DECISIONS.md` and the project's governing instructions for the
full list. In short: no fabricated results, no placeholder ML outputs in
final functionality, no claims of working features without execution and
evidence, modular code, centralized configuration, no secrets in Git, no
large binaries in Git, meaningful commits, one phase completed (with
evidence) before the next begins.

## License

Not yet decided — to be added before any public release.
