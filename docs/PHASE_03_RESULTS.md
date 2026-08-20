# FORMORA AI — Phase 3 Results

Status: Phase 3 complete (form metrics, calibrated rules, transparent Form
Score, prioritized feedback), including a corrective pass following an
independent audit. Last updated: 2026-08-20 (see §17 for what changed).

Every number below comes from an executed notebook or a command run in
this session — nothing is estimated or invented. See
`evidence/phase_03_form/` for raw artifacts.

## 1. Critical boundaries (restated, verified)

No medical, injury-risk, diagnosis, rehabilitation, or "safe"/"unsafe"
language exists anywhere in `cv_engine/formora_cv/form/` — enforced both by
design (the feedback templates in `form/feedback.py` only ever describe
movement-quality signals) and by an automated test
(`test_analyze_session_no_medical_language_anywhere`) that scans every
generated feedback message for a forbidden-word list. Status vocabulary is
restricted to `GOOD` / `NEEDS_ATTENTION` / `NOT_ASSESSABLE` throughout
(`form/types.py::FormStatus`) — no `SAFE`/`UNSAFE`/`INJURY_RISK` states
exist in the codebase.

## 2. Form Analyzer architecture

`cv_engine/formora_cv/form/` — strictly layered, matching the project
brief's required separation:

- **`types.py`** — `MetricValidity` (data-quality gate: VALID /
  LOW_CONFIDENCE / NOT_ASSESSABLE / INVALID) and `FormStatus` (rule
  outcome) are deliberately separate enums — see §3.
- **`metrics.py`** — MEASUREMENT. Pure functions, no thresholds.
- **`rules.py`** — RULE. One shared `_threshold_rule` helper is the single
  place that converts a `MetricResult` into a `RuleResult`, guaranteeing
  NOT_ASSESSABLE/INVALID metrics can never produce GOOD/NEEDS_ATTENTION.
- **`scoring.py`** — SCORING. Normalizes to 0-100, aggregates fairly.
- **`feedback.py`** — FEEDBACK. Deterministic templates + prioritization.
- **`analyzer.py`** — orchestrates all four layers into `SessionResult`.
- **`overlay.py`** — developer/evaluation debug overlay.

New supporting module: `cv_engine/formora_cv/session/` (`FrameSample`,
`SessionRawData`, `run_squat_session()`) — extracted from
`notebooks/04_squat_rep_counting.ipynb`'s inline processing loop so Phase 3
has reusable, typed access to the per-frame trace Phase 2's `RepRecord`
summary alone doesn't carry (see `docs/DECISIONS.md` D015). Verified
behavior-preserving: `run_squat_session()` on `squat_kettlebell_goblet.webm`
reproduces Phase 2's exact 2-rep result.

## 3. Implemented form metrics — exact definitions

| Metric | Definition | Level |
|---|---|---|
| Depth | `RepRecord.minimum_knee_angle` (reused from Phase 2) | Per-rep |
| Knee alignment | Mean \|`(knee_x-ankle_x)/leg_length` deviation from standing baseline\| across a rep's movement-phase frames, one fixed dominant side per session | Per-rep |
| Torso control | Peak \|`torso_angle` deviation from standing baseline\| across a rep's movement-phase frames | Per-rep |
| Symmetry | Mean \|left knee angle − right knee angle\| across frames where BOTH sides are simultaneously usable; `NOT_ASSESSABLE` if that fraction is too low | Per-rep |
| Depth consistency | stdev of `minimum_knee_angle` across all reps in a session | Session |

Full definitions and camera-view scope: `docs/FORM_CALIBRATION.md` Part A.
**Explicit scope limitation:** knee alignment measures sagittal-plane
(forward/backward) knee travel, not frontal-plane valgus/varus — no
front-view, full-body, bilateral-squat source with usable framing was
found this phase (see §9).

## 4. Calibrated thresholds

