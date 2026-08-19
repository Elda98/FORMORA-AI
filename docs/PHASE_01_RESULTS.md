# FORMORA AI — Phase 1 Results

Status: Phase 1 complete. Last updated: 2026-08-19.

This document is the technical write-up for Phase 1 (CV foundation: pose
inference + video tracking). Every number below comes from an executed
notebook or command captured in this session — nothing here is estimated
or invented. See `evidence/phase_01_pose/` for the raw artifacts.

## 1. Dependency installation & verification

Blocked initially: `pip install ultralytics pandas matplotlib` into the
global Python failed with `OSError: [Errno 28] No space left on device` —
the `C:` drive was at 0 bytes free. Resolved by creating a virtual
environment on `D:` (`D:\FORMORA AI\.venv`), per `docs/DECISIONS.md` D006,
confirmed with the user before acting.

Verified import + version check (real output, `notebooks/01_pose_inference.ipynb` cell 3):

| Package | Version |
|---|---|
| Python | 3.14.4 |
| torch | 2.12.0+cpu |
| torchvision | 0.27.0+cpu |
| opencv (cv2) | 5.0.0 |
| numpy | 2.5.2 |
| pandas | 3.0.5 |
| matplotlib | 3.11.1 |
| ultralytics | 8.4.122 |
| CUDA available | False |

All imports succeeded; `from ultralytics import YOLO` verified separately.
Full transitive dependency freeze: `evidence/phase_01_pose/environment_freeze.txt`.

A redundant `opencv-python` (GUI variant) got pulled in as an Ultralytics
transitive dependency alongside our intended `opencv-python-headless`; this
was uninstalled and headless force-reinstalled to avoid two packages
providing the same `cv2` module (see `docs/DECISIONS.md`-adjacent note in
this session — not a formal ADR, just a cleanup step).

## 2. Model selection

**Selected: `yolo26n-pose`** — see `docs/DECISIONS.md` D007 for the full
rationale. Summary:

- Newest model generation bundled with installed Ultralytics 8.4.122
  (`ultralytics/cfg/models/26/yolo26-pose.yaml`), confirmed by inspecting
  the package directly rather than assuming from training-data knowledge.
- Nano (`n`) scale: smallest official pose variant.
- Task: `pose`. Classes: `{0: 'person'}`.
- Keypoint shape: `[17, 3]` — COCO-17 layout `(x, y, visibility)`.
- Loaded parameter count (measured): **3,679,464**.
- Weights file size: **7.51 MB**.
- Source: official Ultralytics GitHub release asset
  (`https://github.com/ultralytics/assets/releases/download/v8.4.0/yolo26n-pose.pt`)
  — downloaded for real on first load, not a stub.
- Model load time (measured, warm cache): **0.09–0.13 s** on CPU.

### Keypoint index mapping (verified, not assumed)

