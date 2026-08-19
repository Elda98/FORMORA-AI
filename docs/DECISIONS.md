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
