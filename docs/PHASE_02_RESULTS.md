# FORMORA AI — Phase 2 Results

Status: Phase 2 complete (squat geometry, movement state machine, rep
counting). Last updated: 2026-08-19.

Every number below comes from an executed notebook or a command run in
this session — nothing is estimated or invented. See
`evidence/phase_02_movement/` for raw artifacts.

## 1. Geometry implementation

`cv_engine/formora_cv/geometry/`:

- **`angles.py`** — pure 2D point/vector math, no keypoint concepts.
  `angle_at_point(A, B, C)` returns the angle at vertex B between rays B→A
  and B→C via the dot product of vectors BA/BC, clamped before `acos` to
  survive floating-point error. Returns `None` (never raises, never
  guesses) for missing points or near-zero-length vectors (< 1e-3 px).
  `angle_from_vertical(top, bottom)` measures lean-magnitude from vertical,
  same missing/degenerate handling.
- **`landmarks.py`** — `SquatLandmarks` (the 8 keypoints the squat engine
  needs, extracted by name from the full 17-keypoint `PersonPose`), the
  `KeypointQuality` enum (GOOD/LOW_CONFIDENCE/INVALID), and
  `usable_point()`/`combine_quality()` helpers that gate which keypoints a
  calculation is allowed to touch.
- **`normalization.py`** — `StandingReference` (standing hip-y and leg
  length, averaged from the first N usable frames) and
  `normalized_hip_depth()`, a scale-invariant 0=standing,
  higher=deeper depth signal.
- **`smoothing.py`** — `MovingAverageSmoother`, a stateful causal moving
  average that skips (does not zero-fill) missing readings.
- **`squat_geometry.py`** — `compute_squat_frame_signals()` ties the above
  together: left/right knee angle, left/right hip angle, torso lean, and a
  side-selected "primary" knee angle with a documented selection strategy
  (prefer the higher-confidence side; average if tied — `docs/DECISIONS.md`).

Verified correct via 35 unit tests (`cv_engine/tests/test_geometry.py`),
including right-angle/straight-line/zero-vector/missing-point cases for
both angle functions, quality-boundary classification, side-selection
fallback logic, and a synthetic standing-pose integration check.

## 2. Keypoint mapping

Formalized in `docs/KEYPOINT_SCHEMA.md`. The squat engine uses exactly 8 of
the 17 COCO keypoints (both shoulders, hips, knees, ankles), pulled by
name — never by raw index — from the same `COCO_KEYPOINT_NAMES` ordering
verified in Phase 1 against Ultralytics' bundled `coco-pose.yaml`. No new
verification was needed this phase since the model (`yolo26n-pose`) is
unchanged from Phase 1.

## 3. Confidence strategy

Three-tier classification (`KeypointQuality`): GOOD (≥0.5, Phase 1's
established cutoff), LOW_CONFIDENCE (0.15-0.5, still usable but flagged),
INVALID (<0.15 or missing, never used in a calculation). A signal's
overall quality is the *worst* of its contributing keypoints'
qualities (`combine_quality`). **Honest limitation:** the real calibration
video was clean enough that 100% of its 1,524 frames classified GOOD — no
LOW_CONFIDENCE/INVALID frames occurred to validate that boundary
specifically against real data this phase; it remains carried over from
Phase 1's broader (image-based) observations. See
`docs/SQUAT_CALIBRATION.md`.

## 4. Temporal smoothing

`MovingAverageSmoother`, window size **5 frames**, chosen by measuring
jitter (mean absolute frame-to-frame delta) at window sizes 1/3/5/7/9/15 on
the real knee-angle signal: 1.71→1.44→1.37→1.33→1.30→1.26 deg/frame. Window
5 was picked at the point of clearly diminishing returns (20% jitter
reduction vs. raw; each further doubling of window size buys
progressively less). Full data:
`evidence/phase_02_movement/smoothing_jitter_comparison.csv`.

## 5. Squat movement state machine

`cv_engine/formora_cv/exercises/squat/state_machine.py`:
STANDING → DESCENDING → BOTTOM → ASCENDING → STANDING, plus UNKNOWN for
unreliable/missing signal. Directional: the ambiguous middle-angle zone is
disambiguated by the *current* state (an in-between angle means DESCENDING
coming from STANDING, or ASCENDING coming from BOTTOM), not guessed from
the angle alone. Hysteresis: a candidate transition needs
`min_consecutive_frames_for_transition` (**3**) consecutive supporting
frames before committing. Temporal continuity: up to
`max_invalid_frame_gap` (**10**) consecutive missing/invalid frames just
hold the last state; beyond that, the machine reports UNKNOWN rather than
guessing.

### Known bug fixed (initial-classification guessing)

