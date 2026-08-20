# FORMORA AI — Self-Collection Protocol (Proposed, Not Started)

Status: Phase 4A.5. Proposed protocol only. **No recording, collection, or
annotation has occurred.** This document exists so that IF self-collection
is later approved as a supplement to MM-Fit (`docs/CUSTOM_DATASET_DECISION.md`,
Option B), the plan is ready without needing to be designed under time
pressure. Recording will not begin until explicitly instructed separately.

---

## 1. Purpose

MM-Fit (the selected primary public dataset) is legally clear, real, and
squat-relevant, but recorded in a single lab with a fixed camera rig —
its real, disclosed weakness is diversity (`docs/CUSTOM_DATASET_DECISION.md`
§8-9). This protocol's specific purpose is to close THAT gap — varied
people, cameras, framing, and settings resembling FORMORA's actual
real-world product use case — not to replace MM-Fit or to collect data for
its own sake.

## 2. Proposed minimum target (feasibility target, not a scientific requirement)

- **5-10 participants.** Chosen as a realistic ceiling for a student
  project recruiting volunteers (consent, scheduling, and privacy overhead
  scale with participant count) while still providing more body-type/
  clothing/movement-style variation than MM-Fit's single-lab recordings.
- **2-3 camera views per participant** (e.g. side-on, near-side/45°, and
  optionally front) — side/near-side matches FORMORA's existing
  calibration assumption (`docs/SQUAT_CALIBRATION.md`); a front view would
  be genuinely new, filling the exact gap `docs/FORM_ERROR_ANALYSIS.md` §2
  already flagged as unfilled (no full-body front-view source found in
  Phase 3).
- **Multiple squat sessions per participant** (e.g. 2-3 sets of 8-12 reps
  per camera view) rather than one long take — mirrors MM-Fit's own
  set-based structure and produces natural start/stop boundaries for
  labeling.
- **Several hundred carefully sampled frames** as the actual training
  contribution (not every recorded frame — sampled at a fixed interval
  per rep to avoid near-duplicate frames dominating the set, echoing the
  QC concern in §7).

**These numbers are a project feasibility target, not a statistically
derived requirement** — if analysis during planning suggests a different
number is more defensible (e.g. fewer participants but more camera views
each), that should be chosen instead; this is a starting proposal, not a
constraint to force the final number to match.

## 3. Camera views, resolution, framing

- **Resolution:** 1080p minimum (matches or exceeds the better-quality
  existing FORMORA product videos — `squat_kettlebell_racked_side.webm` is
  640×480, so this would be a real upgrade, not a downgrade, if 1080p is
  achievable with available equipment).
- **Distance/framing:** full body visible in every frame, consistent with
  FORMORA's existing landmark requirements (`docs/KEYPOINT_SCHEMA.md` — 8
  keypoints from shoulders to ankles must all be in-frame); explicit
  framing check before each session (not assumed from camera placement
  alone).
- **Lighting:** consistent, even lighting per session (avoid strong
  backlighting — Phase 2 already documented backlit/silhouette footage as
  a real, if non-fatal, characteristic to avoid repeating unnecessarily,
  `docs/SQUAT_CALIBRATION.md`).

## 4. Exercise variation