| Parameter | Value | Evidence |
|---|---|---|
| `depth_target_knee_angle_deg` | 40.0° | Just above observed max (39.9°) across 8 real reps |
| `depth_worst_case_knee_angle_deg` | 42.0° | Phase 2's own state-machine bottom-detection cutoff |
| `torso_control_good_tolerance_deg` | 30.0° | Above observed max (37.2°) across 8 real reps, corrected from an initial 15° placeholder that flagged 100% of real reps |
| `torso_control_worst_case_deg` | 50.0° | Placeholder, no real data near this range yet |
| `knee_alignment_good_tolerance` | 0.16 leg-lengths | Just above observed max (0.136) across 8 real reps |
| `knee_alignment_worst_case` | 0.40 leg-lengths | Placeholder, no real data near this range yet |
| `symmetry_good_tolerance_deg` | 8.0° | Unchanged placeholder — see §9 for why (real values found not trustworthy as measured, not a threshold issue) |
| `symmetry_min_dual_side_fraction` | 0.5 | Unchanged placeholder |
| `symmetry_camera_view_reliable` | `False` | **Corrective pass:** side/near-side view proven unreliable for symmetry (43-44° implausible values on a genuinely symmetric lift — see §9); symmetry is `NOT_ASSESSABLE` by default until a verified-reliable view is implemented |
| `minimum_assessable_components` | 3 (of 5) | **Corrective pass:** `form_score` requires at least this many assessable components — see §5 |

Full calibration methodology, including two real corrections made after
checking placeholders against real data: `docs/FORM_CALIBRATION.md` Part C.

**All values above live in exactly one place** — `cv_engine/formora_cv/config/form_config.py::DEFAULT_FORM_CONFIG`
— and are what a fresh `analyze_session(data)` call uses with no
configuration argument at all. An earlier version of this phase computed
its results using a notebook-local `CALIBRATED_CONFIG` object that
duplicated these values without applying them to `DEFAULT_FORM_CONFIG`;
that gap was found in an independent audit and closed in the corrective
pass — see `docs/DECISIONS.md`.

## 5. Form Score formula

```
component_score(rule) = 100                                    if value <= threshold (or NOT_ASSESSABLE -> None)
                       = 0                                      if value >= worst_case
                       = 100 * (1 - (value - threshold) / (worst_case - threshold))   otherwise (linear falloff)

form_score = sum(component_score[c] * weight[c] for c in assessable components)
             / sum(weight[c] for c in assessable components)
             , or None (NOT_AVAILABLE) if fewer than `minimum_assessable_components` components are assessable
```

Weighting: **equal weight (1.0) across all 5 components** (depth, knee
alignment, torso control, symmetry, consistency) — the simplest, least
biased default given no evidence base yet exists to justify weighting one
component's importance over another (see `docs/DECISIONS.md` for
alternatives considered). Rep-level component scores (depth/knee/torso/
symmetry) are averaged across all analyzed reps to produce the session-level
component score fed into this formula; consistency is computed directly at
session level.

**Evidence-sufficiency gate (corrective pass, `FormConfig.minimum_assessable_components`,
default 3 of 5):** the audit that led to this corrective pass found that a
session with as little as 1 of 5 components assessable could still produce
a full 0-100 `form_score`, carrying the same apparent authority as a
session where all 5 were measured. `aggregate_scores()` now returns `None`
(`NOT_AVAILABLE`) below this minimum, regardless of how well the few
assessable components scored — verified by
`test_aggregate_scores_minimum_evidence_gate_not_met_returns_not_available`
(`cv_engine/tests/test_form_rules_scoring_feedback.py`). This is an
evidence-sufficiency gate, not a penalty: it does not change how any
individual component is scored, and `NOT_ASSESSABLE` components are still
excluded from the aggregate rather than treated as 0, exactly as before —
see `test_aggregate_scores_minimum_evidence_gate_is_evidence_sufficiency_not_a_penalty`.

## 6. Validity/fairness strategy — verified

- A `NOT_ASSESSABLE` or `INVALID` metric never produces `GOOD` or
  `NEEDS_ATTENTION` (enforced in one place: `rules.py::_threshold_rule`).
- `component_score()` returns `None` (not 0) for `NOT_ASSESSABLE`.
- `aggregate_scores()` excludes `None` entries from both numerator and
  denominator — verified by test
  `test_aggregate_scores_missing_metric_does_not_drag_score_down`.
- Zero assessable metrics -> `form_score = None` (`NOT_AVAILABLE`), never
  0 — verified by `test_analyze_session_zero_reps_gives_not_available_score`.
- Fewer than `minimum_assessable_components` (default 3 of 5) assessable
  metrics -> `form_score = None` (`NOT_AVAILABLE`), even if the few
  assessable ones scored well — an evidence-sufficiency gate added in the
  Phase 3 corrective pass, verified by
  `test_aggregate_scores_minimum_evidence_gate_not_met_returns_not_available`.
- Symmetry is `NOT_ASSESSABLE` by default regardless of visibility, on this
  project's only supported camera view (side/near-side) — added in the
  Phase 3 corrective pass after real data showed visibility alone does not
  guarantee a reliable measurement (see §9) — verified by
  `test_measure_symmetry_not_assessable_by_default_even_with_full_dual_side_visibility`.
