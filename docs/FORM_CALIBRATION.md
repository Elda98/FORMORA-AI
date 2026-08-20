# FORMORA AI — Form Metric Calibration Protocol & Results

Status: Calibration executed 2026-08-19 (Phase 3) against
`notebooks/05_form_analysis.ipynb`. **Project-specific thresholds only —
never presented as universal fitness or medical standards.**

---

## Part A — Metric Definitions

All metrics operate on the side-or-near-side camera view established as
this project's calibration assumption (`docs/SQUAT_CALIBRATION.md` Part
A). Full implementation: `cv_engine/formora_cv/form/metrics.py`.

### Depth
`RepRecord.minimum_knee_angle` (already computed by Phase 2) reinterpreted
as a form signal. **Important distinction from Phase 2:** Phase 2's
`bottom_knee_angle_deg` (42°) only detects "did a rep happen at all" (via
the state machine, with hysteresis). Phase 3's `depth_target_knee_angle_deg`
is a separate, project-defined "how solid was this rep's depth" target —
deliberately calibrated to sit inside the range real counted reps occupy,
otherwise it would be trivially satisfied by every counted rep (see §C).

### Knee Alignment
Sagittal-plane (forward/backward) knee travel relative to the ankle,
measured as `(knee_x - ankle_x) / leg_length_scale`, compared against the
same measurement at the session's standing baseline. Reported as the mean
absolute deviation across a rep's DESCENDING/BOTTOM/ASCENDING frames, in
leg-length units (scale-invariant, comparable across subjects/distances).

