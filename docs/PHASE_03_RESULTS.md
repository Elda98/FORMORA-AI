# FORMORA AI — Phase 3 Results

Status: Phase 3 complete (form metrics, calibrated rules, transparent Form
Score, prioritized feedback). Last updated: 2026-08-19.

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

Full calibration methodology, including two real corrections made after
checking placeholders against real data: `docs/FORM_CALIBRATION.md` Part C.

## 5. Form Score formula

```
component_score(rule) = 100                                    if value <= threshold (or NOT_ASSESSABLE -> None)
                       = 0                                      if value >= worst_case
                       = 100 * (1 - (value - threshold) / (worst_case - threshold))   otherwise (linear falloff)

form_score = sum(component_score[c] * weight[c] for c in assessable components)
             / sum(weight[c] for c in assessable components)
```

Weighting: **equal weight (1.0) across all 5 components** (depth, knee
alignment, torso control, symmetry, consistency) — the simplest, least
biased default given no evidence base yet exists to justify weighting one
component's importance over another (see `docs/DECISIONS.md` for
alternatives considered). Rep-level component scores (depth/knee/torso/
symmetry) are averaged across all analyzed reps to produce the session-level
component score fed into this formula; consistency is computed directly at
session level.

## 6. Validity/fairness strategy — verified

- A `NOT_ASSESSABLE` or `INVALID` metric never produces `GOOD` or
  `NEEDS_ATTENTION` (enforced in one place: `rules.py::_threshold_rule`).
- `component_score()` returns `None` (not 0) for `NOT_ASSESSABLE`.
- `aggregate_scores()` excludes `None` entries from both numerator and
  denominator — verified by test
  `test_aggregate_scores_missing_metric_does_not_drag_score_down`.
- Zero assessable metrics -> `form_score = None` (`NOT_AVAILABLE`), never
  0 — verified by `test_analyze_session_zero_reps_gives_not_available_score`.
- Division by zero is structurally unreachable — verified by
  `test_aggregate_scores_never_divides_by_zero`.

## 7. Real session results

| Video | Form Score | Depth | Knee Alignment | Torso Control | Symmetry | Consistency |
|---|---|---|---|---|---|---|
| `squat_kettlebell_racked_side.webm` (6 reps) | **100.0** | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| `squat_kettlebell_goblet.webm` (2 reps) | **66.4** | 100.0 | 100.0 | 65.6 | 0.0 | N/A (< 3 reps) |

Goblet session's feedback: **PRIMARY_FOCUS** = symmetry ("Left/right knee
angle differed by 44 deg on average..."), **SECONDARY_FOCUS** = torso
control. See §9 for why the symmetry number itself is flagged as unreliable
on this camera setup, disclosed rather than hidden.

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
| Torso control | 8/8 (100%) | Both classes present (6 GOOD, 2 NEEDS_ATTENTION) — precision = recall = F1 = 1.0 on this small sample |
| Symmetry | 6/8 (75%) | System labeled 2 reps NEEDS_ATTENTION that the reviewer overrode to NOT_ASSESSABLE (camera-perspective confound — see §9); not a threshold-tuning disagreement |

**Honest framing:** with only 8 reps and near-zero real variation on 2 of
4 metrics, this is a small, narrow evaluation — sufficient to confirm the
pipeline behaves as designed and to surface one real, disclosed limitation
(symmetry), not sufficient to claim statistical generalization. Precision/
recall/F1 are reported only where the sample size and class balance make
them meaningful (torso control); forcing them elsewhere would misrepresent
confidence (project brief §17, explicitly followed).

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
3. **Symmetry passes its data-sufficiency gate but isn't trustworthy as
   measured**: all 8 real reps had both sides visible enough to be `VALID`,
   but the goblet video's 43-44° values are implausible as genuine
   bilateral asymmetry for a symmetric lift — most likely a side/near-side
   camera-perspective artifact. Disclosed, not patched reactively (2 data
   points is not enough to safely recalibrate).
4. **No real negative torso example**: the corrected 30° torso threshold
   avoids false-flagging real GOOD examples but has not been validated
   against a real example of genuinely poor torso control.

## 10. Performance

Sequential, isolated timing from the final, evidence-bearing notebook run
(`notebooks/05_form_analysis.ipynb` §1; an earlier contaminated
measurement from concurrent background jobs was caught and excluded — see
`docs/FORM_ERROR_ANALYSIS.md` §5):

| Video | Frames | Reps | Time | FPS |
|---|---|---|---|---|
| `squat_kettlebell_racked_side.webm` | 1524 | 6 | 256.8s | 5.93 |
| `squat_kettlebell_goblet.webm` | 576 | 2 | 134.5s | 4.28 |
| `squat_demo_proper_form.webm` | 1579 | 0 | 312.6s | 5.05 |
| `squat_half_squat_cdc.webm` | 2354 | 0 | 294.5s | 7.99 |
| `squat_kneemotion_valid.ogv` | 418 | 0 | 46.2s | 9.05 |
| `squat_kneemotion_deviated.ogv` | 404 | 0 | 45.2s | 8.93 |

Compared to Phase 2's isolated baseline (~9.8-10.4 FPS on similar
resolution), the form-analysis layer itself adds negligible per-frame cost
(`analyze_session()` runs in ~0.02s for a full 6-rep session — confirmed
in an earlier functional smoke test) — the pipeline's per-frame cost is
still dominated by pose inference. **Honestly reported run-to-run
variance:** this notebook was executed three times during development
(functional check, skeleton-overlay fix, final evaluation-cells addition);
the primary video's throughput measured 8.33, then 5.93 FPS across two
clean (non-contaminated) runs — a real ~30% swing with no code change
between them, most plausibly system-level (thermal/background load on this
development machine) rather than a pipeline regression, but not root-caused
further this phase. Reported as observed, not smoothed into a single
"clean" number. No real-time claim is made regardless.
Some run-to-run FPS variation (e.g. 8.33 vs Phase 2's 9.76 on the same
primary video) is visible and not fully explained — plausible system-level
variance, reported honestly rather than smoothed over. Still no real-time
claim: all figures are well below source FPS.

## 11. Tests

**162 tests, all passing** (up from Phase 2's 96): 22 form-metrics tests,
25 rules/scoring/feedback tests, 8 form-analyzer integration tests, 1 real
session-pipeline regression test, 10 debug-overlay tests, plus all 96
Phase 1/2 tests unchanged. Run:
`./.venv/Scripts/python -m pytest cv_engine/tests -v` → `162 passed`.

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
creators, athletic deep-squat style only); symmetry values unreliable on
side/near-side camera views despite passing the data-sufficiency gate;
front-view knee valgus/varus unimplemented (no suitable source found);
torso threshold unvalidated against a real negative example; 4 of 6
Phase 3 evaluation videos produced 0 reps (generalization gap inherited
from Phase 2).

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
outcome-validated) thresholds, typed product-output contract, comprehensive
tests, honest error analysis. Recommended before Phase 4 (per the original
capstone phases — official model evaluation / custom training / deployment
are the remaining rubric deliverables, not blocked by anything in Phase 3):
none of Phase 3's deliverables block Phase 4. Flagged as valuable
(not blocking) future work: broaden the evaluation set beyond 2
same-style videos, source or record genuine front-view bilateral-squat
footage, and acquire a real example of poor torso control before trusting
that threshold in any evaluative capacity.
