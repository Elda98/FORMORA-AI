# FORMORA AI — Evidence Matrix

Status: Phase 3 (form metrics, calibrated rules, Form Score, feedback)
evidence captured. Last updated: 2026-08-19

Every row must eventually point to a real, inspectable artifact — not a
claim in this table. This table is updated as each phase completes; rows
are never marked satisfied without a real artifact path filled in.

**Numbering note:** the user's actual phase instructions didn't follow
`docs/DEVELOPMENT_PLAN.md`'s original phase numbering — Phase 1 bundled
pose inference AND video tracking (evidenced under `evidence/phase_01_pose/`),
Phase 2 bundled geometry + state machine + rep counting
(`evidence/phase_02_movement/`), and Phase 3 bundled form metrics + rules +
scoring + feedback into one phase, evidenced under
`evidence/phase_03_form/` (notebook `05_form_analysis.ipynb`). The
original plan's separate `phase_03_rep_count/phase_04_form` folders were
never used — rows for them below are marked superseded rather than
deleted, so the history stays visible.

| Evidence folder | Capstone deliverable | What it must contain | Status |
|---|---|---|---|
| `evidence/phase_00_foundation/` | Documentation & Evidence | Phase 0 audit's raw command outputs | **Satisfied** — `environment_audit.md` |
| `evidence/phase_01_pose/` | Core Vision Tasks & Inference | Executed `01_pose_inference.ipynb`, rendered keypoint overlays, raw inference logs | **Satisfied** — 4 annotated images, `image_inference_timing.csv`, notebook executed with real output (see `docs/PHASE_01_RESULTS.md`) |
| `evidence/phase_01_pose/` (video) | Real-World Solution & Video Analytics (partial — foundation only) | Executed `02_video_pose_tracking.ipynb`, annotated output video, tracking ID continuity proof | **Satisfied (foundation layer)** — real video processed, tracked, annotated |
| `evidence/phase_02_movement/` | Real-World Solution & Video Analytics | Executed `03_squat_geometry.ipynb` + `04_squat_rep_counting.ipynb`, calibration plots, rep-count evaluation vs. ground truth, annotated debug video | **Satisfied (analytics layer)** — 100% exact-match rep counting (6/6, 2/2) on the 2-video evaluation set; see `docs/PHASE_02_RESULTS.md` |
| `evidence/phase_03_form/` | Real-World Solution & Video Analytics | Executed `05_form_analysis.ipynb` (corrective-pass re-execution, 2026-08-20), calibration histograms, rep-level form results, ground-truth comparison, annotated form-debug video | **Satisfied (form-quality layer)** — real Form Scores (100.0, 88.5) on the 2-session evaluation set using the shipped `DEFAULT_FORM_CONFIG` (no notebook-local override), 8-rep ground-truth comparison (depth/knee 100%, torso 100% — n=8, single-source, non-blinded, see caveat in `docs/PHASE_03_RESULTS.md` §8 — symmetry 25%, expected post-corrective-pass since symmetry is now gated `NOT_ASSESSABLE` by default). Evaluation breadth (2 sessions, 4 of 6 Phase 3 videos produced 0 reps) remains a disclosed limitation, not the full 25-pt deliverable |
| ~~`evidence/phase_03_rep_count/`~~ | ~~Real-World Solution & Video Analytics~~ | — | **Superseded** — rep counting evidence is under `evidence/phase_02_movement/` instead (see numbering note) |
| ~~`evidence/phase_04_form/`~~ | ~~Real-World Solution & Video Analytics~~ | — | **Superseded** — form-analysis evidence is under `evidence/phase_03_form/` instead |
| `evidence/phase_05_training/` | Custom Data & Training | Training logs, loss/metric curves, `results.csv`/`results.png`, config used, written analysis | Not started — dataset selection still pending manual license/format verification (`docs/DATASET_RESEARCH.md`) |
| `evidence/phase_06_evaluation/` | Model Evaluation | `model.val()` output, metrics table, plots, failure-case analysis (≥3 examples) | Not started |
| `evidence/phase_07_deployment/` | Deployment & Export | API request/response logs, ONNX export validation (if completed) | Not started |
| `docs/*.md` + `README.md` + `git log` | Documentation & Evidence | This documentation suite and commit history | In progress — Phase 0, 1, 2, 3 docs complete |

## Rules for this matrix

1. A row is only marked "Satisfied" when the artifact exists on disk (or in
   Git history) and was verified to actually contain real output — not when
   the corresponding notebook file merely exists.
2. If a phase produces a negative or partial result (e.g., training doesn't
   converge well, a rep-counting edge case fails), that is captured as
   evidence too — honest failure analysis is part of the rubric, not a
   reason to hide the artifact.
3. Large binary evidence (videos, model weights) stays out of Git per
   `.gitignore`; this matrix and per-phase README notes document where they
   live locally and how to regenerate them.
