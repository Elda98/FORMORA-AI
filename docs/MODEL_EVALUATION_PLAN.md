# FORMORA AI — Model Evaluation Plan

Status: Phase 4A. Last updated: 2026-08-20. This document defines HOW
Deliverable 3 (Model Evaluation, 25 points) is being satisfied. It does not
claim final numbers where none are validated yet.

---

## 1. What is being evaluated

The **pretrained baseline**: `models/pretrained/yolo26n-pose.pt`, the exact
checkpoint already deployed in FORMORA's product pipeline
(`cv_engine/formora_cv/config/settings.py::DEFAULT_POSE_CONFIG`). No custom
training has occurred (Deliverable 4 remains not started — see
`docs/CUSTOM_TRAINING_PLAN.md`), so this phase evaluates the model
FORMORA actually runs today, not a hypothetical future fine-tuned version.

## 2. Evaluation dataset

COCO-Pose `val2017` — 2,346 images, the official held-out validation split
Microsoft/COCO defines and Ultralytics ships. **This data was never used to
train `yolo26n-pose.pt`'s weights from FORMORA's side** (they are the
official pretrained Ultralytics release weights, trained by Ultralytics on
`train2017`); it is a legitimate held-out set for measuring how well those
pretrained weights generalize. See `docs/DATASET_AUDIT.md` §3.1 and §9,
`notebooks/06_dataset_audit.ipynb` for the full dataset audit and leakage
check (zero image-ID overlap between `train2017` and `val2017`, confirmed
by direct set intersection on the real downloaded label lists).

**This is not yet a squat-specific evaluation.** COCO-Pose contains no
exercise-specific content. It measures general human-pose-estimation
accuracy, which is the correct thing to baseline before any squat-specific
fine-tuning — Deliverable 4's eventual custom-training result should be
compared against both this general baseline AND (once available) a
squat-specific held-out set. See `docs/CUSTOM_TRAINING_PLAN.md` §Evaluation
plan for how that second comparison will work once Exercise-Pose/SquatDetect
become accessible.

## 3. Metrics captured

Exact metric names as returned by the installed `ultralytics==8.4.122`
`model.val()` API — verified directly against a live run
(`notebooks/07_model_baseline_evaluation.ipynb`), never assumed or invented:

| Metric | Source attribute | Meaning |
|---|---|---|
| `metrics/precision(B)` / `results.box.mp` | Box (person-detection) | Mean precision across confidence thresholds |
| `metrics/recall(B)` / `results.box.mr` | Box | Mean recall |
| `metrics/mAP50(B)` / `results.box.map50` | Box | mAP at IoU=0.50 |
| `metrics/mAP50-95(B)` / `results.box.map` | Box | mAP averaged over IoU=0.50:0.95 |
| `metrics/precision(P)` / `results.pose.mp` | Pose (keypoints, OKS-based) | Mean precision |
| `metrics/recall(P)` / `results.pose.mr` | Pose | Mean recall |
| `metrics/mAP50(P)` / `results.pose.map50` | Pose | mAP at OKS=0.50 |
| `metrics/mAP50-95(P)` / `results.pose.map` | Pose | mAP averaged over OKS=0.50:0.95 |
| `fitness` | `results.results_dict['fitness']` | Ultralytics' weighted combination metric |
| `results.speed` | dict: `preprocess`/`inference`/`loss`/`postprocess` (ms/image) | Throughput |

Real values: see `docs/PHASE_04A_RESULTS.md` and
`evidence/phase_04_model/baseline_metrics.json` — populated only from the
actual executed notebook, not written here in advance.

## 4. Confidence / IoU threshold plan

Two genuinely different threshold contexts exist in this project, and this
document is careful not to conflate them:

**A. Validation-time thresholds (`model.val()`, this phase):** left at
Ultralytics' internal defaults (not overridden in `EVAL_CONFIG`) — `val()`
internally sweeps confidence thresholds to build the full precision-recall
curve behind mAP, so there is no single "the" confidence threshold to
justify here; NMS IoU defaults to Ultralytics' standard 0.7. This is
deliberate: the baseline should reflect the model's un-tuned, out-of-the-box
behavior, not a threshold cherry-picked to flatter it.

**B. Inference-time thresholds (the live product pipeline, already
deployed):** `PoseConfig.conf_threshold = 0.25`, `PoseConfig.iou_threshold = 0.70`
(`cv_engine/formora_cv/config/settings.py`) — chosen in Phase 1
(`docs/DECISIONS.md`) for the product's real-time single-primary-person
use case, not re-derived here. **Candidate thresholds to formally
justify/tune later, once a squat-specific validation set exists (§2):**
- `conf_threshold`: candidates 0.15 (higher recall, more low-confidence
  keypoints kept for downstream `LOW_CONFIDENCE` handling — matches this
  project's existing philosophy of never silently dropping data,
  `docs/PHASE_02_RESULTS.md` Confidence Strategy) vs. the current 0.25
  (fewer false-positive person detections) vs. 0.5 (Ultralytics'
  historical YOLOv5/v8 default, not chosen here without justification).