Order copied verbatim from the `kpt_names` block of the Ultralytics-bundled
`coco-pose.yaml` (the dataset this checkpoint's pretraining is based on):

```
 0: nose            6: right_shoulder   12: right_hip
 1: left_eye        7: left_elbow       13: left_knee
 2: right_eye       8: right_elbow      14: right_knee
 3: left_ear        9: left_wrist       15: left_ankle
 4: right_ear      10: right_wrist      16: right_ankle
 5: left_shoulder   11: left_hip
```

## 3. Media acquired

See `data/images/metadata/image_manifest.md`, `data/media/metadata/video_manifest.md`,
and `data/media/metadata/CREDITS.md` for full per-asset detail. Summary:

- **4 real squat photographs** from Wikimedia Commons (2 U.S. federal
  government public-domain press photos, 2 CC BY 2.0 Flickr photos),
  4118×2883 up to 6016×4016 resolution, covering front/side/back angles and
  both genders.
- **4 real squat video clips** from Wikimedia Commons (CC BY 3.0, CC BY-SA
  3.0, Public Domain/CDC, CC BY-SA 4.0), 7–79 seconds each, 320×240 up to
  1280×720, covering weighted barbell, bodyweight, half-squat, and
  kettlebell-goblet variants.
- **Coverr was excluded entirely** (per `docs/MEDIA_RESEARCH.md`) — its
  license explicitly bans AI/dataset use.
- Download hit Wikimedia's rate limit (HTTP 429) after 2 rapid requests;
  resolved with a descriptive `User-Agent` header and ~8s spacing between
  requests, not by bypassing the limit.

## 4. Image inference results (Notebook 01)

4/4 real images processed successfully. Real measured results:

| Image | People detected | Primary conf. | Inference time |
|---|---|---|---|
| squat_flickr_backview.jpg | 1 | 0.903 | 280.5 ms |
| squat_flickr_embhoo.jpg | 6 | 0.931 | 181.1 ms |
| squat_marine_barbell.jpg | 8 | 0.844 | 143.6 ms |
| squat_mcas_iwakuni_weighted.jpg | 5 | 0.882 | 198.9 ms |

Mean inference time: **201 ms/image** (full resolution, up to 6016×4016,
no resizing applied — a real-world worst case, not a best case).

Notable honest result: on the back-view image, face/eye keypoints scored
very low confidence (nose 0.027, left_eye 0.013, right_eye 0.004) since the
face isn't visible from behind, and ankle keypoints scored near-zero
(0.002, 0.001) since the feet are cropped out of frame — the model
correctly expressed low confidence rather than hallucinating confident
positions. This is real model behavior, kept in the evidence unmodified.

Evidence: `evidence/phase_01_pose/annotated_*.jpg` (4 files),
`evidence/phase_01_pose/image_inference_timing.csv`.

## 5. Video tracking results (Notebook 02)

### Primary clip: `squat_demo_proper_form.webm`

- 960×540, 29.97 fps source, 1,609 frames, 53.7s duration.
- **1,579 frames processed** (some frames excluded — see note below),
  wall-clock **151.8 s**, sum of pure inference **133.6 s**.
- **Processing FPS: 10.4** vs. source 29.97 fps → **real-time factor 0.347**
  (i.e., ~2.9x slower than real time). Documented honestly, no real-time
  claim made.
- Mean per-frame inference: **84.6 ms**.
- Tracking: **1,315/1,579 frames** had a detected primary person; **254
  frames had zero detections**. **9 distinct track IDs** were assigned to
  the primary subject across the clip (**18 ID changes**).

**Honest limitation found:** inspecting the representative-frame grid
(`evidence/phase_01_pose/video_representative_frames.jpg`) revealed this
clip's title ("Squats Wikipedia — How to do a proper squat!") is
misleading — much of the footage is tight close-ups of feet/legs or
inconsistent framing, not a clean continuous side-view of the full body.
This, not a pipeline defect, is the primary cause of the zero-detection
frames and ID switches: YOLO Pose correctly declines to report a person
when no recognizable human silhouette is in frame. **Action for later
phases:** prefer `squat_marine_barbell` / `squat_mcas_iwakuni_weighted`-style
consistently-framed footage (or record our own) for rep-counting/form-
analysis work in Phase 3+, where consistent framing matters far more than
it does for this phase's inference/tracking baseline.

### Second clip: `squat_kettlebell_goblet.webm` (viewpoint/equipment diversity)

- 640×480, 25 fps source, 576 frames processed, wall-clock **57.5 s**.
- **Processing FPS: 10.0** (consistent with the primary clip's throughput).
- **Tracking: perfectly stable — a single track ID (`1`) for all 576
  frames.** Confirms the pipeline works cleanly given consistent framing;
  the primary clip's ID churn is a footage-quality issue, not a systematic
  tracker bug.

### CPU performance summary (both clips)

| Metric | Primary clip (960×540) | Second clip (640×480) |
|---|---|---|
| Processing FPS | 10.4 | 10.0 |
| Source FPS | 29.97 | 25.0 |
| Real-time factor | 0.35x | 0.40x |

**This is a CPU-only development baseline. It is honestly slower than
real time** (consistent with the no-GPU environment documented in Phase 0,
`docs/DECISIONS.md` D001). Future optimization options (not done in Phase
1): smaller input resolution, frame skipping/subsampling, exporting to
ONNX/OpenVINO for CPU-optimized inference (Phase 8 deliverable).

Evidence: `data/media/processed/squat_demo_proper_form_annotated.mp4`,
`data/media/processed/squat_kettlebell_goblet_annotated.mp4` (both real
annotated output videos, not committed to Git — see `.gitignore`),
`evidence/phase_01_pose/video_frame_timing.csv`,
`evidence/phase_01_pose/video_representative_frames.jpg`.

## 6. Multiple-people handling

Both test images and videos frequently contained multiple people (up to 8
in `squat_marine_barbell.jpg` — a group fitness event photo). Per
`docs/DECISIONS.md` D008, the system deterministically selects a single
"primary" person via `largest_bbox` (configurable to `highest_confidence`)
— see `cv_engine/formora_cv/inference/keypoints.py::select_primary_person`.
This was verified correct in practice: in every multi-person test image,
the largest-bbox selection correctly identified the actual squatting
subject in the foreground over bystanders/spectators in the background
(visible in the annotated evidence images — the primary subject gets a
highlighted box+label, others get thin gray boxes).

Multi-user workout analytics (analyzing more than one person per session)
is explicitly out of scope for the MVP and not implemented.

## 7. Error handling implemented

`cv_engine/formora_cv/exceptions.py` defines specific exception types, all
raised (never silently swallowed) at input/output boundaries:

| Exception | Raised when |
|---|---|
| `InputNotFoundError` | Image or video file path does not exist |
| `UnreadableMediaError` | File exists but OpenCV can't decode it (corrupt file, invalid/empty frame) |
| `UnsupportedInputError` | File extension isn't a supported image/video type |
| `NoPersonDetectedError` | Reserved for callers that want to treat zero-person frames as an error (not raised internally — `parse_ultralytics_result` returns an empty list instead, so callers choose how to handle it) |

All verified by automated tests (§8), including: missing file, unsupported
extension, corrupt/unreadable file, `None`/empty frame passed directly,
zero detections, multiple detections.

## 8. Automated tests

**29 tests, all passing** (`cv_engine/tests/`, run via `pytest`):

- `test_keypoints.py` (9 tests): result parsing (zero/one/multiple
  detections, track IDs), all-17-keypoints-present shape check, primary-
  person selection (both strategies + unknown-strategy error), keypoint
  confidence flag.
- `test_pose_inference.py` (6 tests): missing file, unsupported extension,
  unreadable file, invalid/empty frame — plus **one real integration test**
  running the actual model on a real downloaded image (no mocks).
- `test_video_io.py` (6 tests): missing file, unsupported extension,
  corrupt file — plus real-file metadata and frame-iteration integration
  tests against an actual downloaded video.
- `test_video_tracker.py` (3 tests): invalid-frame handling, plus a real
  integration test confirming track IDs are assigned over real frames.
- `test_visualization.py` (5 tests): invalid-frame errors, no-person case
  doesn't crash, drawing actually modifies pixels, input frame is never
  mutated.

Run: `./.venv/Scripts/python -m pytest cv_engine/tests -v` → `29 passed`.

## 9. Failures encountered (honest log)

1. **`C:` drive full** blocking global pip install — resolved via venv on
   `D:` (D006), not by deleting anything on `C:`.
2. **Wikimedia HTTP 429 rate limit** after 2 rapid downloads — resolved
   with a proper `User-Agent` header and request spacing.
3. **`opencv-python` + `opencv-python-headless` both installed** (transitive
   dependency conflict) — resolved by uninstalling the GUI variant.
4. **ByteTrack's `lap` dependency auto-installed mid-run** the first time
   `model.track()` was called (Ultralytics auto-update behavior) — the
   very first tracked frame took ~5s because of this; pre-installed `lap`
   explicitly afterward so this isn't a surprise in future runs.
5. **Misleadingly-framed primary test video** (see §5) — a real limitation
   of the acquired footage, not the pipeline, documented rather than hidden
   or worked around by picking a different "primary" clip after the fact.
6. **IPython history logging failed** during notebook execution
   (`sqlite3.OperationalError: database or disk is full`, again `C:`) —
   non-fatal, IPython disabled history logging and execution continued
   normally; noted here for transparency since it appears in raw logs.

## 10. Decisions made this phase

See `docs/DECISIONS.md` D006 (venv on D:), D007 (yolo26n-pose model
choice), D008 (ByteTrack + largest_bbox primary-person strategy) for full
entries.

## 11. Capstone evidence produced

Maps to `docs/CAPSTONE_MAPPING.md` Deliverable 1 (Core Vision Tasks &
Inference) and lays initial foundation for Deliverable 2 (Real-World
Solution & Video Analytics — full 25 points require the exercise movement
logic and analytics from later phases, not claimed complete here). See
`docs/EVIDENCE_MATRIX.md` for the updated per-deliverable status.

## 12. What's next (Phase 2 prerequisites)

Per `docs/DEVELOPMENT_PLAN.md`, Phase 2 (in this document's numbering,
"Phase 3 — Squat Geometry, State Machine & Rep Counting" in the original
plan) needs:

- The `cv_engine/formora_cv/geometry/` module (joint angle calculation from
  keypoints) — not built yet.
- Consistently-framed evaluation footage — informed by this phase's finding
  that `squat_marine_barbell` / `squat_mcas_iwakuni_weighted`-style full-body,
  stable framing is far more usable than the primary video used here.
  Consider acquiring or recording additional full-body side-view squat
  video specifically for rep-counting calibration.
- Threshold calibration strategy execution (docs/PROJECT_BLUEPRINT.md §5.3)
  against real angle traces from this phase's tracking output.
