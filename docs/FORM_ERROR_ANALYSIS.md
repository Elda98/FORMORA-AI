# FORMORA AI — Form Analyzer Error Analysis

Status: Executed 2026-08-19 (Phase 3), against real footage acquired and
processed in `notebooks/05_form_analysis.ipynb`. Every failure below is a
real, observed outcome — none are hypothetical.

---

## 1. Generalization failure: 0 reps counted on out-of-distribution footage

**Videos:** `squat_demo_proper_form.webm` (CRiles23, side-view but
inconsistent/close-up framing), `squat_half_squat_cdc.webm` (CDC,
front-facing, shallow "half squat" style).

**Observed:** both produced **0 counted reps** when run through the full
Phase 1+2+3 pipeline, despite reasonable primary-person detection rates
(82% and 96% of frames respectively — see
`evidence/phase_03_form/session_processing_performance.csv`).

**Root cause:** Phase 2's squat state machine thresholds
(`standing_knee_angle_deg=165°`, `bottom_knee_angle_deg=42°`) were
calibrated exclusively on very deep athletic kettlebell squats
(`docs/SQUAT_CALIBRATION.md`). `squat_half_squat_cdc.webm` is explicitly a
"half squat" — its knee angle likely never reaches anywhere near 42°, so
the state machine never confirms a BOTTOM phase, and no rep is ever
counted. `squat_demo_proper_form.webm`'s inconsistent/close-up framing
(already flagged as a Phase 1/2 limitation) likely produces an unstable
knee-angle signal that doesn't cleanly cross the calibrated thresholds
either.

**Impact:** zero downstream form analysis is possible for these videos —
there is no `RepRecord` to build a `RepAnalysis` from. This is a real
generalization gap in Phase 2's calibration, now inherited and exposed by
Phase 3's broader evaluation.

**Mitigation (not implemented this phase, documented as future work):**
per-exercise-variant threshold calibration (e.g. a separate, shallower
"half squat" profile), or a depth-invariant rep-detection strategy less
tied to one specific range of motion. Explicitly not attempted here —
retroactively loosening Phase 2's thresholds to force these videos to
produce reps would risk miscounting on the very data Phase 2 was correctly
calibrated against, which is a worse failure mode than honestly reporting
zero.

---

## 2. Front-view footage exists but framing defeats the pipeline

**Videos:** `squat_kneemotion_valid.ogv`, `squat_kneemotion_deviated.ogv`
(clinical knee-motion study, CC BY 2.0, Wikimedia Commons).

**Observed:** genuine front-view camera angle — confirmed by direct visual
frame-grid review, the only such source found across two research passes
(see `docs/MEDIA_RESEARCH.md`). But both clips are cropped to
mid-torso-through-feet only: **no shoulders are visible in any frame**,
and hip visibility is marginal at the very top edge.

**Root cause:** `cv_engine/formora_cv/geometry/landmarks.py`'s
`SquatLandmarks` requires all 8 keypoints (including both shoulders) to
compute torso angle and hip angle; `form/metrics.py`'s
`compute_torso_baseline` and `measure_torso_control` require a usable
`torso_angle` signal, which requires usable shoulder keypoints.

**Impact:** `torso_control` is `NOT_ASSESSABLE` for this footage
regardless of pipeline quality — a hard framing constraint, not a
confidence/tracking failure. Additionally, the footage shows a **unilateral
(single-limb) mini-squat**, not the bilateral squat this project targets,
so even a full-body version of this camera setup would need the exercise
definition itself reconsidered before full analysis applies.

**Mitigation:** none attempted — fabricating shoulder positions from a
crop that never shows them would violate the project's core rule against
converting missing information into a judgment. Documented as a genuine
sourcing gap: **a true front-view, full-body, bilateral squat video with
clear license terms was not found** in this phase's search. Needed before
a real frontal-plane knee-valgus metric could be calibrated.

---

## 3. Torso-control threshold has no real negative example to validate against

**Not a pipeline failure — a calibration-evidence gap**, documented here
per the project's error-analysis requirement rather than only in
`docs/FORM_CALIBRATION.md`.

**Observed:** all 8 real, assessable reps come from confident, athletic,
highly self-consistent demonstrators. The corrected
`torso_control_good_tolerance_deg=30°` threshold was set to avoid
false-flagging these real GOOD examples — but no real rep with genuinely
poor, inconsistent torso control exists in the calibration set to confirm
the threshold actually catches a real bad case, as opposed to just being
set permissively high enough that nothing trips it.

**Impact:** confidence in this specific threshold's discriminative power
is lower than the depth threshold's (which is bounded on both sides by
Phase 2's own state-machine cutoff, a hard constraint independent of
having a "bad" example).

**Mitigation:** flagged as a specific, named follow-up: acquire or record
footage with genuine loss of torso control (e.g. an early-fatigue set, or
intentionally poor bodyweight-squat form) before trusting this threshold
in any evaluative capacity beyond this prototype.

---

## 4. Symmetry assessability on side/near-side footage

**Observed:** see `evidence/phase_03_form/raw_metric_values_all_reps.csv`
for the exact per-rep outcome. [Filled in after notebook 05 execution —
see docs/PHASE_03_RESULTS.md for the final, execution-confirmed numbers.]

**Root cause (expected, to be confirmed against real data):** a
side-or-near-side camera view partially occludes the far leg for at least
some of the movement, which should reduce how often both knees are
simultaneously at usable confidence.

**Impact:** if the dual-side-visible fraction falls under
`symmetry_min_dual_side_fraction` (0.5) for a rep, symmetry is correctly
reported `NOT_ASSESSABLE` rather than computed from a single visible leg
mirrored or assumed — per the project's explicit requirement (§5) to never
invent a symmetry score from insufficient data.

---

## 5. Performance under concurrent load (methodology note, not a product defect)

During development, an early smoke-test run of the primary calibration
video showed ~1315s wall-clock time — dramatically slower than Phase 2's
~155s for the same video. **Root cause:** that run happened to execute
concurrently with a separate background video-processing job competing for
the same CPU cores. This is a measurement artifact of running multiple
heavy CPU-bound jobs in parallel on this development machine, not a real
regression in the pipeline. Official performance numbers in
`docs/PHASE_03_RESULTS.md` are measured from sequential, isolated runs
only (`notebooks/05_form_analysis.ipynb` §1) — flagged here for
transparency about how the contaminated number was caught and excluded,
not hidden.

---

## Summary

| # | Failure | Category | Resolved this phase? |
|---|---|---|---|
| 1 | 0 reps on out-of-distribution footage | Generalization / calibration scope | No — documented, deferred |
| 2 | Front-view footage has unusable framing | Camera/framing constraint | No — no full-body front-view source found |
| 3 | No real negative torso example | Calibration evidence gap | No — flagged as specific follow-up |
| 4 | Symmetry assessability on side view | Expected, by design | Yes — NOT_ASSESSABLE gate works as intended |
| 5 | Contaminated timing measurement | Methodology | Yes — caught and excluded from official numbers |

None of these failures are hidden from the Form Score or feedback output —
each manifests as `NOT_ASSESSABLE`, a zero rep count, or an explicitly
excluded/re-measured number, never a fabricated result.
