# FORMORA AI — Squat Calibration Protocol & Results

Status: Protocol defined; first real calibration experiment executed
2026-08-19 (Phase 2) against `notebooks/03_squat_geometry.ipynb`.

This is a **technical project calibration protocol**, not medical or
clinical guidance. It exists to produce a consistent testing environment so
threshold values (state-machine angles, smoothing window, hysteresis) can
be derived from real, comparable data rather than guessed.

---

## Part A — Calibration Protocol (for acquiring/recording future test video)

Any video used to calibrate or evaluate the squat movement engine should
satisfy, in priority order:

1. **Single person** in frame throughout — no bystanders large enough to
   be mistaken for the primary subject.
2. **Full body visible** — head to feet, in frame for the entire clip.
3. **Side view or near-side (≤45°) view.** 2D knee/hip angle measurement
   degrades under foreshortening; a front-on view (as Phase 1 found with
   the CDC half-squat video) makes joint angles ambiguous. Side-on is
   preferred.
4. **Stable, fixed camera.** No panning, zooming, or cuts to close-ups —
   Phase 1's `squat_demo_proper_form.webm` failure (inconsistent framing,
   frequent close-ups on feet) is the cautionary example this rule exists
   to prevent.
5. **Feet, hips, knees, and shoulders all visible** for the full range of
   motion (standing through the bottom of the squat).
6. **Adequate, even lighting.** Backlit/silhouette footage (as with this
   phase's primary video — see Part B) is tolerable since edges stay sharp,
   but is noted as a limitation, not a preference.
7. **Multiple complete squat cycles** (5+ preferred) — a single rep or two
   is insufficient to calibrate rep-boundary thresholds or evaluate a rep
   counter meaningfully.
8. **Minimal occlusion** — loose clothing, held equipment, or camera angle
   should not regularly hide the hip/knee/ankle/shoulder keypoints.

### Verification step (mandatory, learned the hard way in Phase 1)

**Never rely on a video's title or description alone.** Before committing
to a video as a calibration source, extract and visually review a sample
grid of frames spanning the full clip (see the frame-sampling approach used
in this session — `ffmpeg -vf "select='not(mod(n\,N))'"` at a stride that
yields ~30-80 samples, arranged into a contact-sheet image). Only proceed
once framing, single-person status, and camera stability are visually
confirmed.

### Source requirements

Video must come from a source with clearly documented usage rights (see
`docs/MEDIA_RESEARCH.md`) — Wikimedia Commons (CC BY / CC BY-SA / Public
Domain) is the primary source used so far. No random/copyrighted YouTube
downloads. No fabricated or synthetic footage presented as real.

---

## Part B — Calibration Experiment (executed, real data)

### Videos used

| Role | File | Source | License | Duration | Confirmed via frame review |
|---|---|---|---|---|---|
| Primary | `squat_kettlebell_racked_side.webm` | Wikimedia Commons (Taco Fleur/Cavemantraining) | CC BY-SA 4.0 | 50.9s, 640×480, 30fps | Yes — side view, single person, full body, stable camera, 6 full-depth reps visible |
| Cross-check | `squat_kettlebell_goblet.webm` | Wikimedia Commons (same creator) | CC BY-SA 4.0 | 23.0s, 640×480, 25fps | Yes — confirmed in Phase 1, re-confirmed here |

Both acquired from Wikimedia Commons per the documented method in
`docs/MEDIA_RESEARCH.md`. Full per-asset metadata in
`data/media/metadata/video_manifest.md`.

**Why the Phase 1 videos weren't reused as primary:** `squat_demo_proper_form.webm`
was already known (Phase 1) to have inconsistent framing. `squat_half_squat_cdc.webm`
is front-facing (poor for 2D angle measurement) and, on frame-grid review
this phase, also has inconsistent/dark framing early on. Both remain in the
repo as documented negative examples, not deleted.

### Confidence distribution

Measured mean confidence across the 8 squat landmarks, per frame, on the
primary video: **mean 0.945, std 0.021, min 0.877** — every one of 1,524
detected frames classified as `GOOD` quality
(`keypoint_good_conf=0.5`, `keypoint_invalid_conf=0.15`). **No LOW_CONFIDENCE
or INVALID frames occurred on this video** — its lighting/framing is simply
clean. The GOOD/LOW_CONFIDENCE/INVALID boundary values therefore remain
carried over from Phase 1's broader observations (which did include low
confidence, e.g. occluded keypoints on a back-view image) rather than
freshly derived here. **Limitation:** a video with real partial occlusion
is still needed to validate the LOW_CONFIDENCE/INVALID boundary
specifically — noted as a Phase 3 follow-up, not silently assumed correct.

