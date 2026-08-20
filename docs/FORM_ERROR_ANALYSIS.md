# FORMORA AI — Form Analyzer Error Analysis

Status: Executed 2026-08-19 (Phase 3), against real footage acquired and
processed in `notebooks/05_form_analysis.ipynb`; updated 2026-08-20
following an independent audit and corrective pass (§4 below). Every
failure below is a real, observed outcome — none are hypothetical.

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

## 4. Symmetry unreliable on side/near-side footage — a real false-positive risk, now gated (corrective pass)

**Observed (real, execution-confirmed numbers — `evidence/phase_03_form/raw_metric_values_all_reps.csv`
and `data/evaluation/form_ground_truth.csv`):** the original hypothesis
going into this phase — that side/near-side occlusion would make symmetry
`NOT_ASSESSABLE` via the dual-side-visibility gate — was **wrong**. Both
legs were simultaneously visible for every one of the 8 real, analyzed
reps (`symmetry_validity == VALID` in all 8 cases against the
data-sufficiency gate alone). But the measured VALUES told a different
story:

| Video | Reps | Mean \|left-right knee angle\| |
|---|---|---|
| `squat_kettlebell_racked_side.webm` | 6 | 3.7-6.7 deg |
| `squat_kettlebell_goblet.webm` | 2 | 43.5-44.2 deg |

A same-exercise, two-handed, bilaterally symmetric lift producing >40 deg
of left/right knee-angle difference is not physically plausible as genuine
asymmetry. Manual review (`data/evaluation/form_ground_truth.csv`, rows
7-8) explicitly overrode the system's raw NEEDS_ATTENTION-by-value judgment
to NOT_ASSESSABLE, reasoning that a side/near-side camera view foreshortens
the far leg's projected 2D angle differently than the near leg's — a
camera-perspective artifact, not a measurement of real asymmetry.

**Root cause (confirmed, not just expected):** the data-sufficiency gate
(`symmetry_min_dual_side_fraction`) answers "was each leg individually
visible?" — it does not and cannot answer "is a side/near-side view capable
of producing a physically comparable left/right angle measurement at all?"
Those are different questions, and only the first was gated before this
corrective pass.

**Impact — this was a real false-positive path, not a hypothetical one:**
under the original (pre-corrective-pass) implementation, the goblet
video's 43-44 deg values passed the only gate that existed and were
reported as a confident `NEEDS_ATTENTION` status — in fact the highest-
priority `PRIMARY_FOCUS` feedback item for that session ("Left/right knee
angle differed by 44 deg on average..."). A user would have seen this as
the system's top piece of feedback, when the project's own reviewer judged
it almost certainly an artifact of the camera angle, not their movement.

**Fix implemented this corrective pass:** `form/metrics.py::measure_symmetry`
now checks a new `FormConfig.symmetry_camera_view_reliable` flag (default
`False`) *before* the visibility check runs at all. On this project's only
calibrated/supported camera view (side/near-side), symmetry is
unconditionally `NOT_ASSESSABLE` — passing the visibility gate is
necessary but no longer treated as sufficient. This is a strictly more
conservative default: it trades fewer confident symmetry judgments for
zero false-positive symmetry warnings on the one camera view this project
actually supports. No new symmetry algorithm was introduced — the existing
mean-|left-right-difference| computation is unchanged and still exercised
by tests (`cv_engine/tests/test_form_metrics.py`) under an explicit
"verified-reliable view" override, for exactly the future scenario (a
genuinely front-facing, or otherwise verified-reliable, camera setup)
this project would need before removing the gate.

**What remains unresolved:** no defensible, automatic way to detect
"this session's camera view is reliable for symmetry" exists yet — the
gate is a static default, not a per-session judgment. The
`symmetry_good_tolerance_deg` / `symmetry_worst_case_deg` threshold values
themselves also remain unrecalibrated placeholders (2 data points is not
enough to safely recalibrate them, and the 2 points available were judged
unreliable measurements in the first place — recalibrating against
artifact-contaminated data would be worse than leaving them as documented
placeholders). Both are flagged as future work, not attempted here.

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
| 4 | Symmetry produced a real false-positive warning on side-view footage | Measurement-reliability gap, not just visibility | Yes (corrective pass) — gated `NOT_ASSESSABLE` by default via `FormConfig.symmetry_camera_view_reliable`; underlying threshold still unrecalibrated |
| 5 | Contaminated timing measurement | Methodology | Yes — caught and excluded from official numbers |

None of these failures are hidden from the Form Score or feedback output —
each manifests as `NOT_ASSESSABLE`, a zero rep count, or an explicitly
excluded/re-measured number, never a fabricated result. Failure #4 is the
one case where the pre-corrective-pass system produced a confident,
user-facing judgment (a `PRIMARY_FOCUS` warning) that the project's own
evidence did not actually support — see the corrective-pass fix above.