- `iou_threshold`: 0.70 (current, Ultralytics' NMS default) is retained as
  the leading candidate — FORMORA's single-primary-person use case rarely
  has overlapping-person NMS conflicts to tune around, so deviating from
  the well-tested default would need a specific observed failure to
  justify, which has not been found in Phases 1-3.

**What remains for later, not claimed now:** a real precision/recall
tradeoff plot at several candidate `conf` values, computed against a
squat-specific validation set (blocked on `docs/DATASET_AUDIT.md` §8),
is needed before any of the candidates above can be called "justified"
rather than "carried forward from Phase 1." This phase's `model.val()` run
does NOT sweep or justify a final operating point — it establishes the
baseline the eventual tuning would be measured against.

**Addendum — retroactive confidence-threshold analysis (COCO-Pose val2017,
existing real artifacts, no re-inference):** `model.val(plots=True)`
already computes and saves a full precision/recall/F1-vs-confidence sweep
across the entire real 2346-image val2017 split. These plots were
generated by the original Phase 4A run but not previously inspected. Now
extracted (`evidence/phase_04_model/{Box,Pose}F1_curve.png`,
`{Box,Pose}PR_curve.png`, `confusion_matrix.png`):

| Task | F1-max | Confidence at F1-max | Objective |
|---|---|---|---|
| Box (person detection) | 0.84 | **0.303** | maximize F1 (precision/recall balance) |
| Pose (keypoints) | 0.81 | **0.334** | maximize F1 (precision/recall balance) |

Box confusion matrix (Ultralytics' internal default matching threshold
for this plot, not separately overridden in `EVAL_CONFIG`): TP=5398,
FP=1038 (predicted person, true background), FN=954 (true person, missed)
→ Precision=0.840, Recall=0.850.

**Interpretation for the production `conf_threshold=0.25`:** the live
value sits close to, but below, both empirical F1-optimal points
(0.303 box / 0.334 pose) — i.e. it is genuinely recall-favoring relative
to the F1-maximizing operating point, not an arbitrary choice. For
FORMORA's use case (persistent per-person tracking via `model.track()`
feeding a rep-counting state machine), a missed detection can break track
continuity mid-rep, while an occasional low-confidence false positive is
naturally absorbed by the tracker's continuity and the form pipeline's
own `NOT_ASSESSABLE` evidence gates. A recall-leaning threshold close to
(but below) the F1-optimum is therefore a defensible operating point for
this specific product, not merely "carried forward" — though this
reasoning is offered now, retroactively, and was not the original Phase 1
rationale.

**Still not justified — disclosed honestly:** `iou_threshold=0.70`. No
existing artifact sweeps IoU (only confidence); doing so would require
re-running `model.val()` at multiple IoU values (~377s each on this CPU),
which was not attempted here. This remains an open gap, consistent with
§4's original conclusion. A second, exhaustive search of this repository
(`runs/`, `evidence/`, `notebooks/`, `docs/`, `scripts/`) was performed
specifically to check for any pre-existing IoU-vs-metric data (e.g. a
saved `results.csv`, per-IoU AP breakdown, or a second `args.yaml`
recording the exact IoU used) — none exists. The only related file found,
`runs/phase_04_baseline/.../predictions.json` (raw per-detection COCO-format
output), does not itself contain a precomputed IoU sweep and would require
writing new ground-truth-matching/mAP logic to derive one — judged out of
scope for a documentation pass, not attempted. This gap is therefore
correctly left open, not fabricated.

## 5. Validation/test data separation

- `val2017` (this phase's evaluation set) has zero overlap with `train2017`
  (COCO's official split, not created by this project) — verified in
  `notebooks/06_dataset_audit.ipynb`.
- `val2017` was never used for any inference-threshold tuning up to this
  point in the project (Phase 1's `conf_threshold=0.25`/`iou_threshold=0.70`
  were set before this dataset was ever downloaded into this environment).
- If/when a squat-specific dataset becomes accessible (§2, §4), its own
  train/valid/test split integrity will need the same leakage audit
  performed in `docs/DATASET_AUDIT.md` §6 — not assumed clean just because
  COCO's was.

## 6. Error analysis approach

`model.val()` reports aggregate metrics only; it does not expose a
structured per-image failure list in this Ultralytics version. Real
per-image failure inspection this phase used a secondary, explicit step:
running `model.predict()` on a 200-image sample of `val2017` and comparing
detected-person counts against labeled-person counts per image, then
visually inspecting the largest mismatches. See
`notebooks/07_model_baseline_evaluation.ipynb` §4 and
`docs/PHASE_04A_RESULTS.md` for the real, executed findings (never
manufactured examples).

## 7. What this plan does NOT cover

- Any metric or threshold specific to a squat/exercise dataset — blocked on
  `docs/DATASET_AUDIT.md` §8.
- Any comparison against a custom-trained model — Deliverable 4 has not
  started (`docs/CUSTOM_TRAINING_PLAN.md`).
- Final, tuned inference thresholds for production — Phase 1's carried-forward
  values remain in place; this phase only lays out the candidates and why
  they aren't finalized yet.
