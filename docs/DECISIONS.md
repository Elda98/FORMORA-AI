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

## 2026-08-19 — D006: Python virtual environment on D:, never install into the global/system Python

**Decision:** Created `.venv` inside `D:\FORMORA AI` for all project Python
dependencies. All `pip install` commands for this project target that venv.

**Why:** Attempting to `pip install ultralytics pandas matplotlib` into the
global Python (installed on `C:`) failed with `OSError: [Errno 28] No space
left on device` — `C:` was reported at 0 bytes free (120GB/120GB used).
Confirmed with the user before acting (see conversation) rather than
deleting anything on `C:` to free space. A venv on `D:` (541GB free)
sidesteps the problem entirely without touching the user's system drive.

**Consequence:** Ultralytics' own settings (`weights_dir`, `datasets_dir`,
`runs_dir`, normally under the user's `AppData` on `C:`) were also
explicitly redirected to `D:\FORMORA AI\...` paths to prevent the same
failure recurring the first time a model/dataset download is triggered. Its
tiny `settings.json` itself still lives under `C:\Users\...\AppData\Roaming`
(a few bytes — the only thing that still touches `C:`, and unavoidable
since Ultralytics hard-codes that location for the settings file itself).

---

## 2026-08-19 — D007: yolo26n-pose as the Phase 1 baseline pose model

**Decision:** Use Ultralytics' official pretrained `yolo26n-pose.pt` as the
pose model for Phase 1 (and as the transfer-learning base for later custom
training), rather than an older generation (e.g. YOLOv8-pose, YOLO11-pose)
or a larger size variant.

**Why:** Inspecting the installed Ultralytics version (8.4.122) showed
YOLO26 is the newest bundled model generation (`ultralytics/cfg/models/26/`).
Its `n` (nano) scale is the smallest official pose variant (~3.68M
parameters as loaded, 10.7 GFLOPs at config), appropriate for the CPU-only
constraint (D001). Keypoint layout is COCO-17 `[17, 3]` (x, y, visibility),
verified directly against the `kpt_names` block of the Ultralytics-bundled
`coco-pose.yaml` rather than assumed from memory.

**Consequence:** If Phase 1/2 CPU performance or accuracy proves
insufficient, the next size up (`yolo26s-pose`) is a documented, easy
substitution — the model is fully config-driven via `PoseConfig.model_path`
(`cv_engine/formora_cv/config/settings.py`), not hard-coded elsewhere.

---

## 2026-08-19 — D008: ByteTrack (not BoT-SORT) for video tracking, `largest_bbox` for primary-person selection

**Decision:** Use Ultralytics' bundled `bytetrack.yaml` tracker config for
video tracking, called via `model.track(..., persist=True)` once per
OpenCV-read frame. For selecting which detected person is the "primary"
subject when multiple people appear in frame, default to
`largest_bbox` (the person with the largest bounding-box area).

**Why (tracker):** ByteTrack is motion-only (IoU + Kalman-filter based) and
does not load/run an appearance re-identification model, making it
noticeably cheaper on CPU than BoT-SORT (which can optionally use a ReID
model). For a single-user home-workout use case this tradeoff is
appropriate — global appearance re-identification across long occlusions
isn't a core requirement yet.

**Why (primary-person selection):** FORMORA's MVP analyzes one user
filming themselves; that person is expected to be the largest, closest-to-
camera subject in frame, which is a more robust heuristic than raw
detection confidence (confidence can be high for a small, clear background
person too). Configurable to `highest_confidence` via `PoseConfig` if this
assumption doesn't hold for a given setup — see
`cv_engine/formora_cv/inference/keypoints.py::select_primary_person`.

**Consequence (observed, Phase 1):** On the primary Phase 1 test video
(`squat_demo_proper_form.webm`), ByteTrack assigned 9 different track IDs
to the primary subject over 1,579 processed frames (254 of which had zero
detections — the clip's framing is inconsistent, often cropping to
feet/legs only). On a cleaner clip (`squat_kettlebell_goblet.webm`, 576
frames), tracking was perfectly stable (1 track ID for the entire clip).
This is documented honestly in `docs/PHASE_01_RESULTS.md` rather than
hidden — real tracking quality depends heavily on framing/occlusion, and
this is useful signal for selecting/recording better evaluation footage in
later phases.

