# FORMORA AI — Phase 4A Results

Status: Phase 4A complete (dataset audit + pretrained-baseline evaluation).
Last updated: 2026-08-20. Every number below comes from an executed
notebook or a command run in this session — nothing is estimated or
invented. See `evidence/phase_04_model/` for raw artifacts.

**No custom training occurred this phase.** `model.train()` was never
called. This phase evaluates the pretrained model FORMORA already deploys.

---

## 1. Dataset audit summary

Full detail: `docs/DATASET_AUDIT.md`. Executed: `notebooks/06_dataset_audit.ipynb`
(0 errors).

- **Baseline evaluation dataset (used this phase):** COCO-Pose `val2017` —
  2,346 images, CC BY 4.0, downloaded and verified directly (not
  search-snippet sourced).
- **Custom-training candidates (re-verified, NOT downloaded):**
  Exercise-Pose (602 images, `pullup`/`pushup`/`squat`, CC BY 4.0) and
  SquatDetect (194 images, squat-focused, CC BY 4.0) — license and image
  counts confirmed directly via live-page fetch this phase (upgraded from
  Phase 0's search-snippet sourcing). **Blocked:** downloading either
  requires a Roboflow account/API key not available in this session — see
  §12.

## 2. Dataset statistics (real, generated from downloaded files)

| Metric | Value |
|---|---|
| `val2017` images downloaded | 5,000 (full COCO val2017 zip) |
| `val2017` images with person-keypoint annotations (in-scope for pose eval) | 2,346 |
| `val2017` label files | 2,346 (1:1 with annotated images, 0 missing) |
| `train2017` label files present (labels only, no images downloaded) | 56,599 |
| Person instances parsed from `val2017` labels | see `evidence/phase_04_model/coco_val_person_instances.csv` |
| Malformed label lines found | 0 |
| Unique class IDs present | `[0]` (person only) |
| Exact-duplicate image groups (MD5 hash) | 0 |
| Image resolution | see `evidence/phase_04_model/coco_val_image_resolutions.csv` (COCO images are variable-resolution, not fixed) |

## 3. License verification

| Dataset | License | Verified how |
|---|---|---|
| COCO-Pose | CC BY 4.0 | Directly on cocodataset.org / Ultralytics docs; permits commercial + academic use, requires attribution, redistribution allowed with attribution |
| Exercise-Pose | CC BY 4.0 | Directly fetched `schema.org` metadata from the live Roboflow page this phase |
| SquatDetect | CC BY 4.0 | Directly fetched per-image `schema.org` metadata from the live Roboflow page this phase |

Full detail including corrections to Phase 0's search-snippet-sourced
license flags for other candidates: `docs/DATASET_AUDIT.md` §3.

## 4. Annotation / keypoint compatibility

COCO-Pose: native Ultralytics YOLO-Pose format, COCO-17 keypoint schema,
confirmed identical to `cv_engine`'s own `COCO_KEYPOINT_NAMES` contract
(`cv_engine/tests/test_dataset_audit.py::test_coco_pose_yaml_kpt_names_match_product_keypoint_order`,
passing). Exercise-Pose/SquatDetect keypoint schema: **UNVERIFIED**, blocked
on §12. Decision: preserve COCO-17 unless proven incompatible —
`docs/DATASET_AUDIT.md` §5.

## 5. Leakage audit

Zero image-ID overlap between COCO's official `train2017` and `val2017`
splits, verified by direct set intersection on the real downloaded label
lists (`evidence/phase_04_model/leakage_audit_coco.csv`: `overlap_count=0`).
No leakage possible between COCO-Pose and FORMORA's own product test videos
(different provenance entirely — §2 of `docs/DATASET_AUDIT.md`).
Exercise-Pose/SquatDetect internal split leakage: **UNVERIFIED**, blocked
on §12.

## 6. Train/validation/test separation

| Category | Content | Used for |
|---|---|---|
| A. Model training data | Exercise-Pose + SquatDetect (planned, not downloaded) | Future fine-tuning (Deliverable 4, not started) |
| B. Model evaluation data | COCO-Pose `val2017` | This phase's baseline `model.val()` |
| C. FORMORA product test videos | 7 Wikimedia Commons clips (Phases 1-3) | Tracking/rep-counting/form-analysis demonstration — never used as training or evaluation image/label data |

No overlap exists between any two categories. Full detail:
`docs/DATASET_AUDIT.md` §2.

## 7. Baseline model

`models/pretrained/yolo26n-pose.pt` — the exact checkpoint already deployed
in the product pipeline (`cv_engine/formora_cv/config/settings.py::DEFAULT_POSE_CONFIG`),
confirmed identical by direct path assertion in
`notebooks/07_model_baseline_evaluation.ipynb` (0 errors) and
`cv_engine/tests/test_dataset_audit.py::test_default_pose_config_model_path_is_the_baseline_checkpoint`.

## 8. Baseline evaluation — real, executed `model.val()` result

Executed: `notebooks/07_model_baseline_evaluation.ipynb` (0 errors,
monotonic execution). Configuration: `data=coco-pose.yaml`, `split=val`,
`imgsz=640`, `device=cpu`, confidence/IoU thresholds left at Ultralytics
internal `val()` defaults (not tuned to flatter the result — see
`docs/MODEL_EVALUATION_PLAN.md` §4).

| Metric | Box (person detection) | Pose (keypoints) |
|---|---|---|
| mAP50 | **0.9034** | **0.8258** |
| mAP50-95 | **0.6632** | **0.5694** |
| Precision (mean) | **0.8582** | **0.8379** |
| Recall (mean) | **0.8216** | **0.7782** |

See `evidence/phase_04_model/baseline_metrics.json` for the exact,
unrounded numbers behind every figure above.

**Fitness (Ultralytics' weighted combination metric):** 1.2325.

**Throughput:** 54.99 ms/image inference (CPU), 0.59 ms preprocess, 0.20 ms
postprocess, ~0 ms loss (no loss term computed in eval-only `val()`).
**Total wall-clock for the full 2,346-image val2017 run: 377.6 s (6.3 min)**
— real, measured, not estimated.

**Reading these numbers honestly:** this is general human-pose accuracy on
COCO's diverse, non-squat-specific photo distribution — a strong-looking
Pose mAP50 of 0.826 says the pretrained model is a solid general
person-pose detector, not that it is good at squats specifically. No
squat-specific accuracy claim is made from this table.

## 9. Baseline failure analysis (real, not manufactured)

`model.val()` does not expose per-image failure detail in this Ultralytics
version, so a 200-image sample of `val2017` was independently run through
`model.predict()` and compared against ground-truth person counts per
image (`evidence/phase_04_model/baseline_detection_count_mismatch_sample.csv`):

| Outcome | Count (of 200 sampled) |
|---|---|
| Exact detection-count match | 143 (71.5%) |
| Under-detection (missed people) | 29 (14.5%) |
| Over-detection (extra/false-positive detections) | 28 (14.0%) |

**The 6 largest mismatches, visually inspected** (`evidence/phase_04_model/baseline_failure_examples.jpg`):

1. `000000059635` (black-and-white surfing/river photo): 6 labeled, 19
   detected — heavy over-detection, plausibly the model fragmenting
   people into multiple overlapping boxes and/or detecting background
   figures COCO's original annotators chose not to label.
2. `000000142238` (dense team-sport crowd on a field): 9 labeled, 16
   detected — over-detection in a tightly packed group, a known hard case
   for person detectors (occlusion + overlapping bounding boxes).
3. `000000410496` (tennis player, crowded stadium background): 13
   labeled, 6 detected — under-detection; the model finds the foreground
   player confidently but misses most small, distant background
   spectators.
4. `000000398203` (children's soccer match): 12 labeled, 5 detected —
   under-detection among overlapping/occluded children.
5. `000000169169` (street scene, small background figures): 2 labeled, 6
   detected — over-detection of small/ambiguous background figures beyond
   what COCO's annotators labeled.
6. `000000132544` (baseball game, background figures): 9 labeled, 6
   detected — under-detection, plausibly occluded/partially-visible
   background people.

**Honest pattern:** every one of the 6 largest mismatches involves either
a crowd (multiple, overlapping, or small/distant people) or ambiguous
background figures near COCO's own labeling boundary — a well-documented,
expected failure mode for person detectors, not a defect specific to this
checkpoint. **This is exactly why COCO-Pose alone is an insufficient
evaluation for FORMORA's actual use case**: FORMORA's product videos
consistently feature exactly one clearly-framed subject (Phases 1-3), which
this failure mode does not touch — but a real squat-specific validation
set (blocked on §12) is still needed to make that claim with evidence
rather than inference.

## 10. Evaluation threshold plan

Full detail: `docs/MODEL_EVALUATION_PLAN.md`. Summary: validation-time
thresholds were deliberately left at Ultralytics defaults this phase (the
baseline should reflect un-tuned behavior); the product's live inference
thresholds (`conf=0.25`, `iou=0.70`, set in Phase 1) remain carried forward,
with candidate alternatives documented but not validated against a
squat-specific set yet.

## 11. CPU feasibility for custom training (estimate, not measured)

No `model.train()` pilot was run this phase, in strict adherence to this
phase's rule against calling `model.train()` at all. Based on this phase's
real measured inference throughput (54.99 ms/image at imgsz=640 on this
CPU) and standard training-vs-inference cost multipliers, custom training
on a ~600-800 image dataset for 30-50 epochs is estimated at low-hours to
roughly a day of CPU wall-clock — a rough order-of-magnitude estimate only,
explicitly not a validated figure. Full detail: `docs/CUSTOM_TRAINING_PLAN.md` §5.

## 12. THE BLOCKER (restated)

Exercise-Pose and SquatDetect cannot be downloaded without a Roboflow
account/API key, which this session does not have. This is the single
concrete blocker preventing Deliverable 4 from starting. See
`docs/DATASET_AUDIT.md` §8 for the exact next step required.

## 13. Reproducibility manifest

`evidence/phase_04_model/experiment_manifest.json` — real, generated by the
notebook, includes: Ultralytics 8.4.122, Torch 2.12.0+cpu, Python 3.14.4,
Windows-10-10.0.19045-SP0, device=cpu, exact eval config, git commit hash
at time of run, git-dirty flag.

## 14. Tests

New this phase: `cv_engine/tests/test_dataset_audit.py` — 12 tests covering
keypoint-schema-vs-installed-package consistency, YOLO-pose label-line
parsing/validation logic (synthetic fixtures, not hardcoded dataset
counts), configuration loading, and (skippable if the ~460 MB download
isn't present, always-run in this environment since it is present)
real split-separation/leakage/well-formedness checks against the actual
downloaded COCO-Pose files. All 12 pass. Full suite: see final test count
in the git commit for this phase.

## 15. Capstone mapping status

Deliverable 3 (Model Evaluation): **baseline evaluation evidence
produced**, not claimed complete — see `docs/CAPSTONE_MAPPING.md` §3.
Deliverable 4 (Custom Data & Training): **not started**, blocked on §12 —
see `docs/CAPSTONE_MAPPING.md` §4. Deliverables 1, 2, 6: unchanged by this
phase.

## 16. Readiness for Phase 4B

**Not ready to start custom training** — blocked on §12 (Roboflow account
access). Once resolved: confirm keypoint schema and splits for
Exercise-Pose/SquatDetect, perform the leakage audit `docs/DATASET_AUDIT.md`
§6 flags as still open, then Phase 4B (actual `model.train()`) can proceed
per `docs/CUSTOM_TRAINING_PLAN.md`. Nothing in this phase's own scope
(dataset audit, baseline evaluation) remains incomplete — both notebooks
executed clean, both are real, both are evidenced.
