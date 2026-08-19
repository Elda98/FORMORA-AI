# FORMORA AI — Keypoint Schema Contract

Status: Formalizes what Phase 1 verified. This is the authoritative contract
for keypoint indices/names used anywhere in `cv_engine`. Last updated: 2026-08-19 (Phase 2).

## 1. Source of truth

The model in use (`yolo26n-pose`, see `docs/DECISIONS.md` D007) is
pretrained on COCO-Pose. Its keypoint order was verified directly from the
`kpt_names` block of the Ultralytics-bundled `coco-pose.yaml`
(`ultralytics/cfg/datasets/coco-pose.yaml`) during Phase 1 — not assumed
from memory or documentation. Every model loaded via
`cv_engine/formora_cv/inference/model_loader.py` reports `kpt_shape: [17, 3]`
(17 keypoints, each `(x, y, visibility)`), matching this contract.

The canonical name list lives in code at
`cv_engine/formora_cv/inference/keypoints.py::COCO_KEYPOINT_NAMES` — this
document mirrors it for reference; if the two ever disagree, the code is
authoritative and this document is stale and must be fixed.

## 2. Full 17-keypoint layout

| Index | Name | Used by Squat engine? |
|---|---|---|
| 0 | nose | No |
| 1 | left_eye | No |
| 2 | right_eye | No |
| 3 | left_ear | No |
| 4 | right_ear | No |
| 5 | left_shoulder | **Yes** (torso angle) |
| 6 | right_shoulder | **Yes** (torso angle) |
| 7 | left_elbow | No |
| 8 | right_elbow | No |
| 9 | left_wrist | No |
| 10 | right_wrist | No |
| 11 | left_hip | **Yes** (knee angle, hip angle, depth signal) |
| 12 | right_hip | **Yes** (knee angle, hip angle, depth signal) |
| 13 | left_knee | **Yes** (knee angle) |
| 14 | right_knee | **Yes** (knee angle) |
| 15 | left_ankle | **Yes** (knee angle) |
| 16 | right_ankle | **Yes** (knee angle) |

## 3. Squat engine's required keypoint subset

Per Phase 2 scope, exactly 8 of the 17 keypoints are consumed by the squat
geometry/movement engine:

```
left_shoulder, right_shoulder
left_hip,      right_hip
left_knee,     right_knee
left_ankle,    right_ankle
```

Face keypoints (nose, eyes, ears) and arm keypoints (elbows, wrists) are
**not used** — they don't contribute to squat depth/phase measurement and
including them would add noise-handling surface area without benefit. If a
future exercise (e.g., overhead press) needs wrist/elbow keypoints, that
exercise's module can consume them directly from the same `PersonPose`
object — this schema document only constrains what the *squat* engine uses.

## 4. Stable internal representation

Raw per-frame keypoints arrive as a `PersonPose.keypoints: dict[str, Keypoint]`
(see `cv_engine/formora_cv/inference/keypoints.py`, unchanged since Phase 1).
Phase 2 adds a narrower, squat-specific view on top of that:

```python
# cv_engine/formora_cv/geometry/landmarks.py
@dataclass(frozen=True)
class SquatLandmarks:
    left_shoulder: Keypoint
    right_shoulder: Keypoint
    left_hip: Keypoint
    right_hip: Keypoint
    left_knee: Keypoint
    right_knee: Keypoint
    left_ankle: Keypoint
    right_ankle: Keypoint
```

`extract_squat_landmarks(person: PersonPose) -> SquatLandmarks` pulls these
8 named keypoints out of the full 17-keypoint dict by name (never by raw
index) — this is the one place in the codebase that couples "index N means
this joint" to a human-readable name, so if a future model uses a different
keypoint order, only `COCO_KEYPOINT_NAMES` needs to change and everything
downstream (which only ever refers to keypoints by name) keeps working.

## 5. Left/right side handling

The squat is (approximately) bilaterally symmetric, but a single camera
view frequently occludes or foreshortens one side (especially in a
near-side, not perfectly-side-on, camera angle — see
`docs/SQUAT_CALIBRATION.md`). The geometry engine therefore computes
**both** left and right knee/hip angles independently wherever possible,
and a documented side-selection strategy (prefer the higher-confidence
side; see `docs/DECISIONS.md`) picks which one feeds the movement state
machine for a given frame. Torso angle uses the midpoint of both shoulders
and both hips rather than a single side, since it is less sensitive to
single-side occlusion and benefits from averaging.

## 6. Confidence semantics (unchanged from Phase 1, restated for this contract)

Each `Keypoint` carries `(x, y, confidence)` where `confidence` is the
model's own visibility/confidence score in `[0, 1]`. Phase 2's confidence
classification (`GOOD` / `LOW_CONFIDENCE` / `INVALID` — see
`docs/PHASE_02_RESULTS.md` §Confidence Strategy) is layered on top of this
raw value; the raw value itself is never modified or hidden.