---

## 2026-08-19 — D009: Directional state machine, not angle-threshold-only classification

**Decision:** The squat phase for an ambiguous mid-range knee angle is
determined by the CURRENT confirmed state (STANDING→ambiguous means
DESCENDING; BOTTOM→ambiguous means ASCENDING), not by the angle value in
isolation. Combined with hysteresis (N consecutive frames must agree before
a transition commits).

**Why:** A single "which zone is this angle in" classifier can't
distinguish someone descending from someone ascending through the same
angle range, and is far more vulnerable to single-frame noise. Directional
state + hysteresis makes "one low-angle frame" harmless by construction.

**Consequence:** The state machine needs explicit UNKNOWN handling for
startup and signal-loss, since "directional" logic has no direction to
reference before the first confirmed state exists — see D010.

---

## 2026-08-19 — D010: Ambiguous initial angle stays UNKNOWN, never guessed as STANDING

**Decision:** When the state machine has no prior confirmed state (first
usable frame, or recovering after a long signal gap), an angle that is
neither clearly standing nor clearly at the bottom leaves the machine in
UNKNOWN — re-attempting classification every subsequent frame — rather
than defaulting to STANDING.

**Why:** The first implementation defaulted anything-not-bottom to
STANDING. Real video (`squat_kettlebell_racked_side.webm`, which opens with
the subject bending down to pick up a kettlebell) immediately exposed this
as wrong: the ambiguous opening angle got misclassified as an instant
"STANDING" baseline, and the state machine then read the ongoing pickup
motion as the start of a repetition, corrupting its recorded boundaries.
Caught by actually running the pipeline end-to-end on real video and
checking output plausibility — not by code review alone. See
`docs/PHASE_02_RESULTS.md` §Known bug fixed.

**Consequence:** A clip that never reaches a clearly standing or clearly
bottom angle would never initialize — a known, accepted edge case (not
encountered in real evaluation data yet).

---

## 2026-08-19 — D011: `min_consecutive_frames_for_transition` calibrated from jitter-vs-threshold-gap, not phase dwell time