Primary-person detection rate: **1,524/1,524 frames (100%)** — no gaps.

### Smoothing window selection

Applied `MovingAverageSmoother` to the real knee-angle signal at window
sizes 1 (raw), 3, 5, 7, 9, 15. Measured jitter as mean absolute
frame-to-frame delta:

| Window | Jitter (deg/frame) |
|---|---|
| 1 (raw) | 1.71 |
| 3 | 1.44 |
| 5 | 1.37 |
| 7 | 1.33 |
| 9 | 1.30 |
| 15 | 1.26 |

**Chosen: window = 5.** Reduces jitter ~20% versus raw (1.71 → 1.37), with
clearly diminishing returns beyond it (1.37 → 1.30 → 1.26 going from 5 to 9
to 15 — each doubling of window size buys progressively less). A larger
window adds more lag against real transitions for a shrinking benefit, so 5
was picked as the point of diminishing returns, not an arbitrary default.
Full data: `evidence/phase_02_movement/smoothing_jitter_comparison.csv`.

### Proposed thresholds

| Signal | Value | Evidence | Reason | Known limitations |
|---|---|---|---|---|
| `standing_knee_angle_deg` | **178.0°** | 90th percentile of smoothed knee angle on primary video (178.2°); cross-check video's 90th pct = 177.6° (close agreement) | A high percentile (not the max) avoids one transient spike/outlier frame setting the threshold | Both source videos are athletic, full-range-of-motion demonstrations; a person with limited hip/ankle mobility may never reach as close to 180° at "standing" |
| `bottom_knee_angle_deg` | **42.0°** | 10th percentile of smoothed knee angle on primary video (42.4°) | Symmetric logic to the standing threshold, robust to outliers | Cross-check video's 10th pct was 56.6°, a real ~14° disagreement — see below |
| `smoothing_window_frames` | **5** | Jitter-vs-window comparison (table above) | Point of diminishing returns between noise reduction and added lag | Assumes ~30fps source video; a very different frame rate would need re-checking |
| `min_consecutive_frames_for_transition` | **3** | ~136° gap between the two thresholds vs. ~1.4°/frame smoothed jitter — a single noisy frame cannot plausibly cross that gap | Small, standard hysteresis value; safe because the threshold gap is huge relative to jitter | See "hysteresis correction" below — do not confuse with the 17-frame minimum bottom-phase dwell time, which measures something else |

### Threshold correction: `standing_knee_angle_deg` (178.0 → 165.0, documented honestly)