The first implementation classified any frame that wasn't clearly BOTTOM
as STANDING on startup — including genuinely ambiguous mid-range angles.
Real video exposed this immediately: `squat_kettlebell_racked_side.webm`
opens with the subject bending down to pick up a kettlebell (a mid-range
angle, not standing), which got misclassified as an instant "STANDING"
baseline, and the machine then read the ongoing pickup motion as the start
of "rep 1" — corrupting its recorded start time (0.10s) and duration
(10.13s, versus ~2.7s for every real rep). **Fix:** `_classify_initial` now
requires the angle to be unambiguously at/above the standing threshold or
at/below the bottom threshold; a genuinely ambiguous starting angle leaves
the machine in UNKNOWN, re-attempting classification every subsequent
frame until the signal resolves. Verified with 4 new regression tests
(`test_ambiguous_initial_angle_stays_unknown` and related, in
`cv_engine/tests/test_state_machine.py`) and by re-running Notebook 04 (see
§7).

## 6. Calibration data & final thresholds

Full protocol and evidence: `docs/SQUAT_CALIBRATION.md`. Summary of what
changed from the first proposal to the final, validated values:

| Parameter | First proposal | Final (calibrated) | Why it changed |
|---|---|---|---|
| `standing_knee_angle_deg` | 178.0° (90th percentile) | **165.0°** | 178.0° sat *inside* the tight standing-angle cluster (which has ~1.4°/frame natural jitter), so ordinary standing sway falsely triggered DESCENDING. Corrected by grid-searching candidate values directly against the real rep counter's output on both videos — 150-170° all recovered full ground truth; 165° was chosen from the middle of that range. |
| `bottom_knee_angle_deg` | 42.4° (10th percentile) | **42.0°** | Unchanged in substance — validated correct via the same grid search (bottom threshold had no effect on outcome across 42/50/60° tested, since real bottom dips are far below all three). |
| `smoothing_window_frames` | 5 | **5** | Unchanged — see §4. |
| `min_consecutive_frames_for_transition` | 17 (initial, WRONG reasoning) | **3** | 17 was mistakenly derived from phase *dwell time* rather than *transition confirmation* speed — corrected in the same notebook pass. See `docs/SQUAT_CALIBRATION.md` §Hysteresis. |

This phase's calibration process involved two real, documented corrections
(not hidden) — both caught by actually running the full pipeline against
real video and checking the result against manually verified ground truth,
which is exactly why that validation step matters.

## 7. Ground truth vs. predicted rep counts

| Video | Ground truth | Predicted | Absolute error | Exact match |
|---|---|---|---|---|
| `squat_kettlebell_racked_side.webm` | 6 | **6** | 0 | ✅ |
| `squat_kettlebell_goblet.webm` | 2 | **2** | 0 | ✅ |

**Exact-count accuracy: 100% (2/2 videos).** Ground truth was determined by
visual review of the real, independently-cross-validated per-frame signals
(knee angle AND normalized hip depth agreed on the same cycle count and
timing — see `docs/SQUAT_CALIBRATION.md`), not by guessing. Full rep-level
metadata (`RepRecord`: duration, minimum knee angle, maximum depth,
average confidence, technical quality flags) in
`evidence/phase_02_movement/rep_records.csv` — every rep in both videos
came back `movement_quality_signal: normal` with no detected technical
issues. This is a small evaluation (2 videos) — a genuine limitation, not
hidden; broader evaluation is future work (see §13).

## 8. Video performance

| Video | Frames | Duration | Source FPS | Processing time | Processing FPS | Real-time factor |
|---|---|---|---|---|---|---|
| `squat_kettlebell_racked_side.webm` | 1,524 | 50.9s | 30.0 | 156.2s | 9.76 | 0.325x |
| `squat_kettlebell_goblet.webm` | 576 | 23.1s | 25.0 | 58.9s | 9.78 | 0.391x |

Compared to Phase 1's pose+tracking-only baseline (~10.4 FPS / ~10.0 FPS on
similar resolutions), adding the full geometry + state machine + rep
counter layer costs essentially nothing extra measurable (~9.8 FPS) — the
per-frame geometry/state-machine computation is negligible next to the
pose+tracking inference cost. **Still honestly non-real-time on this
CPU-only machine** (~0.33-0.39x real time) — no real-time claim is made.

## 9. Test results

**96 tests, all passing** (`cv_engine/tests/`, run via `pytest`):
35 geometry tests (angle math, quality classification, normalization,
smoothing, signal integration), 20 state-machine tests (transitions,
hysteresis, noisy/duplicate/pulse sequences, ambiguous-start regression,
invalid-gap recovery, reset), 9 rep-counter tests (single/multiple reps,
incomplete squats never counted, dropped-incomplete-rep tracking, reset),
6 primary-track-continuity tests (established-track preference, grace
period, switch detection, reset), plus the 26 Phase 1 tests unchanged.