**Decision:** The hysteresis parameter (3 frames) was set by comparing the
smoothed signal's per-frame jitter (~1.4°) against the gap between the
standing/bottom thresholds (~123° after D012's correction) — not from how
long a real squat phase lasts once entered (17 frames, measured from real
data but describing a different thing).

**Why:** An early pass conflated "how long does BOTTOM last once reached"
(phase dwell duration) with "how many frames are needed to confirm a
transition is real, not noise" (hysteresis). Using the 17-frame dwell
figure for hysteresis would have made the state machine ignore the first
~0.5s of every real phase change for no accuracy benefit. Caught and
corrected within the same calibration notebook pass, before it reached
code — see `docs/SQUAT_CALIBRATION.md` §Hysteresis for the full reasoning.

**Consequence:** The 17-frame dwell-time figure was kept as a separate,
documented data point (potentially useful for a future minimum-rep-duration
sanity check) rather than discarded — it just isn't hysteresis evidence.

---

## 2026-08-19 — D012: `standing_knee_angle_deg` validated against the actual rep counter output, not just signal percentiles

**Decision:** The initial threshold proposal (178.0°, the smoothed signal's
90th percentile) was replaced with 165.0°, chosen by grid-searching
candidate values directly against `RepCounter`'s output on both real
calibration videos, after the percentile-based value produced only 2 of 6
real reps when actually run through the sequential state machine.

**Why:** 178.0° looked reasonable as a descriptive statistic but sat
*inside* the tight standing-angle cluster (which has real ~1.4°/frame
jitter from natural sway), so ordinary standing sway routinely dipped below
it for long enough to falsely trigger DESCENDING. A percentile of a signal
describes its distribution; it does not by itself validate correct
behavior in a stateful, hysteresis-gated sequential classifier — that
requires actually running the classifier and checking the result. Every
value from 150-170° recovered full ground truth (6/6 and 2/2); 165° was
chosen from the middle of that range for margin, not from another
untested percentile guess.

**Consequence:** Future threshold calibration for this project should
include this validation step (run the real pipeline, check against ground
truth) as standard practice, not treat a percentile-based proposal as
final until it clears that check. Documented in full, including the
grid-search evidence, in `docs/SQUAT_CALIBRATION.md`.

---

## 2026-08-19 — D013: Primary-person track continuity added on top of Phase 1's per-frame selection

**Decision:** `PrimaryTrackSelector` prefers the previously-established
track ID across frames (even over a currently-larger competing detection),
holds through brief gaps up to `max_invalid_frame_gap` frames before
falling back to largest-bbox re-selection, and explicitly flags when a
fallback switch occurs.

**Why:** Phase 1's `select_primary_person` runs independently every frame
with no memory — nothing stops it from silently switching to a different
person mid-video if someone else becomes the largest detection. For rep
counting, that would blend two different people's movement into one
session's data, which is worse than briefly losing track. Per the Phase 2
brief's explicit requirement: don't silently count random people; mark
analysis as uncertain instead; preserve continuity where safe.

**Consequence:** `RepCounter` drops (never counts) any rep that was in
progress when the underlying signal goes UNKNOWN, and exposes
`dropped_incomplete_reps`/`unknown_frame_count` for transparency rather
than silently under- or over-counting.

---

## 2026-08-19 — D014: Rep-level metadata is technical only — no form judgment

**Decision:** `RepRecord` exposes only measurable fields (duration, min
knee angle, max depth signal, average confidence, and technical issue
flags like `low_average_confidence`). `movement_quality_signal` is
`"normal"`/`"flagged"`, describing measurement reliability — never "good
form," "bad form," "safe," "unsafe," or any medical/clinical claim.

**Why:** Explicit Phase 2 scope boundary (see project brief §19 and
`docs/CAPSTONE_MAPPING.md`) — form scoring is a distinct, later phase's
responsibility, and mixing technical-quality signals with exercise-quality
judgments in the same field would make that boundary hard to enforce
later.

**Consequence:** The future Form Analyzer phase consumes `RepRecord` as
its input contract without needing to change Phase 2's code — only add a
new module that interprets these technical fields.

---

## 2026-08-19 — D015: `session/` built in Phase 3 to expose a typed per-frame trace

**Decision:** Built `cv_engine/formora_cv/session/` (`FrameSample`,
`SessionRawData`, `run_squat_session()`) in Phase 3 by extracting
`notebooks/04_squat_rep_counting.ipynb`'s inline video-processing loop —
earlier than originally planned (`docs/ARCHITECTURE.md` had it as a later,
API-facing module).

**Why:** Phase 3's form metrics (knee-alignment trajectory within a rep,
torso range across a rep) need the per-frame signal history, not just
Phase 2's per-rep `RepRecord` summary. That per-frame data already existed
transiently inside notebook 04's loop but was never exposed as a reusable
artifact. Extracting it verbatim (no behavior change) avoids duplicating
the loop a second time in notebook 05.

**Consequence:** Verified behavior-preserving via a regression test
(`test_run_squat_session_real_video_matches_known_rep_count`) — the
extracted function reproduces Phase 2's exact 2-rep result on
`squat_kettlebell_goblet.webm`.

---

## 2026-08-19 — D016: Form analysis lives in a new top-level `form/` module, not inside `exercises/squat/`

**Decision:** `rules.py`/`scoring.py`/`feedback.py` — originally sketched
in `docs/ARCHITECTURE.md` §3.4 as living inside `exercises/squat/` — were
built instead as a new top-level `cv_engine/formora_cv/form/` module.

**Why:** `exercises/squat/`'s job is recognizing *what movement happened*
(phase, rep boundaries) — exercise-specific by nature. Form analysis's
MEASUREMENT→RULE→SCORE→FEEDBACK pipeline structure (validity gating,
threshold rules, fair weighted scoring, prioritized feedback) is largely
exercise-agnostic; only the metric *definitions* inside `form/metrics.py`
are squat-specific. Separating them means a future second exercise
(push-up, etc.) only needs its own state machine/rep counter — it can
reuse `form/`'s rule/score/feedback machinery by adding new metric
functions, not rebuilding the whole layer.

**Consequence:** `docs/ARCHITECTURE.md` §3.4/§3.4a updated to reflect this
as a deliberate revision of the original plan, not an inconsistency.