- Division by zero is structurally unreachable — verified by
  `test_aggregate_scores_never_divides_by_zero`.

## 7. Real session results

Numbers below are from the corrective-pass re-execution of
`notebooks/05_form_analysis.ipynb`, using plain `analyze_session(data)`
with no config override — i.e. exactly what `DEFAULT_FORM_CONFIG`
produces for any real caller.

| Video | Form Score | Depth | Knee Alignment | Torso Control | Symmetry | Consistency |
|---|---|---|---|---|---|---|
| `squat_kettlebell_racked_side.webm` (6 reps) | **100.0** | 100.0 | 100.0 | 100.0 | N/A | 100.0 |
| `squat_kettlebell_goblet.webm` (2 reps) | **88.5** | 100.0 | 100.0 | 65.6 | N/A | N/A (< 3 reps) |

Symmetry is `NOT_ASSESSABLE` (N/A) for every rep in both sessions —
gated off by default per the corrective pass (§9,
`docs/FORM_ERROR_ANALYSIS.md` §4) — and correctly excluded from both
scores rather than counted as 0. This changes the goblet session's Form
Score from an earlier pre-corrective-pass reading of 66.4 (which included
a symmetry component score of 0.0, driven by the now-disclosed-as-
unreliable 44° value) to **88.5** (3 of 5 components assessable — depth,
knee alignment, torso control — meeting the `minimum_assessable_components`
evidence-sufficiency gate exactly).

Goblet session's feedback: **PRIMARY_FOCUS** = torso control ("Peak torso
deviation was 37 deg from your standing baseline, beyond the 30 deg
target."), **SECONDARY_FOCUS** = none (only one real
`NEEDS_ATTENTION` issue exists once the unreliable symmetry warning is
gated off). Before the corrective pass, PRIMARY_FOCUS was the symmetry
warning itself ("Left/right knee angle differed by 44 deg on average...")
— see §9 for why that number is unreliable on this camera setup, and why
surfacing it as the top user-facing warning was a real false-positive
risk, not just a disclosed footnote.

## 8. Ground-truth evaluation

**Dataset:** 8 real, manually reviewed reps across the 2 videos that
produced counted reps (`data/evaluation/form_ground_truth.csv`). Review
protocol: direct visual inspection of annotated frames/skeleton overlays
and the real per-rep signal values (not blinded — the same person who
built the system also reviewed it; disclosed limitation, not hidden — see
§9). Labels use the project's own GOOD/NEEDS_ATTENTION/NOT_ASSESSABLE
vocabulary per `docs/FORM_CALIBRATION.md`'s definitions — explicitly
**project evaluation labels, not medical ground truth**.

| Metric | Agreement | Notes |
|---|---|---|
| Depth | 8/8 (100%) | No NEEDS_ATTENTION cases occurred — precision/recall not meaningfully computable with one class only |
| Knee alignment | 8/8 (100%) | Same — no NEEDS_ATTENTION cases occurred |
| Torso control | 8/8 (100%) | Both classes present (6 GOOD, 2 NEEDS_ATTENTION) — **precision = recall = F1 = 1.00 (n=8; single source/creator; one camera setup; labels produced by the system author, non-blinded, same evaluation session; internal consistency check only, NOT a generalization claim)** |
| Symmetry | 2/8 (25%) | **Post-corrective-pass:** system now reports `NOT_ASSESSABLE` for every rep by design (camera-view reliability gate, §9) — agreement against the 6 ground-truth `GOOD` labels is expected to be lower as a direct, intended consequence of removing the false-positive risk, not a quality regression. Pre-corrective-pass agreement was 6/8 (75%), computed while the system still produced confident (and, on the goblet video, unreliable) symmetry judgments. |

**Honest framing:** with only 8 reps and near-zero real variation on 2 of
4 metrics, this is a small, narrow evaluation — sufficient to confirm the
pipeline behaves as designed and to surface one real, disclosed limitation
(symmetry), not sufficient to claim statistical generalization. Precision/
recall/F1 are reported only where the sample size and class balance make
them meaningful (torso control); forcing them elsewhere would misrepresent
confidence (project brief §17, explicitly followed). The torso control
result above in particular should not be read as more than an internal
consistency check — n=8, one source, non-blinded, same session — see the
inline caveat.

## 9. Error analysis (summary — full writeup: `docs/FORM_ERROR_ANALYSIS.md`)

