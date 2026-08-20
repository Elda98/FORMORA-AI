# FORMORA AI — Custom Training Plan (Deliverable 4)

Status: Phase 4A.5 — **PLANNED SETTINGS ONLY. No training has occurred.**
`model.train()` was not called anywhere in this phase or Phase 4A. Last
updated: 2026-08-20.

**Superseded by Phase 4A.5:** the dataset selection below (§2) now reflects
`docs/CUSTOM_DATASET_DECISION.md`'s final decision (MM-Fit primary,
self-collection recommended as a supplement), not Phase 4A's
Roboflow-blocked Exercise-Pose/SquatDetect plan. Roboflow access was
conclusively re-verified blocked this phase (an official 401 from
Roboflow's own data-export API, not just a page-fetch block) — see
`docs/CUSTOM_DATASET_DECISION.md` §1. Exercise-Pose/SquatDetect are
retained as `BACKUP` candidates, to revisit only if Roboflow access is
ever obtained.

---

## 1. Current blocker — resolved differently than Phase 4A expected

Phase 4A treated Roboflow account access as a blocker to wait out. Phase
4A.5 instead searched for and verified a genuinely accessible alternative
rather than continuing to wait: **MM-Fit** (Zenodo, CC BY 4.0, no
authentication required — confirmed by actually downloading it this
phase). The real remaining blocker is now a SCOPE one, not an ACCESS one:
MM-Fit's RGB video (needed to actually extract training images) is a
separate ~39 GB download not yet fetched, and converting its pose format
(18-joint OpenPose → COCO-17, no native bounding box, no visibility flag)
requires real engineering — both are documented in detail, planned, but
not yet executed. See `docs/CUSTOM_DATASET_DECISION.md` for the full
verification.

## 2. Selected dataset (planned)

- **Primary:** MM-Fit — 21 real workout sessions, squats present in
  **all 21** (64 labeled squat sets, 639 real repetitions, ~38,876 frames
  spanning those sets), CC BY 4.0, confirmed downloadable without
  authentication (both a direct S3 mirror and the official Zenodo record).
  2D pose data uses an 18-joint OpenPose-style schema with a standard,
  well-documented mapping to COCO-17 (drop the "neck" joint, reorder the
  rest) — real engineering work, not a blocker. No native bounding box or
  keypoint-visibility flag — both would need to be derived/defaulted, a
  disclosed annotation-quality limitation, not hidden. Full verification:
  `docs/CUSTOM_DATASET_DECISION.md` §3-7.
- **Supplement (recommended, not started):** self-collected data per
  `docs/SELF_COLLECTION_PROTOCOL.md`, specifically to add the
  person/camera/setting diversity MM-Fit's single-lab recording cannot
  provide.
- **Backup (if Roboflow access is ever obtained):** Exercise-Pose (602
  images, classes `pullup`/`pushup`/`squat`) and SquatDetect (194 images,
  squat-focused), both CC BY 4.0, both still blocked as of this phase.

**Expected MM-Fit conversion pipeline (planned, not executed):**
1. Download the RGB video archive from Zenodo (per-session `.mp4`,
   confirmed accessible via HTTP HEAD, ~39 GB for all 21 sessions — not
   downloaded this phase).
2. Extract frames at a sampled interval (not every frame — avoids
   near-duplicate-dominated training data) within each session's labeled
   squat frame ranges (`evidence/phase_04_dataset/mmfit_squat_set_frame_ranges.csv`).
3. For each extracted frame, look up the corresponding row in
   `pose_2d.npy`, drop the "neck" joint (index 1), reorder the remaining
   17 to COCO-17 order.
4. Derive a bounding box from the keypoint extent (min/max x, y + padding)
   — disclosed as an approximation, not a human-drawn box.
5. Assign a default visibility value (uniformly "visible") to every
   keypoint, since the source data carries no occlusion flag — disclosed,
   not presented as ground-truth occlusion labeling.
6. Write YOLO-Pose format label files (`class cx cy w h kpt_x kpt_y kpt_v ...`,
   normalized) and assemble the `data.yaml` Ultralytics expects.
7. Split by SESSION (not by frame) into train/val/test, per
   `docs/CUSTOM_DATASET_DECISION.md` §10.

None of steps 1-7 have been executed. This is the plan Phase 4B would
follow.

## 3. Model and pretrained checkpoint

- **Model:** `yolo26n-pose` — same architecture already deployed in the
  product pipeline (`models/pretrained/yolo26n-pose.pt`). No architecture
  change planned without evidence forcing one (per the audit's explicit
  instruction).
- **Starting weights:** the existing pretrained checkpoint (COCO-Pose
  weights), fine-tuned — not trained from scratch. This is the only
  defensible choice given CPU-only hardware, regardless of dataset size
  (§5).
- **Keypoint schema decision (confirmed, from `docs/CUSTOM_DATASET_DECISION.md` §5):**
  preserve COCO-17. MM-Fit's 2D pose data uses an 18-joint OpenPose-style
  schema (confirmed via the dataset authors' own source code and
  docstrings, not guessed) with a clean, standard, well-documented mapping
  to COCO-17 — drop the "neck" joint (no COCO-17 equivalent), reorder the
  remaining 17. This is a real, defensible mapping, not an invented one,
  and not silently discarding any COCO-17 landmark.

## 4. Planned training configuration

| Setting | Planned value | Rationale |
|---|---|---|
| `epochs` | 30-50 (starting point, not final) | Small dataset + transfer learning from a COCO-pretrained backbone typically converges (or overfits) well before 100 epochs; will be tuned empirically against a validation-loss curve once real training starts, not guessed further in advance |
| `imgsz` | 640 | Matches COCO-Pose's own training resolution and this project's existing inference resolution — no reason to deviate without evidence |
| `batch` | 8-16 (CPU-appropriate, tuned empirically at training time against actual available RAM — 16 GB total, ~6.8 GB historically free per `docs/PROJECT_BLUEPRINT.md`) | Larger batches trade RAM for fewer, more stable gradient steps; on this hardware, batch size will likely be constrained downward from Ultralytics' GPU-oriented defaults |
| `optimizer` | Ultralytics default (`auto` → typically SGD or AdamW depending on dataset size heuristics) | Not overridden without a specific observed convergence problem |
| `augmentation` | Ultralytics defaults (mosaic, flip, HSV jitter), with `flip_idx` respected for correct left/right keypoint swapping | Standard for small-dataset fine-tuning; `close_mosaic` in the final epochs (Ultralytics default behavior) to stabilize convergence |
| `device` | `cpu` | No NVIDIA GPU (`docs/PROJECT_BLUEPRINT.md`) |
| `early stopping` | `patience=15-20` (Ultralytics default is 50; likely shortened given the small dataset's faster expected convergence/overfitting risk) | Avoids wasting CPU time past the point of improvement; exact value to be set from the loss curve, not guessed |
| `checkpoint strategy` | Save `best.pt` (lowest validation loss) and `last.pt`; store under `models/trained/`, gitignored per existing `.gitignore` convention | Matches existing `models/trained/.gitkeep` scaffolding already in the repo |
| `train/val/test separation` | Session-level split of MM-Fit's 21 sessions (roughly 60/20/20 by session, exact assignment TBD in Phase 4B — `docs/CUSTOM_DATASET_DECISION.md` §10), never a single session's frames split across roles | Session-level (not frame-level) splitting avoids near-duplicate-frame leakage between roles, since consecutive frames within one continuous recording are highly similar |

## 5. CPU training feasibility — analytical estimate, NOT measured

**No `model.train()` pilot was run this phase**, per §0. The estimate below
is extrapolated from real numbers this phase DID measure
(`notebooks/07_model_baseline_evaluation.ipynb`: `yolo26n-pose` CPU
inference throughput on this exact machine) plus a standard, commonly-cited
rule of thumb for training-vs-inference cost — **explicitly an estimate,
not a benchmark.**

- Measured (real): CPU inference-only forward pass throughput for
  `yolo26n-pose` at `imgsz=640` on this machine — see
  `evidence/phase_04_model/baseline_metrics.json` for the exact value from
  the real val2017 run (`docs/PHASE_04A_RESULTS.md` §Baseline reports the
  precise figure).
- Standard estimate: a training step (forward + backward + optimizer
  update) commonly costs roughly 2-4x a forward-only inference pass for
  CNN-style detectors on CPU, before accounting for data augmentation
  overhead (mosaic augmentation in particular is CPU-bound and can
  dominate wall-clock time at small batch sizes).
- **Rough order-of-magnitude estimate only:** MM-Fit's squat-labeled frame
  ranges span ~38,876 raw frames (§2) — the actual training set will be a
  SAMPLED subset of this (not every frame; sampling avoids near-duplicate
  frames dominating training and directly bounds training time), likely on
  the order of a few thousand images depending on the sampling interval
  chosen in Phase 4B. For a dataset in the low thousands of images, batch
  size 8-16, 30-50 epochs, this suggests a wall-clock range on the
  order of **several hours to a day or more** on this CPU-only machine — wide
  because augmentation overhead and actual convergence epoch count are
  both unknowns until a real run happens. **This range should not be
  treated as a commitment or a validated figure** — it exists only to
  answer "is this feasible at all on this hardware" (yes, plausibly,
  within a single development session or overnight) vs. "is this
  GPU-scale training" (no).
- **RAM constraint:** 16 GB total, historically ~6.8 GB free
  (`docs/PROJECT_BLUEPRINT.md`) — batch size and worker-process count for
  data loading will need to be kept conservative; this is a real, binding
  constraint, not a theoretical one.

**If, once real training begins, this estimate proves badly wrong (e.g.
multi-day per configuration), the documented fallback is:** reduce
`imgsz` (e.g. 512 or 416), reduce dataset size further via a stricter
squat-only filter, or reduce epoch count with more aggressive early
stopping — not moving training to an unavailable GPU, and not silently
abandoning the CPU-only constraint established in Phase 0.

## 6. Experiment design — baseline vs. custom, once both exist

**Question this experiment must answer:** did fine-tuning on real squat
data improve performance on the target task, relative to the pretrained
baseline established this phase?

- **Baseline:** pretrained `yolo26n-pose`, evaluated in this phase on
  COCO-Pose `val2017` (general pose accuracy) — see
  `docs/PHASE_04A_RESULTS.md`.
- **Custom:** fine-tuned `yolo26n-pose` (once trained), evaluated on:
  1. The SAME COCO-Pose `val2017` split (sanity check — fine-tuning on a
     small squat dataset should not catastrophically degrade general pose
     accuracy; a large drop here would indicate overfitting/forgetting).
  2. A held-out split of the squat-specific dataset itself, **never seen
     during training** — this is the metric that actually answers the
     experiment's question, and it does not exist yet (blocked on §1).
- **What must NOT happen:** evaluating the custom model only on training
  images, or only on COCO (which contains no squat-specific signal to
  measure improvement on) — either would misrepresent whether fine-tuning
  helped the actual target task.

## 7. Reproducibility requirements (for when training actually happens)

Per `docs/PHASE_04A_RESULTS.md`'s experiment-manifest pattern
(`evidence/phase_04_model/experiment_manifest.json`, already established
this phase for the baseline run): any future training run must log
dataset version/source, exact package versions, full training
configuration, random seed (Ultralytics supports `seed=` for
reproducibility), split file references, timestamp, hardware, and the
exact command/config used — before results are reported as evidence.

## 8. Success / failure criteria (defined before training, not after)

- **SUCCESS:** the fine-tuned model improves Pose mAP50 and/or mAP50-95 on
  the held-out squat-specific test split relative to the pretrained
  baseline (`docs/PHASE_04A_RESULTS.md` §8: Pose mAP50=0.8258,
  mAP50-95=0.5694 on COCO-Pose val2017 — the squat-specific baseline
  number to actually compare against will itself need to be measured
  first, since COCO-Pose val2017 is not squat-specific), without an
  unacceptable regression on the COCO-Pose sanity check (§6.1) — a
  specific regression threshold is not fixed in advance beyond "not
  catastrophic," to be judged against the actual observed numbers rather
  than an arbitrary pre-committed cutoff that real data might make
  nonsensical.
- **NEUTRAL:** performance on the held-out squat-specific test split is
  statistically indistinguishable from (or trivially different than) the
  baseline — a legitimate, reportable outcome, not a failure to hide.
- **FAILURE:** the fine-tuned model performs WORSE on the held-out
  squat-specific test split than the pretrained baseline, and/or shows a
  large regression on the COCO-Pose sanity check (catastrophic
  forgetting). **A negative result, honestly documented with real numbers
  and a real failure analysis, is an acceptable Phase 4B outcome** — this
  plan does not guarantee improvement, and will not be presented as if it
  guarantees one.

## 9. Explicit non-claims

- No training has occurred. `models/trained/` remains empty (`.gitkeep`
  only) as of this document.
- No epoch count, batch size, or runtime above is a measured result —
  every number in §4-5 is a plan or an estimate, labeled as such.
- Deliverable 4 (15 points) remains **NOT STARTED** — see
  `docs/CAPSTONE_MAPPING.md`.