---

## 2026-08-19 — D017: Depth/torso thresholds corrected after checking placeholders against real data

**Decision:** Two Phase 3 threshold placeholders were replaced after
running real data through them revealed they were uninformative or
miscalibrated: `depth_target_knee_angle_deg` (100° → 40°) and
`torso_control_good_tolerance_deg` (15° → 30°).

**Why:** The 100° depth placeholder was looser than Phase 2's own
rep-counting cutoff (42°), so every counted rep trivially satisfied it —
unable to ever flag a real depth issue. The 15° torso placeholder flagged
100% of real reps, revealed on inspection to be uninformed by the specific
exercise's real kinematics (a racked/held-weight squat inherently involves
more torso lean than bodyweight) rather than evidence of poor control.
Both were caught by the same discipline established in Phase 2
(`docs/SQUAT_CALIBRATION.md`'s corrections): propose from data, then
validate the proposal actually produces sensible output before trusting
it.

**Consequence:** See `docs/FORM_CALIBRATION.md` Part C for the full
evidence and reasoning, including the disclosed limitation that both
corrected thresholds are calibrated only against real GOOD examples — no
real negative (genuinely poor depth/torso) example exists yet to confirm
they also correctly catch a real bad case.

---

## 2026-08-19 — D018: Symmetry disagreement documented, not patched reactively

**Decision:** When the real goblet-squat session's symmetry metric
produced implausibly large values (43-44°, versus 4-7° for the other
session) despite passing the `MetricValidity` data-sufficiency gate, the
response was to document this as a disclosed limitation
(`docs/FORM_ERROR_ANALYSIS.md`) rather than immediately retuning
`symmetry_min_dual_side_fraction` or adding a new gate.

**Why:** Two data points (one video's 2 reps) is not enough evidence to
safely recalibrate a validity gate without risking overfitting to this
specific pair of videos. The gate itself (dual-side visibility) worked
exactly as designed — the deeper issue (camera-perspective foreshortening
making a technically-visible far leg's angle unreliable) is a different,
not-yet-solved problem that needs more real data to address properly.

**Consequence:** `symmetry_good_tolerance_deg`/`symmetry_min_dual_side_fraction`
remain unchanged placeholders. The manual ground-truth review
(`data/evaluation/form_ground_truth.csv`) overrides the system's symmetry
label for these 2 reps to NOT_ASSESSABLE with an explicit reviewer note —
a real, disclosed disagreement used as genuine evaluation signal rather
than smoothed over.

**Superseded (2026-08-20, see D019):** "documented, not patched" was
reasonable while this was believed to be a disclosed-but-inert limitation.
An independent audit reframed it correctly: the system was surfacing the
unreliable 44° value as the session's `PRIMARY_FOCUS` user-facing warning
— a real false-positive, not just a footnote. D019 adds a structural gate
rather than continuing to only document the issue.

---

## 2026-08-20 — D019: Corrective pass — calibration shipping gap, symmetry false-positive gate, Form Score evidence gate

**Decision:** Following an independent audit of Phase 3, three fixes were
made: (1) `DEFAULT_FORM_CONFIG` now holds the calibrated threshold values
directly, replacing the notebook-local `CALIBRATED_CONFIG` object that
D017's corrections had actually only ever been applied to; (2) a new
`FormConfig.symmetry_camera_view_reliable` flag (default `False`) gates
symmetry `NOT_ASSESSABLE` on this project's side/near-side camera view,
superseding D018's "document, don't patch" stance now that the issue was
understood as an active false-positive risk rather than an inert one; (3)
a new `FormConfig.minimum_assessable_components` (default 3 of 5) gates
`form_score` to `NOT_AVAILABLE` when too few components are assessable.

**Why:** The audit found that `DEFAULT_FORM_CONFIG` — what every real
caller of `analyze_session(data)` and all 162 then-existing tests actually
used — still held the pre-calibration placeholders (`depth_target_knee_angle_deg=100`,
`torso_control_good_tolerance_deg=15`, etc.) that D017 documents as
corrected. The correction had only ever been applied inside the notebook.
Separately, the audit reframed D018: a metric passing its data-sufficiency
gate but producing an implausible value is not a disclosed footnote if the
system still presents that value as its top user-facing warning — which is
exactly what happened on the goblet video (PRIMARY_FOCUS = the 44° symmetry
warning). And a `form_score` computed from as little as one assessable
component carries the same apparent 0-100 authority as one computed from
five, which overstates how much evidence actually backs the number.

**Consequence:** No new symmetry algorithm was introduced (deliberately —
see D018's original reasoning, which still holds for the measurement
itself); the fix is a stricter gate, not a redesign. The notebook was
re-executed clean against the corrected code; real results changed as a
direct, expected consequence — the goblet session's Form Score moved from
66.4 to 88.5 (symmetry excluded rather than scored 0), and its
PRIMARY_FOCUS changed from the symmetry warning to the torso-control one.
19 regression tests were added to prevent all three issues from silently
reoccurring. Full writeup: `docs/PHASE_03_RESULTS.md` §17.

---

## 2026-08-20 — D020: COCO-Pose val2017 selected as the Phase 4A baseline-evaluation dataset, not the blocked squat-specific candidates

**Decision:** `model.val()` for the pretrained-baseline evaluation
(Deliverable 3) was run against COCO-Pose `val2017` (2,346 images), not
against Exercise-Pose/SquatDetect.

**Why:** Exercise-Pose and SquatDetect — the selected squat-specific
training-dataset candidates — cannot be downloaded without a Roboflow
account/API key this environment does not have (see D021). COCO-Pose,
by contrast, is fully verified, natively COCO-17-compatible, and directly
downloadable with no authentication. Running the baseline against it now
still produces real, useful evidence (general pose accuracy of the exact
checkpoint FORMORA deploys) rather than waiting on an external blocker to
produce no evidence at all this phase.

**Consequence:** The Phase 4A baseline (`docs/PHASE_04A_RESULTS.md` §8) is
explicitly a general-pose baseline, not a squat-specific one. A
squat-specific validation pass remains required before Deliverable 3 can
be considered complete, and is documented as open work, not silently
substituted for by the COCO-Pose numbers.

---

## 2026-08-20 — D021: Custom training blocked on Roboflow account access; not worked around

**Decision:** Deliverable 4 (Custom Training) was not started this phase.
No attempt was made to bypass the Roboflow authentication requirement
(e.g., scraping, using an unofficial API, or substituting a different,
less-verified dataset purely to have "something" to train on).

**Why:** This project's standing rule ("do not download or train on a
dataset until license and format are checked") requires confirming the
exact keypoint schema and split composition before training — neither is
verifiable for Exercise-Pose/SquatDetect without actually downloading them,
and Roboflow requires an account/API key to do so even for CC-licensed
public datasets. Creating an account is a real-world action requiring a
human email address; not something to do silently on the user's behalf.

**Consequence:** `docs/CUSTOM_TRAINING_PLAN.md` documents the full planned
configuration so that, once the blocker is resolved, training can start
immediately without re-deriving the plan — but the plan is explicitly
labeled as unexecuted throughout. See `docs/DATASET_AUDIT.md` §8 for the
exact next step.

---

## 2026-08-20 — D022: MM-Fit video acquired via targeted remote seeking, not a sequential 39 GB download

**Decision:** Phase 4B did not perform a sequential download of MM-Fit's
full ~39 GB RGB video archive. Instead, `scripts/prepare_mmfit_dataset.py`
uses `ffmpeg`'s HTTP-range-request-based remote seeking to fetch only the
byte ranges covering each of the 64 real, labeled squat sets directly from
Zenodo — one `ffmpeg` seek+decode call per set (64 total), not per session
and not for the full ~39 GB.

**Why:** Real throughput from this environment to Zenodo's video host was
measured directly (not assumed) before committing to any download
strategy: a 50 MB range-request sample took 30.0s (≈0.8 MB/s); a 3-way
parallel test reached ≈1.35 MB/s aggregate. At those measured rates, a
full sequential 39 GB download would take on the order of 8-13+ hours —
mostly wasted, since only ~38,876 of a session's ~70,000 raw frames are
squat-labeled at all. A live test confirmed `ffmpeg` can seek accurately
into the remote MP4 (a frame extracted at the exact timestamp corresponding
to a labeled squat set showed a real person genuinely mid-squat) well
before committing to the full pipeline.

**Consequence:** This is the SAME real, required video data — fetched
precisely rather than downloaded wastefully. No full per-session video
file exists on disk; only the sampled JPEG frames actually used for
training are stored, in `data/datasets/mmfit/processed/images/`. If a
future phase needs the full raw video for a different purpose, that
remains separately, directly downloadable (already verified in Phase 4A.5)
— this decision does not foreclose that, it just doesn't do it
speculatively.

---

## 2026-08-20 — D023: MMFIT_CUSTOM_V1 training halted at epoch 1/40 for submission deadline

**Decision:** Under a compressed (~2 hour) submission deadline, the
`MMFIT_CUSTOM_V1` training run (started against the fully verified,
validated MM-Fit dataset) was intentionally terminated while still within
epoch 1 of its planned 40, before any checkpoint had been saved, rather
than left running or artificially cut short mid-checkpoint.

**Why:** Real measured per-iteration throughput on the actual prepared
dataset (~3.3-5.5s/it, 114 it/epoch) projected ~7-9 min/epoch and
therefore ~4.7-6 hours for the full run — consistent with, not
contradicting, the CPU-feasibility estimate already on record
(`docs/CUSTOM_TRAINING_PLAN.md` §5), but incompatible with the compressed
deadline. Priority was explicitly re-ordered toward a complete, runnable,
demonstrable submission (working API + frontend on the pretrained model)
over an unfinished training run that would produce no usable artifact
either way before the deadline.

**Consequence:** No custom-trained checkpoint exists (`docs/PHASE_04B_TRAINING_RESULTS.md`).
The dataset-preparation work remains fully valid and reusable for a
future, properly time-budgeted training attempt. Deliverable 4 remains
NOT COMPLETE and is reported as such, not disguised by the real progress
made elsewhere this phase.

---

## 2026-08-20 — D024: Backend/frontend built without a custom-trained model, and without Next.js

**Decision:** The FastAPI backend and frontend were built and verified to
serve the PRETRAINED `yolo26n-pose` checkpoint (the only one that exists
— see D023), not a custom-trained one. The frontend was built as a
single, dependency-free static HTML/CSS/JS page served directly by
FastAPI, not the Next.js stack `docs/PROJECT_BLUEPRINT.md` originally
specified.

**Why:** Deployment/API/frontend deliverables do not require a
custom-trained model — the pretrained model, already proven to work
correctly through the entire pipeline (Phases 1-3), is a legitimate thing
to deploy and demo. A Next.js build would require an `npm install` of a
large dependency tree under real, measured bandwidth constraints in this
environment (~0.8-1.5 MB/s, established in Phase 4B) — a real risk to a
2-hour deadline that a dependency-free static page avoids entirely, with
no loss of visual quality (achieved through CSS alone).

**Consequence:** `docs/PROJECT_BLUEPRINT.md`'s Next.js plan is not
followed for this submission. If a richer frontend framework is wanted
later, this static page can be replaced without touching the backend API
contract it consumes.

---

## Deferred decisions (explicitly NOT made yet)

These are intentionally left open until the relevant phase, and must not be
treated as decided:

- **Final squat state-machine angle thresholds** — deferred to Phase 3,
  pending calibration against real recorded footage (see
  `docs/PROJECT_BLUEPRINT.md` §5.3).
- **Final training dataset selection** — Exercise-Pose (primary) +
  SquatDetect (secondary) are the leading candidates as of Phase 4A
  (`docs/DATASET_AUDIT.md`), with license/image-count now directly
  verified — but final selection remains deferred until keypoint schema
  and split composition are confirmed, which requires downloading them,
  which requires a Roboflow account/API key not available as of Phase 4A
  (D021).
- **UI accent color and exact typography** — deferred to frontend
  implementation (Phase 9); `docs/UI_UX_DIRECTION.md` sets direction only.
- **ONNX export as a hard requirement vs. best-effort** — deployment
  deliverable is only 5 points; native PyTorch/FastAPI serving is the
  primary target, ONNX is attempted but not guaranteed if it proves time-
  costly relative to its point value.