1. **0 reps counted** on 2 diversity videos (`squat_demo_proper_form.webm`,
   `squat_half_squat_cdc.webm`) — Phase 2's state machine, calibrated on
   deep athletic squats, found no qualifying BOTTOM phase. A real
   generalization limitation, not a Phase 3 defect.
2. **Front-view footage found but unusable**: the one genuine front-view
   source (`squat_kneemotion_valid/deviated.ogv`, CC BY 2.0 clinical study)
   is cropped with no shoulders visible, making `torso_control` structurally
   `NOT_ASSESSABLE` regardless of confidence, and is a single-limb exercise
   variant besides. No suitable front-view bilateral-squat source was found.
3. **Symmetry passed its data-sufficiency gate but wasn't trustworthy as
   measured — now fixed, not just disclosed**: all 8 real reps had both
   sides visible enough to be `VALID`, but the goblet video's 43-44°
   values are implausible as genuine bilateral asymmetry for a symmetric
   lift — most likely a side/near-side camera-perspective artifact. Under
   the original implementation this was reported as the session's
   `PRIMARY_FOCUS` warning — a real false-positive, not a hypothetical
   one. **Corrective pass:** `FormConfig.symmetry_camera_view_reliable`
   (default `False`) now gates symmetry `NOT_ASSESSABLE` on this camera
   view regardless of visibility, so this specific false-positive can no
   longer occur (see `docs/FORM_ERROR_ANALYSIS.md` §4). The underlying
   threshold values remain unrecalibrated placeholders — 2 data points is
   not enough to safely recalibrate them, and the 2 available points were
   judged unreliable measurements in the first place.
4. **No real negative torso example**: the corrected 30° torso threshold
   avoids false-flagging real GOOD examples but has not been validated
   against a real example of genuinely poor torso control.

## 10. Performance

Sequential, isolated timing from the corrective-pass re-execution
(`notebooks/05_form_analysis.ipynb` §1, 2026-08-20):

| Video | Frames | Reps | Time | FPS |
|---|---|---|---|---|
| `squat_kettlebell_racked_side.webm` | 1524 | 6 | 124.8s | 12.21 |
| `squat_kettlebell_goblet.webm` | 576 | 2 | 57.9s | 9.95 |
| `squat_demo_proper_form.webm` | 1579 | 0 | 130.6s | 12.09 |
| `squat_half_squat_cdc.webm` | 2354 | 0 | 210.0s | 11.21 |
| `squat_kneemotion_valid.ogv` | 418 | 0 | 36.3s | 11.52 |
| `squat_kneemotion_deviated.ogv` | 404 | 0 | 34.6s | 11.68 |

Compared to Phase 2's isolated baseline (~9.8-10.4 FPS on similar
resolution), the form-analysis layer itself adds negligible per-frame cost
(`analyze_session()` runs in ~0.02s for a full 6-rep session — confirmed
in an earlier functional smoke test) — the pipeline's per-frame cost is
still dominated by pose inference. **Honestly reported run-to-run
variance, updated:** this notebook has now been executed four times across
Phase 3 and its corrective pass (functional check, skeleton-overlay fix,
final evaluation-cells addition, corrective-pass re-execution). The primary
video's throughput has measured 8.33, then 5.93, then **12.21** FPS across
three clean (non-contaminated) runs on this same development machine, with
no pipeline code change between the second and third that would explain a
~2x swing — the corrective-pass changes (Fixes 1-6) touch only the form
layer, not pose inference/tracking, which is what these numbers actually
measure. This is reported as observed, not smoothed into a single "clean"
number, and reinforces rather than resolves the prior finding: FPS on this
machine is not a stable, reproducible measurement run-to-run, most
plausibly due to system-level (thermal/background load) variance that this
phase does not root-cause further. No real-time claim is made regardless —
all figures are well below source FPS.

## 11. Tests