The original proposal (178.0°, the smoothed signal's 90th percentile) looked
reasonable as a descriptive statistic and produced a clean-looking plot
(`threshold_proposal.png`), but **failed when actually run through the
sequential state machine** in `notebooks/04_squat_rep_counting.ipynb`: it
recovered only 2 of the primary video's 6 real reps (and 0 of the second
video's 2).

**Root cause:** the standing knee angle isn't a single stable value — real
standing sway plus ~1.4°/frame smoothing jitter (from §Smoothing window
selection above) means the signal continuously oscillates within roughly
174-179° while genuinely standing still. A 90th-percentile threshold of
178.0° sits *inside* that oscillation band, not at its outer edge, so
ordinary standing sway routinely dipped below it for 3+ consecutive frames
— enough to satisfy the hysteresis requirement and falsely trigger a
DESCENDING transition in the middle of standing still. Plotting a
histogram of the smoothed signal confirmed this: >50% of all frames
(776/1524) fall in the single top bin (174.5-179.4°), meaning the "standing
plateau" is extremely dense and 178.0° cuts directly through it rather than
bounding it.

**Correction method:** rather than trust another percentile choice without
checking it, candidate standing thresholds from 150° to 178° were
grid-searched directly against the real rep counter's output on both
calibration videos (code in this document's evidence, reproducible via
`cv_engine/formora_cv/exercises/squat/rep_counter.py` fed the already-saved
smoothed signal from `primary_video_signals.csv` / `secondary_video_signals.csv`).
Every threshold from **150° to 170°** correctly recovered the full
ground truth (6/6 reps on the primary video, 2/2 on the second) with
well-spaced, plausible rep start times; only values above ~172° started
failing. **165.0°** was chosen from the middle of that working range,
giving margin on both sides rather than sitting at the edge of what works.

**Effect on the hysteresis parameter above:** the threshold gap used in
that reasoning was ~136° (178.0° − 42.4°, using the original proposal). With
the corrected 165.0° standing threshold the gap is ~123° (165.0° − 42.0°) —
still overwhelmingly larger than the ~1.4°/frame jitter, so
`min_consecutive_frames_for_transition = 3` remains the right conclusion;
this correction did not need to be re-derived.

**Lesson applied going forward:** a threshold derived purely from
descriptive statistics (percentiles) of a signal should still be validated
against the actual downstream sequential/stateful use before being trusted
— a static distributional summary does not capture how a threshold
interacts with hysteresis and frame-to-frame jitter over time. This is
recorded as a real correction, not silently fixed — see
`cv_engine/formora_cv/config/squat_config.py` for the in-code note and
`docs/PHASE_02_RESULTS.md` §Known bug fixed for the related state-machine
initialization bug this same investigation also surfaced.

### Cross-check disagreement on `bottom_knee_angle_deg` (documented honestly)

The secondary video's 10th-percentile knee angle (56.6°) is noticeably
higher (shallower) than the primary video's (42.4°). Both videos are the
same creator/style, so this is very likely a genuine difference in squat
depth performed in each demo clip (the kettlebell-goblet clip appears to
be a shallower demonstration), not a measurement error — the depth signal
plot for the primary video corroborates very deep squats (normalized depth
up to 0.78). **Decision:** kept the primary video's more conservative
(deeper) 42.0° threshold rather than splitting the difference, since a
too-shallow bottom threshold risks the state machine declaring BOTTOM
during a partial-depth movement that isn't a full rep. This is a
calibration choice, not a hidden assumption — revisit if Phase 3 testing
against more videos shows 42° is unreachable for typical/shallower squats.

### Hysteresis — correcting an initial mistake (documented, not hidden)

The first pass measured "how many consecutive frames does the signal stay
continuously below the bottom threshold once it gets there" and found a
minimum of 17 frames across 6 real reps. This number was initially
considered for `min_consecutive_frames_for_transition`, but that's the
wrong evidence for that parameter — 17 frames measures how long a real
BOTTOM phase *lasts* (its dwell time), not how many frames are needed to
*confirm* a transition is starting rather than being sensor noise. Using
17 would make the state machine ignore the first ~0.5 seconds of every
real phase change, which is excessive lag with no accuracy benefit. The
corrected reasoning (see `notebooks/03_squat_geometry.ipynb` §6, added
after the initial pass) instead compares the size of the threshold gap
(~136°) against the measured per-frame smoothed jitter (~1.4°), concluding
a small value of 3 frames is sufficient and safe. The 17-frame dwell-time
number is retained in the evidence CSV as a separate, potentially useful
signal for a future minimum-rep-duration sanity check — not discarded, just
not used for the parameter it doesn't belong to.

### Squat depth signal (cross-validation)

The normalized hip-depth signal (`geometry/normalization.py`) was plotted
independently of the knee-angle signal and shows the same 6 rep cycles at
the same timestamps, peaking at 0.75-0.78 (deep squats) with a smaller,
non-rep bump early in the clip (~0.3, the kettlebell pickup motion, which
also stays below the depth reached during real reps) — strong agreement
between two independently-computed real signals. See
`evidence/phase_02_movement/depth_signal.png`.

**Known limitation observed:** the inter-rep "resting" depth signal sits
around 0.10-0.12, not exactly 0, once the subject is holding the kettlebell
racked at the chest — likely because the standing_reference baseline
(computed from the first 15 frames, before the kettlebell is picked up)
doesn't perfectly match the holding stance used between reps. Documented,
not corrected in Phase 2 — a future refinement could recompute the
reference after the first pickup movement, or use a rolling/adaptive
baseline.

---

## Summary of finalized `SquatConfig` values

See `cv_engine/formora_cv/config/squat_config.py` for the authoritative,
in-code values (kept in sync with this document). Note:
`evidence/phase_02_movement/proposed_thresholds.csv` reflects the *first*
notebook pass (178.0° standing, 17-frame hysteresis) — both were corrected
afterward per the "Threshold correction" and "Hysteresis" sections above;
the in-code values (165.0° standing, 3-frame hysteresis) are the final,
validated ones, not the CSV's raw first-pass numbers.

| Parameter | Final value |
|---|---|
| `keypoint_good_conf` | 0.5 |
| `keypoint_invalid_conf` | 0.15 |
| `smoothing_window_frames` | 5 |
| `standing_reference_frames` | 15 |
| `standing_knee_angle_deg` | 165.0 |
| `bottom_knee_angle_deg` | 42.0 |
| `min_consecutive_frames_for_transition` | 3 |
| `max_invalid_frame_gap` | 10 |
