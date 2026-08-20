# FORMORA AI — Phase 4B Training Results (MMFIT_CUSTOM_V1)

Status: **Training attempted, not completed.** Last updated: 2026-08-20.
This document is deliberately honest about an incomplete outcome — per
this project's standing rule, a negative or incomplete result is
documented with the same rigor as a positive one, never hidden or
smoothed over.

---

## 1. What happened

`scripts/train_mmfit_custom.py` was launched with the exact configuration
documented in `docs/CUSTOM_TRAINING_PLAN.md` (epochs=40, imgsz=640,
batch=8, device=cpu, workers=2, seed=42, patience=15), starting from the
verified pretrained `models/pretrained/yolo26n-pose.pt` checkpoint,
against the real, validated, QA'd MM-Fit dataset (`docs/PHASE_04B_DATASET_RESULTS.md`:
909 train / 178 val / 178 test images, 0 critical issues).

Training started successfully — the dataset loaded correctly (909 train
images, 178 val images, 0 corrupt, matching the validation report
exactly), the model built correctly (YOLO26n-pose, 3,679,464 parameters),
and the optimizer was auto-selected (AdamW, lr=0.002, momentum=0.9).
Loss values were decreasing normally within epoch 1 (`box_loss` 1.55→1.13,
`pose_loss` 2.00→1.53 over the first ~75 of 114 iterations) — a normal,
healthy convergence pattern, not a crash or instability.

**Real measured per-iteration throughput on this exact prepared dataset:**
~3.3-5.5s/iteration (114 iterations/epoch at batch=8), projecting
**roughly 7-9 minutes per epoch** including validation, and therefore
**roughly 4.7-6 hours for the full planned 40 epochs** — consistent with,
not contradicting, `docs/CUSTOM_TRAINING_PLAN.md` §5's advance estimate
("several hours to a day or more").

## 2. Why it was stopped

A hard submission deadline (~2 hours from the decision point) made
completing even a meaningful fraction of the planned 40 epochs
impossible. At the moment of the decision, training was still **within
epoch 1 of 40** (~66% through the first epoch) — before Ultralytics had
completed even one full epoch, meaning **before any checkpoint had been
saved** (Ultralytics writes `best.pt`/`last.pt` only after each epoch's
validation pass completes).

Per the explicit decision rule for this situation ("IF training is still
early and clearly cannot finish before the submission deadline: STOP THE
TRAINING GRACEFULLY"), the process was terminated
(`kill -TERM`, confirmed dead) rather than left to run unsupervised past
the deadline or artificially cut short mid-checkpoint in a way that could
produce a corrupted/unusable weights file.

## 3. What exists as a result

- `runs/phase_04_training/MMFIT_CUSTOM_V1/args.yaml` — the exact training
  configuration Ultralytics recorded (real, confirms the run started
  correctly).
- `runs/phase_04_training/MMFIT_CUSTOM_V1/labels.jpg`,
  `train_batch{0,1,2}.jpg` — real Ultralytics-generated diagnostic plots
  confirming the dataset was read and batched correctly.
- `evidence/phase_04_training/MMFIT_CUSTOM_V1_interrupted_log_tail.txt` —
  the real training log tail at the point of interruption.
- **`weights/best.pt`: DOES NOT EXIST.**
- **`weights/last.pt`: DOES NOT EXIST.**

**No custom-trained checkpoint exists.** `models/trained/` remains empty.
This is stated plainly and is not disguised by any of the other real
progress this phase made (a fully verified, validated, QA'd dataset ready
for training).

## 4. Metrics

**None.** No epoch completed, so Ultralytics never computed a validation
metric for this run. No `pose mAP50`, `mAP50-95`, precision, or recall
figures exist for `MMFIT_CUSTOM_V1` — reporting any would be fabrication.
The pretrained baseline metrics remain exactly as established in
`docs/PHASE_04A_RESULTS.md` (COCO-Pose val2017: Pose mAP50=0.8258,
mAP50-95=0.5694, P=0.8379, R=0.7782) — those are unaffected by this
attempt and remain the only real evaluation numbers this project has for
any YOLO-Pose checkpoint.

## 5. Baseline comparison

**Not applicable — there is no custom model to compare.** The pretrained
`yolo26n-pose` baseline stands alone as the only evaluated model in this
project. `docs/MODEL_EVALUATION_PLAN.md`'s planned same-domain comparison
(pretrained vs. custom, both on the MM-Fit test split) could not be
performed for the custom side, since no custom checkpoint exists to
evaluate. Running the pretrained model on the MM-Fit test split alone
(without a custom model to compare against) was not performed this phase,
in the interest of time — it would answer a different, less urgent
question ("how does the pretrained model do on MM-Fit's domain") than
the one this experiment was designed to answer.

## 6. Failure analysis

**Not applicable in the intended sense** — this is not a case of a
trained model failing to generalize; no model finished training to be
analyzed. The only "failure" here is a time/resource-budget one: CPU-only
training on this hardware, at the configuration specified in the approved
plan, was genuinely too slow to complete within an unexpectedly compressed
submission window. This is a real, disclosed limitation of the CPU-only
environment (already anticipated in `docs/PROJECT_BLUEPRINT.md` and
`docs/CUSTOM_TRAINING_PLAN.md`), not a defect in the dataset, the mapping
pipeline, or the model.

## 7. Success / neutral / failure decision

Per `docs/CUSTOM_TRAINING_PLAN.md` §8's pre-defined criteria (SUCCESS =
measurable improvement, NEUTRAL = similar performance, FAILURE =
degradation) — **none of these apply**, because they all presuppose a
completed training run with measurable output. The honest classification
for this attempt is:

**INCOMPLETE — TIME-CONSTRAINED, NOT A MODEL FAILURE.**

The dataset-preparation work (Phase 4B's actual substantial achievement)
remains fully valid, verified, and reusable for a future training attempt
with either more available wall-clock time, a reduced epoch count/dataset
size chosen deliberately in advance, or access to faster hardware.

## 8. What would be needed to actually complete this

1. Either significantly more wall-clock time (hours, not the ~2-hour
   emergency window this phase operated under), or a deliberately reduced
   scope decided IN ADVANCE (e.g., fewer epochs, a smaller image size, a
   subset of the training images) — not a mid-run improvisation.
2. Re-running `scripts/train_mmfit_custom.py` (or a deliberately
   reduced-scope variant of it) against the exact same, already-validated
   dataset — no dataset work needs to be redone.
3. Once a `best.pt` exists: `scripts/evaluate_mmfit_custom.py` is already
   written and ready to produce the train/val/test metrics and the fair
   pretrained-vs-custom MM-Fit-test comparison this document could not
   provide.

## 9. Reproducibility

The exact configuration that was started (and can be resumed/repeated) is
preserved in `runs/phase_04_training/MMFIT_CUSTOM_V1/args.yaml` and
`scripts/train_mmfit_custom.py`. No random/non-deterministic setup steps
occurred beyond what those files record (`seed=42`).