- Bodyweight squat (matches FORMORA's primary target exercise).
- At least one loaded variant (e.g. goblet or racked, matching the two
  real calibration videos already in use) if equipment is available —
  optional, not required, since the core gap being filled is camera-angle/
  person diversity, not equipment diversity (already reasonably covered by
  Phases 2-3's existing footage).
- Deliberately include a RANGE of depth/tempo/form quality across
  participants (not everyone instructed to perform a "perfect" rep) — this
  is what would let a held-out test set eventually distinguish good vs.
  needs-attention form, a real gap `docs/FORM_ERROR_ANALYSIS.md` §3
  already flagged (no real negative torso example exists in the current
  calibration set).

## 5. Body visibility requirements

Every frame used for training must have all 8 FORMORA-relevant keypoints
(shoulders, hips, knees, ankles) visible or at minimum estimable — frames
with partial occlusion (e.g. cropped feet) should still be recorded
(realistic) but flagged during QC (§7) rather than silently included as if
fully visible.

## 6. Annotation strategy

- **Format:** COCO-17 keypoints directly (no schema-mapping needed, unlike
  MM-Fit) — annotate natively in the format FORMORA already uses, either
  via manual annotation (e.g. CVAT, Roboflow's own annotation tool used
  purely as an annotation UI, not as the blocked dataset-hosting path) or
  via a bootstrap-and-correct workflow: run the existing `yolo26n-pose.pt`
  baseline to generate initial keypoint proposals, then have a human
  correct errors — faster than annotating from scratch, and consistent
  with how many real annotation pipelines work, as long as the correction
  step is real and not skipped.
- **Bounding boxes:** drawn directly around each visible person (a real
  box, not derived from keypoint extent the way MM-Fit's would need to be
  — see `docs/CUSTOM_DATASET_DECISION.md` §5).
- **Visibility flags:** set per-keypoint honestly (0/1/2) based on actual
  occlusion in each frame — not defaulted uniformly, unlike the MM-Fit
  conversion's necessary approximation.

## 7. Quality control (automated where practical)

- **Corrupt image detection:** attempt to open every image with PIL;
  reject unreadable files.
- **Annotation validation:** every label line has the exact expected field
  count for `kpt_shape=[17,3]` (mirrors the validator already written in
  `cv_engine/tests/test_dataset_audit.py::_parse_yolo_pose_line`).
- **Missing/invalid keypoints:** flag any keypoint coordinate outside
  `[0,1]` normalized range or NaN.
- **Bounding-box validity:** width/height > 0, fully within image bounds.
- **Duplicate/near-duplicate detection:** exact-duplicate via file hash
  (mirrors `notebooks/06_dataset_audit.ipynb` §5); near-duplicate via a
  simple perceptual-hash or frame-interval sampling rule (e.g. never two
  frames within N frames of each other from the same rep) to avoid
  training-set redundancy inflating apparent dataset size without adding
  real signal.
- **Class/keypoint consistency:** single `person` class throughout;
  keypoint count/order matches COCO-17 exactly (same check as
  `test_coco_pose_yaml_kpt_names_match_product_keypoint_order`, reusable
  against any new annotation file).

## 8. Train/validation/test split

**Person-level split, decided BEFORE any training or evaluation, never
after looking at results** (matches the phase's explicit rule and MM-Fit's
own recommended session-level split, `docs/CUSTOM_DATASET_DECISION.md`
§6): entire participants assigned to train, validation, or test — never a
single participant's frames split across roles, to avoid the same person's
appearance/body-type leaking between splits. Proposed ratio: roughly
60/20/20 by participant, adjusted once the real participant count (§2) is
known.

## 9. Consent / usage considerations

- Written, informed consent from every participant before recording,
  explicitly covering: what the footage will be used for (training a
  computer-vision pose model, potential inclusion in a capstone project
  submission and its evidence), how long it will be retained, and that
  participation is voluntary and revocable.
- No participant identity claims are made in any documentation, evidence
  CSV, or evaluation label — data referenced by session/participant ID
  only, never by name, consistent with how MM-Fit's own frame filenames
  are anonymized session codes (`w00`-`w20`), not participant names.
- Face visibility: acceptable if consented to, but the CV pipeline itself
  never uses facial keypoints (Phase 2's squat engine only consumes
  shoulders/hips/knees/ankles per `docs/KEYPOINT_SCHEMA.md` §3) — so
  blurring faces post-hoc is a viable option if a participant prefers it,
  without any loss of technical usefulness.

## 10. Explicit non-claims

This is a proposal. No participants have been recruited, no camera
equipment has been reserved, no recording has occurred, and no dates are
committed. Numbers in §2 are a feasibility target the user should adjust
based on actual constraints (available participants, equipment, time)
before any collection begins.