**Explicit scope limitation:** this is NOT frontal-plane knee valgus/varus
(medial-lateral knee collapse) — that requires a front-facing camera. Our
calibration footage is side-view; a genuine front-view metric would need
front-facing footage specifically (see docs/FORM_ERROR_ANALYSIS.md for what
was found and why it couldn't be fully used).

A single "dominant side" (left or right) is selected once per session
(whichever side has more usable keypoint data across the whole video) and
used consistently for both the baseline and every rep's measurement —
avoiding frame-to-frame side-switching noise.

### Torso Control
Peak absolute deviation of `torso_angle` (angle of the shoulder-hip line
from vertical, from Phase 2's geometry engine) from the session's standing
baseline torso angle, measured across a rep's movement-phase frames.
`torso_range` (max − min within the rep) is also recorded in the metric
detail string for context, though only peak deviation feeds the rule.

### Symmetry
Mean absolute difference between left and right knee angle, computed ONLY
over frames where BOTH sides are simultaneously usable (not INVALID
quality). If the fraction of a rep's movement-phase frames with both sides
visible falls below `symmetry_min_dual_side_fraction`, the metric is
`NOT_ASSESSABLE` — **never** a fabricated symmetry value from single-side
data (project brief §5, explicitly required).

### Rep (Depth) Consistency
Session-level, not per-rep: standard deviation of `minimum_knee_angle`
across all reps in the session. Requires at least
`min_reps_for_consistency` reps to be assessable at all.

---

## Part B — Validity Strategy

Every metric produces a `MetricValidity` (`VALID` / `LOW_CONFIDENCE` /
`NOT_ASSESSABLE` / `INVALID`) alongside its value — see
`cv_engine/formora_cv/form/types.py`. A `NOT_ASSESSABLE` or `INVALID`
metric is **structurally incapable** of producing a `NEEDS_ATTENTION` or
`GOOD` judgment: `form/rules.py`'s single `_threshold_rule` helper is the
one place that enforces this, so no individual rule function can
accidentally bypass it. Missing information is reported as `NOT_ASSESSABLE`
throughout the stack (rule status, score contribution, feedback) — never
silently treated as a negative result.

---

## Part C — Calibration Data & Threshold Selection

### Data used

8 real, manually-verified repetitions from `notebooks/03/04`'s calibration
videos (`squat_kettlebell_racked_side.webm`, 6 reps; `squat_kettlebell_goblet.webm`,
2 reps) — the only videos in the Phase 3 evaluation set that produced
counted reps at all (see docs/FORM_ERROR_ANALYSIS.md for why 4 additional
videos did not). All 8 reps come from the same two creators/exercise style
(athletic, deep, kettlebell-loaded squats) — a real, disclosed limitation
on how far these thresholds should be trusted to generalize (§E).

### Depth target — the key methodological finding

An initial placeholder (`depth_target_knee_angle_deg = 100°`, intended to
represent a "parallel squat" reference) turned out to be **uninformative**:
since Phase 2's rep counter only counts a rep after it passes through
BOTTOM (knee angle ≤ 42°, with hysteresis), every counted rep's
`minimum_knee_angle` is ≤ 42° by construction — far below a 100° target.
Every real rep would score `GOOD` regardless of actual depth quality,
making the metric unable to ever flag `NEEDS_ATTENTION` for any rep that
was counted at all.

**Real observed data:** minimum knee angle across the 8 real reps ranged
34.8°–39.9° (see `evidence/phase_03_form/depth_calibration.png` and
`raw_metric_values_all_reps.csv`).

**Corrected threshold:** `depth_target_knee_angle_deg = 40.0°` (just above
the observed max, so all 8 currently-observed reps remain `GOOD`) with
`depth_worst_case_knee_angle_deg = 42.0°` (Phase 2's own bottom-detection
cutoff — a rep literally cannot be counted beyond this, so it's the
natural upper bound for the scoring falloff). This creates a narrow but
real, data-grounded scoring band: a rep that just barely qualifies (e.g.
41.5°) now correctly scores near 0 on depth, while a solidly deep rep
(≤40°) scores 100.

**Disclosed limitation:** this band (40–42°) is narrow because our only
real data is very homogeneous (deep athletic squats). A dataset including
legitimately shallower-but-still-complete reps would let this target be
recalibrated with more headroom — flagged as future work, not hidden.

### Torso control tolerance

**Initial placeholder** (`torso_control_good_tolerance_deg = 15°`)
flagged **100% of real reps** as `NEEDS_ATTENTION` when actually run
(see `evidence/phase_03_form/torso_calibration.png`) — real observed peak
deviation ranged ~20–26° across all 8 reps.

**Reasoning for the correction:** every real rep is a *racked* kettlebell
squat — an exercise that inherently requires more torso engagement/lean
than a bodyweight squat, to counterbalance weight held at the chest. The
15° placeholder was not informed by this exercise's real kinematics. More
importantly, the 8 real reps are **highly consistent with each other**
(narrow 20–26° range, not scattered) — consistency across reps is itself
evidence of controlled, repeatable movement, which a threshold flagging
100% of them as an "issue" was failing to recognize.

**Corrected threshold:** `torso_control_good_tolerance_deg = 30.0°`
(above the observed max), `torso_control_worst_case_deg = 50.0°`.

**Disclosed limitation:** without a real example of *poor* torso control
(e.g., a rep with visibly excessive, inconsistent forward lean) to contrast
against, this threshold is calibrated only to avoid false-flagging our
observed good examples — it has not been validated to correctly catch a
real bad case. Flagged directly in docs/FORM_ERROR_ANALYSIS.md.

### Knee alignment tolerance

Real observed mean deviation ranged ~0.117–0.136 leg-lengths — close to
the original placeholder (0.15), needing only a small adjustment.
**Corrected threshold:** `knee_alignment_good_tolerance = 0.16` (just
above observed max), `knee_alignment_worst_case = 0.40` (unchanged
placeholder — no real data exists yet to calibrate the far end of this
scale, since no real rep approached it).

### Symmetry assessability threshold — left unchanged, and why

`symmetry_min_dual_side_fraction = 0.5` and `symmetry_good_tolerance_deg = 8.0`
were **not recalibrated this phase**: see
`evidence/phase_03_form/raw_metric_values_all_reps.csv` for the actual
per-rep `symmetry_validity` outcomes on real data, and
`docs/PHASE_03_RESULTS.md` §Validity Strategy for what was actually
observed and why these values were kept as documented placeholders rather
than tuned without real contrasting data.

**Corrective-pass addendum (2026-08-20):** the real data referenced above
(43-44° left/right knee-angle differences on the goblet-squat video) was
found, on review, to be an implausible measurement for a symmetric
two-handed lift — most likely a side/near-side camera-perspective
artifact, not genuine asymmetry (`data/evaluation/form_ground_truth.csv`,
`docs/FORM_ERROR_ANALYSIS.md` §4). Passing `symmetry_min_dual_side_fraction`
(both legs visible) turned out to be necessary but not sufficient for a
trustworthy measurement. A new gate,
`FormConfig.symmetry_camera_view_reliable` (default `False`), was added so
symmetry is `NOT_ASSESSABLE` by default on this project's supported camera
view — the two threshold values above remain unchanged placeholders, now
additionally gated behind that flag rather than reachable at all on the
default configuration.

---

## Part D — Camera-View Assumptions (restated)

Every threshold above assumes the side-or-near-side view established in
`docs/SQUAT_CALIBRATION.md`. The one genuine front-view source found this
phase (the knee-motion clinical pair) could not be used for full metric
calibration because of its tight cropping — see
`docs/FORM_ERROR_ANALYSIS.md`. **No threshold in this document should be
assumed to transfer to a front-view or 3/4-view camera setup.**

---

## Part E — Limitations (summary)

1. All 8 calibration reps come from 2 videos, same general athletic/deep
   squat style — no shallow-but-legitimate, beginner, or visibly-flawed
   real rep is in this dataset. Thresholds are calibrated to avoid
   false-flagging what we have, not validated against real negative
   examples.
2. Symmetry and knee-alignment worst-case (far) boundaries are unvalidated
   placeholders — no real data has been observed near them. Symmetry is
   additionally gated `NOT_ASSESSABLE` by default (corrective pass,
   `symmetry_camera_view_reliable=False`) since the only real symmetry
   data observed was judged an unreliable, camera-artifact-contaminated
   measurement rather than a valid calibration point.
3. Front-view knee alignment (true valgus/varus) remains unimplemented —
   only sagittal-plane (side-view) knee travel is measured.
4. These are **project-defined movement-quality targets for a computer
   vision capstone prototype** — not fitness, coaching, or medical
   standards, and not validated against any external clinical or athletic
   benchmark.
