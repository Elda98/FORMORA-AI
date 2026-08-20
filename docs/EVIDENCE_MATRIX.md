# FORMORA AI — Evidence Matrix

Status: Phase 3 (form metrics, calibrated rules, Form Score, feedback) and
Phase 4A (dataset audit + pretrained-baseline evaluation) evidence
captured. Last updated: 2026-08-20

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
deleted, so the history stays visible. Similarly, Phase 4A (dataset audit +
baseline evaluation) uses `notebooks/06_dataset_audit.ipynb` and
`notebooks/07_model_baseline_evaluation.ipynb` and evidences into
`evidence/phase_04_model/` — not the originally planned
`06_model_evaluation.ipynb`/`05_custom_training.ipynb` and
`phase_06_evaluation/phase_05_training` folders, which are marked
superseded below rather than deleted.

| Evidence folder | Capstone deliverable | What it must contain | Status |
|---|---|---|---|
| `evidence/phase_00_foundation/` | Documentation & Evidence | Phase 0 audit's raw command outputs | **Satisfied** — `environment_audit.md` |
| `evidence/phase_01_pose/` | Core Vision Tasks & Inference | Executed `01_pose_inference.ipynb`, rendered keypoint overlays, raw inference logs | **Satisfied** — 4 annotated images, `image_inference_timing.csv`, notebook executed with real output (see `docs/PHASE_01_RESULTS.md`) |
| `evidence/phase_01_pose/` (video) | Real-World Solution & Video Analytics (partial — foundation only) | Executed `02_video_pose_tracking.ipynb`, annotated output video, tracking ID continuity proof | **Satisfied (foundation layer)** — real video processed, tracked, annotated |
| `evidence/phase_02_movement/` | Real-World Solution & Video Analytics | Executed `03_squat_geometry.ipynb` + `04_squat_rep_counting.ipynb`, calibration plots, rep-count evaluation vs. ground truth, annotated debug video | **Satisfied (analytics layer)** — 100% exact-match rep counting (6/6, 2/2) on the 2-video evaluation set; see `docs/PHASE_02_RESULTS.md` |
| `evidence/phase_03_form/` | Real-World Solution & Video Analytics | Executed `05_form_analysis.ipynb` (corrective-pass re-execution, 2026-08-20), calibration histograms, rep-level form results, ground-truth comparison, annotated form-debug video | **Satisfied (form-quality layer)** — real Form Scores (100.0, 88.5) on the 2-session evaluation set using the shipped `DEFAULT_FORM_CONFIG` (no notebook-local override), 8-rep ground-truth comparison (depth/knee 100%, torso 100% — n=8, single-source, non-blinded, see caveat in `docs/PHASE_03_RESULTS.md` §8 — symmetry 25%, expected post-corrective-pass since symmetry is now gated `NOT_ASSESSABLE` by default). Evaluation breadth (2 sessions, 4 of 6 Phase 3 videos produced 0 reps) remains a disclosed limitation, not the full 25-pt deliverable |
| ~~`evidence/phase_03_rep_count/`~~ | ~~Real-World Solution & Video Analytics~~ | — | **Superseded** — rep counting evidence is under `evidence/phase_02_movement/` instead (see numbering note) |
| ~~`evidence/phase_04_form/`~~ | ~~Real-World Solution & Video Analytics~~ | — | **Superseded** — form-analysis evidence is under `evidence/phase_03_form/` instead |
| `evidence/phase_04_model/` | Model Evaluation | Executed `06_dataset_audit.ipynb` + `07_model_baseline_evaluation.ipynb`, real `model.val()` metrics, real failure examples, reproducibility manifest | **Satisfied (baseline layer)** — real `model.val()` run on COCO-Pose val2017 (2,346 images): Box mAP50=0.9034/mAP50-95=0.6632, Pose mAP50=0.8258/mAP50-95=0.5694 (exact figures: `baseline_metrics.json`); 200-image failure sample (143 exact match, 29 under-detected, 28 over-detected), 6 largest mismatches visually inspected. See `docs/PHASE_04A_RESULTS.md`. Not squat-specific — see caveat there |
| ~~`evidence/phase_05_training/`~~ | ~~Custom Data & Training~~ | — | **Superseded** — see `evidence/phase_04_training/` below |
| ~~`evidence/phase_06_evaluation/`~~ | ~~Model Evaluation~~ | — | **Superseded** — see `evidence/phase_04_model/` above |
| `evidence/phase_04_training/` | Custom Data & Training | Real MM-Fit dataset manifests, validation report, visual QA, training args/logs | **Dataset preparation satisfied** (1,265 images, 0 critical validation issues, passing visual QA — `docs/PHASE_04B_DATASET_RESULTS.md`). **Training NOT satisfied** — `MMFIT_CUSTOM_V1` halted at epoch 1/40, no checkpoint produced (`docs/PHASE_04B_TRAINING_RESULTS.md`, `MMFIT_CUSTOM_V1_interrupted_log_tail.txt`) |
| `evidence/phase_05_deployment/` | Deployment & Export | API request/response logs | **Satisfied (local, pretrained model only)** — real `health_response.json` and `sample_analyze_response.json` captured from an actually-running backend this session |
| `docs/*.md` + `README.md` + `git log` | Documentation & Evidence | This documentation suite and commit history | In progress — Phase 0, 1, 2, 3, 4A docs complete |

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
