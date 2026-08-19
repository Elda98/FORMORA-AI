# FORMORA AI — Evidence Matrix

Status: Structure defined. No evidence captured yet (Phase 0 produces
documentation and environment-audit evidence only).
Last updated: 2026-08-19

Every row must eventually point to a real, inspectable artifact — not a
claim in this table. This table is updated as each phase completes; rows
are never marked satisfied without a real artifact path filled in.

| Evidence folder | Capstone deliverable | What it must contain | Status |
|---|---|---|---|
| `evidence/phase_00_foundation/` | Documentation & Evidence | This Phase 0 audit's raw command outputs (environment audit log) | Pending — to be added when this session's terminal output is saved |
| `evidence/phase_01_pose/` | Core Vision Tasks & Inference | Executed `01_pose_inference.ipynb`, rendered keypoint overlays, raw inference logs | Not started |
| `evidence/phase_02_video/` | Real-World Solution & Video Analytics | Executed `02_video_pose_tracking.ipynb`, annotated output video, tracking ID continuity proof | Not started |
| `evidence/phase_03_rep_count/` | Real-World Solution & Video Analytics | Executed `03_squat_rep_counting.ipynb`, rep-count logs, manual verification notes | Not started |
| `evidence/phase_04_form/` | Real-World Solution & Video Analytics | Executed `04_squat_form_analysis.ipynb`, rule-trace examples, score outputs | Not started |
| `evidence/phase_05_training/` | Custom Data & Training | Training logs, loss/metric curves, `results.csv`/`results.png`, config used, written analysis | Not started |
| `evidence/phase_06_evaluation/` | Model Evaluation | `model.val()` output, metrics table, plots, failure-case analysis (≥3 examples) | Not started |
| `evidence/phase_07_deployment/` | Deployment & Export | API request/response logs, ONNX export validation (if completed) | Not started |
| `docs/*.md` + `README.md` + `git log` | Documentation & Evidence | This documentation suite and commit history | In progress (Phase 0) |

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