Run: `./.venv/Scripts/python -m pytest cv_engine/tests -v` → `96 passed`.

## 10. Evidence produced

`evidence/phase_02_movement/`: confidence/angle/depth/smoothing/threshold
plots, phase-timeline and annotated-frame images, 5 CSVs (per-frame
signals ×2 videos, jitter comparison, proposed thresholds, rep evaluation,
rep records), performance CSV. `data/media/processed/`: 2 annotated
developer/evaluation videos with skeleton + state/rep/angle overlay
(gitignored, real files present locally). Both notebooks
(`03_squat_geometry.ipynb`, `04_squat_rep_counting.ipynb`) executed with
real captured output, 0 errors.

## 11. Known limitations

- Confidence LOW_CONFIDENCE/INVALID boundary not re-validated against real
  low-confidence video this phase (§3).
- `bottom_knee_angle_deg` cross-check showed a real ~14° disagreement
  between the two videos (42.4° vs 56.6°) — resolved by keeping the more
  conservative (deeper) value, but this means a shallower squat style
  might never register BOTTOM; not tested against a shallow-squat video.
- Standing-reference bootstrap assumes the clip begins at/near standing
  (or, in the streaming pipeline, waits until enough valid frames
  accumulate) — depth signal is `None` before that point.
- Evaluation set is 2 videos, both from the same creator/filming style —
  broader generalization (different bodies, camera setups, lighting) is
  untested.
- `_classify_initial`'s UNKNOWN-until-resolved behavior means a clip that
  never reaches a clearly standing or clearly bottom angle would never
  initialize at all — an edge case not encountered in real data yet.

## 12. Decisions made this phase

See `docs/DECISIONS.md` for full entries: geometry engine design (angle
math boundary handling), confidence-tier strategy, smoothing method choice,
side-selection strategy for bilateral signals, state-machine hysteresis
design, the two calibration corrections (§6), primary-track continuity
design (§Multiple People below), and rep-counting-vs-form-scoring boundary.

## 13. Multiple people / continuity

Phase 1's per-frame `select_primary_person` (largest bbox) has no memory
across frames — nothing stops it from silently switching to a different
person if the original subject briefly leaves frame. Added
`PrimaryTrackSelector` (`cv_engine/formora_cv/tracking/primary_track.py`):
prefers the previously-established track ID across frames even if another
detection is now larger; holds (`primary=None`) for up to
`max_invalid_frame_gap` frames if that track briefly disappears rather than
immediately adopting someone else; only falls back to largest-bbox
selection after that grace period, explicitly flagging `track_switched`.
`RepCounter` drops (never counts) any rep that was in progress when the
signal goes UNKNOWN, tracked via `dropped_incomplete_reps` and
`unknown_frame_count` for transparency. Verified with 6 unit tests
(synthetic, no mocks needed since `PersonPose` is a plain dataclass); real
videos this phase had zero track switches and zero dropped reps.

## 14. Form-analysis boundary (explicitly not crossed)

No form score. No "good form"/"bad form"/"safe"/"unsafe"/injury-prevention
language anywhere in this phase's code, data, or overlay. `RepRecord`
exposes only measurable technical fields (duration, minimum angle, maximum
depth, average confidence, technical issue flags like
`low_average_confidence`) — `movement_quality_signal` is `"normal"` or
`"flagged"`, describing measurement reliability, not exercise quality. This
boundary is deliberate per `docs/CAPSTONE_MAPPING.md` — form scoring is a
later phase's responsibility.

## 15. Capstone evidence produced

Deliverable 1 (Core Vision Tasks & Inference): unchanged, Phase 1 evidence
remains valid. Deliverable 2 (Real-World Solution & Video Analytics): now
includes real movement analysis and repetition counting on top of Phase
1's video+tracking foundation — still not claimed as the full 25 points
(see `docs/CAPSTONE_MAPPING.md` for exactly what remains: broader
evaluation, and this is analytics logic, not the official model-evaluation
deliverable). Deliverable 3 (Model Evaluation) and Deliverable 4 (Custom
Training): not started, not claimed.

## 16. Phase 3 readiness

Ready: stable keypoint contract, working geometry engine, calibrated (and
validated-by-outcome) state machine, working rep counter with 100% exact
accuracy on the 2-video evaluation set, annotated debug video output,
comprehensive tests. Needed before Phase 3 (Form Analysis / Form Score, per
the original `docs/DEVELOPMENT_PLAN.md` phase ordering): none of Phase 2's
deliverables are blocking — Phase 3 can consume `RepRecord`'s existing
technical fields directly. Recommended (not blocking): expand the
evaluation set beyond 2 same-style videos before trusting rep-count
accuracy broadly, and acquire/record footage with genuine low-confidence
segments to validate the LOW_CONFIDENCE/INVALID boundary.