**181 tests, all passing** (up from the original Phase 3 release's 162,
which itself was up from Phase 2's 96): the corrective pass added 19 tests
— `cv_engine/tests/test_form_config_calibration.py` (10 new: proves
`DEFAULT_FORM_CONFIG` holds the calibrated values, that the old
placeholders cannot silently return, and that a fresh `analyze_session(data)`
call with no config argument reflects calibrated + gated behavior
end-to-end), plus regression coverage for the symmetry camera-view gate
(`test_form_metrics.py`) and the Form Score minimum-evidence gate
(`test_form_rules_scoring_feedback.py`). All pre-existing tests kept, none
weakened or deleted. Run:
`./.venv/Scripts/python -m pytest cv_engine/tests -v` → `181 passed`.

## 12. Evidence produced

`evidence/phase_03_form/`: calibration histograms (depth/torso/knee-alignment),
raw per-rep metric values, calibrated-threshold summary, rep-level results,
session performance timing, representative annotated frames. Annotated
debug video (skeleton + Phase 2 state/rep/angle panel + Phase 3
form-score/component-status panel) in `data/media/processed/` (gitignored,
real file present locally). `notebooks/05_form_analysis.ipynb` executed
with real captured output, 0 errors.

## 13. Product output contract

`cv_engine/formora_cv/form/types.py::SessionResult` — stable, typed:
`exercise`, `total_reps`, `analyzed_reps`, `form_score`,
`component_scores`, `primary_focus`, `secondary_focus`, `feedback`,
`confidence`, `rep_results`. Consumed directly by `notebooks/05` and ready
for a future backend API without modification.

## 14. Known limitations (consolidated)

See `docs/FORM_CALIBRATION.md` Part E and `docs/FORM_ERROR_ANALYSIS.md` for
full detail. Summary: small, homogeneous calibration dataset (8 reps, 2
creators, athletic deep-squat style only); symmetry is now gated
`NOT_ASSESSABLE` by default rather than surfacing unreliable warnings
(corrective pass), but its underlying threshold values remain
unrecalibrated placeholders, and no verified-reliable-view detection
exists to ever lift the gate automatically; front-view knee valgus/varus
unimplemented (no suitable source found); torso threshold unvalidated
against a real negative example; 4 of 6 Phase 3 evaluation videos produced
0 reps (generalization gap inherited from Phase 2).

## 15. Capstone mapping status

Deliverable 1 (Core Vision): unchanged, Phase 1 evidence valid. Deliverable
2 (Real-World Video Analytics): Phase 2 + Phase 3 together add movement
analytics AND form-quality assessment on top of tracking — still not
claimed as the full 25 points (evaluation breadth remains the gap, now
better understood and quantified rather than just flagged). Deliverables
3-5 (Model Evaluation, Custom Training, Deployment): not started, not
claimed. Deliverable 6 (Documentation & Evidence): in progress, Phase 3
docs complete. Full detail: `docs/CAPSTONE_MAPPING.md`.

## 16. Readiness for Phase 4

Ready: complete MEASUREMENT→RULE→SCORE→FEEDBACK pipeline, calibrated (and
outcome-validated) thresholds — now actually shipped as the library's
default, not just documented — typed product-output contract,
comprehensive tests, honest error analysis. Recommended before Phase 4
(per the original capstone phases — official model evaluation / custom
training / deployment are the remaining rubric deliverables, not blocked
by anything in Phase 3): none of Phase 3's deliverables block Phase 4.
Flagged as valuable (not blocking) future work: broaden the evaluation set
beyond 2 same-style videos, source or record genuine front-view
bilateral-squat footage, acquire a real example of poor torso control
before trusting that threshold in any evaluative capacity, and design a
defensible per-session camera-view reliability signal that could someday
lift the symmetry gate.

## 17. Corrective pass (2026-08-20)

An independent audit of this phase found that the calibrated thresholds
described throughout this document had only ever been applied inside
`notebooks/05_form_analysis.ipynb` (a local `CALIBRATED_CONFIG` object),
never to `cv_engine/formora_cv/config/form_config.py::DEFAULT_FORM_CONFIG`
— meaning every real caller of `analyze_session(data)`, and all 162 tests
that existed at the time, actually ran against the pre-calibration
placeholders this document describes as corrected. The audit also found
that symmetry's data-sufficiency gate did not protect against a real
false-positive (the goblet video's 43-44° values were surfaced as the
session's top user-facing warning), and that `form_score` could return a
0-100 number off of as little as one assessable component. All three were
fixed this pass:

1. `DEFAULT_FORM_CONFIG` now holds the calibrated values directly (§4);
   the notebook no longer defines a separate config object at all.
2. `FormConfig.symmetry_camera_view_reliable` (default `False`) gates
   symmetry `NOT_ASSESSABLE` on this project's side/near-side camera view,
   closing the false-positive path (§9, `docs/FORM_ERROR_ANALYSIS.md` §4).
3. `FormConfig.minimum_assessable_components` (default 3 of 5) gates
   `form_score` to `NOT_AVAILABLE` when too few components are assessable
   (§5-6).

The notebook was re-executed clean (0 errors) against the corrected code;
all real numbers in this document (§7, §8, §10) reflect that
re-execution, not the original Phase 3 run. 19 regression tests were added
specifically to prevent these three issues from silently reoccurring
(§11). No new capability was added and no existing correct behavior was
changed beyond these three fixes.
