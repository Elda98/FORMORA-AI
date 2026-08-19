# FORMORA AI — Evidence Matrix

Status: Phase 1 (pose inference + video tracking) evidence captured.
Last updated: 2026-08-19

Every row must eventually point to a real, inspectable artifact — not a
claim in this table. This table is updated as each phase completes; rows
are never marked satisfied without a real artifact path filled in.

**Numbering note:** the user's actual Phase 1 instructions bundled pose
inference AND video tracking into one phase, evidenced together under
`evidence/phase_01_pose/`. The original `DEVELOPMENT_PLAN.md` had these as
separate phases (2 and 3) — that plan's numbering is superseded by how
Phase 1 was actually scoped and executed; the folder names below stay as
originally created but their capstone-deliverable mapping is what matters.

| Evidence folder | Capstone deliverable | What it must contain | Status |
|---|---|---|---|
| `evidence/phase_00_foundation/` | Documentation & Evidence | Phase 0 audit's raw command outputs | **Satisfied** — `environment_audit.md` |
| `evidence/phase_01_pose/` | Core Vision Tasks & Inference | Executed `01_pose_inference.ipynb`, rendered keypoint overlays, raw inference logs | **Satisfied** — 4 annotated images, `image_inference_timing.csv`, notebook executed with real output (see `docs/PHASE_01_RESULTS.md`) |
| `evidence/phase_01_pose/` (video) | Real-World Solution & Video Analytics (partial — foundation only) | Executed `02_video_pose_tracking.ipynb`, annotated output video, tracking ID continuity proof | **Partially satisfied** — real video processed, tracked, annotated (`video_frame_timing.csv`, `video_representative_frames.jpg`); annotated `.mp4` files live in `data/media/processed/` (gitignored, real files present). **Not** the full 25-pt deliverable — no rep counting/analytics yet, see below |
| `evidence/phase_03_rep_count/` | Real-World Solution & Video Analytics | Executed `03_squat_rep_counting.ipynb`, rep-count logs, manual verification notes | Not started — needs `cv_engine/formora_cv/geometry/` + state machine (next phase) |
| `evidence/phase_04_form/` | Real-World Solution & Video Analytics | Executed `04_squat_form_analysis.ipynb`, rule-trace examples, score outputs | Not started |
| `evidence/phase_05_training/` | Custom Data & Training | Training logs, loss/metric curves, `results.csv`/`results.png`, config used, written analysis | Not started — dataset selection still pending manual license/format verification (`docs/DATASET_RESEARCH.md`) |
| `evidence/phase_06_evaluation/` | Model Evaluation | `model.val()` output, metrics table, plots, failure-case analysis (≥3 examples) | Not started |
| `evidence/phase_07_deployment/` | Deployment & Export | API request/response logs, ONNX export validation (if completed) | Not started |
| `docs/*.md` + `README.md` + `git log` | Documentation & Evidence | This documentation suite and commit history | In progress — Phase 0 + Phase 1 docs complete |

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
