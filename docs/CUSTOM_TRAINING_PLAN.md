# FORMORA AI — Custom Training Plan (Deliverable 4)

Status: Phase 4A — **PLANNED SETTINGS ONLY. No training has occurred.**
`model.train()` was not called anywhere in this phase, including as a
pilot — Phase 4A's own absolute rule ("do NOT call `model.train()`") was
read as applying without exception, so even CPU-feasibility estimation
below is analytical/extrapolated from measured inference speed, not from
an executed training run. Last updated: 2026-08-20.

---

## 1. Current blocker (restated from `docs/DATASET_AUDIT.md` §8)

This entire plan is **provisional on dataset access**. Exercise-Pose (602
images, squat/pushup/pullup, CC BY 4.0) and SquatDetect (194 images,
squat-focused, CC BY 4.0) are the selected primary/secondary candidates,
re-verified this phase (license and image counts directly confirmed via
live page fetch — see `docs/DATASET_AUDIT.md` §3.2-3.3), but **neither can
be downloaded without a Roboflow account and API key**, which this
environment does not have. Everything below describes what WOULD be done
once that blocker is resolved — none of it has been executed.

## 2. Selected dataset (planned)

- **Primary:** Exercise-Pose — 602 images, classes `pullup`/`pushup`/`squat`
  (only the `squat`-labeled subset is directly relevant; the other two
  classes would need to be filtered out or handled as negative/background
  examples — exact subset size not yet known, since the dataset has not
  been downloaded).
- **Secondary:** SquatDetect — 194 images, single class, squat-focused
  project scope.
- **Combined theoretical ceiling:** ≤796 images if every Exercise-Pose
  image were squat-labeled (it is not — `squat` is 1 of 3 classes, so the
  real usable count is smaller and currently **UNVERIFIED**).
- **Expected annotation format:** Roboflow YOLO-Pose export — normalized
  `class x y w h kpt1_x kpt1_y kpt1_v ...` per `docs/DATASET_AUDIT.md` §4.
  **Not confirmed compatible with COCO-17 yet** — keypoint schema is the
  single largest open technical unknown (§3).

## 3. Model and pretrained checkpoint

- **Model:** `yolo26n-pose` — same architecture already deployed in the
  product pipeline (`models/pretrained/yolo26n-pose.pt`). No architecture
  change planned without evidence forcing one (per the audit's explicit
  instruction).
- **Starting weights:** the existing pretrained checkpoint (COCO-Pose
  weights), fine-tuned — not trained from scratch. This is the only
  defensible choice given CPU-only hardware and a dataset in the low
  hundreds of images (§5).
- **Keypoint schema decision (from `docs/DATASET_AUDIT.md` §5):** preserve
  COCO-17 unless the downloaded dataset proves incompatible. If
  Exercise-Pose/SquatDetect use a custom skeleton with a clean COCO-17
  mapping, only the mapped subset would be used for fine-tuning; if no
  clean mapping exists, this plan would need to change to either a
  custom `kpt_shape` model or be abandoned in favor of a different
  dataset — **not decided yet, pending real inspection.**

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
| `train/val/test separation` | Roboflow-provided split if present and leakage-audited (`docs/DATASET_AUDIT.md` §6); if absent or found to leak, a fresh 70/15/15 split would need to be constructed manually, video-aware (no two frames from the same source clip in different splits) | Not yet possible to specify exactly — split sizes are themselves unverified (§8 blocker) |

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
- **Rough order-of-magnitude estimate only:** for a ~600-800 image dataset,
  batch size 8-16, 30-50 epochs, this suggests a wall-clock range on the
  order of **low hours to roughly a day** on this CPU-only machine — wide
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

## 8. Explicit non-claims

- No training has occurred. `models/trained/` remains empty (`.gitkeep`
  only) as of this document.
- No epoch count, batch size, or runtime above is a measured result —
  every number in §4-5 is a plan or an estimate, labeled as such.
- Deliverable 4 (15 points) remains **NOT STARTED** — see
  `docs/CAPSTONE_MAPPING.md`.
