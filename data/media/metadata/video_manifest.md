# Acquired Squat Video Manifest (Phase 1 + Phase 2 + Phase 3)

Downloaded 2026-08-19 from Wikimedia Commons via its public MediaWiki API
(`commons.wikimedia.org/w/api.php`, no authentication/API key required).
All files verified with `ffprobe` after download (values below are measured,
not copied from the source page). All licenses are Wikimedia Commons
"reviewed" licenses on the Category:Back squats / strength-training pages —
none carry an AI/ML-training restriction (unlike Coverr, which was excluded
per `docs/MEDIA_RESEARCH.md`).

---

### 1. `squat_demo_weighted_short.webm`
- **Source page:** https://commons.wikimedia.org/wiki/File:Squat_-_exercise_demonstration_video.webm
- **Direct file:** https://upload.wikimedia.org/wikipedia/commons/5/5c/Squat_-_exercise_demonstration_video.webm
- **Creator/uploader:** FitnessScape (YouTube: "Half Rack Workout"), re-uploaded to Commons by user Prototyperspective
- **License:** CC BY 3.0 — attribution required: "FitnessScape / Half Rack Workout"
- **Measured:** codec vp9, 1280×720, 30 fps, 7.10 s, 564,942 bytes
- **Orientation:** landscape
- **Camera angle:** front-ish/slight angle, single subject, weighted squat
- **Body coverage:** full body visible
- **Suitability for pose estimation:** Good — clean single-subject clip, but very short (7 s ≈ 1 rep); best used as a quick sanity-check clip, not for rep-counting.

### 2. `squat_demo_proper_form.webm`
- **Source page:** https://commons.wikimedia.org/wiki/File:Squats_Wikipedia.webm
- **Direct file:** https://upload.wikimedia.org/wikipedia/commons/2/21/Squats_Wikipedia.webm
- **Creator/uploader:** Commons user CRiles23 (self-published work)
- **License:** CC BY-SA 3.0 — attribution required, share-alike applies to derivatives
- **Measured:** codec vp8, 960×540, 29.97 fps, 53.67 s, 14,763,768 bytes
- **Orientation:** landscape
- **Camera angle:** side-on, single subject, bodyweight squat demonstration ("How to do a proper squat!")
- **Body coverage:** full body visible
- **Suitability for pose estimation:** Best primary clip — longest duration with clear side profile, good for multi-rep tracking/state-machine testing later.

### 3. `squat_half_squat_cdc.webm`
- **Source page:** https://commons.wikimedia.org/wiki/File:Muscle_Strengthening_at_Home_-_Half_squat.webm
- **Direct file:** https://upload.wikimedia.org/wikipedia/commons/a/ae/Muscle_Strengthening_at_Home_-_Half_squat.webm
- **Creator/uploader:** U.S. Centers for Disease Control and Prevention (CDC)
- **License:** Public Domain (U.S. federal government work) — no attribution legally required, credited anyway as good practice
- **Measured:** codec vp8, 320×240, 29.97 fps, 78.60 s, 6,432,925 bytes
- **Orientation:** landscape
- **Camera angle:** front-facing, single subject, half-squat variant
- **Body coverage:** full body visible
- **Suitability for pose estimation:** Longest clip (most reps), safest possible license, but lowest resolution of the set — useful for testing pipeline robustness at lower input resolution.

### 4. `squat_kettlebell_goblet.webm`
- **Source page:** https://commons.wikimedia.org/wiki/File:Kettlebell_Goblet_Squat.webm
- **Direct file:** https://upload.wikimedia.org/wikipedia/commons/c/c3/Kettlebell_Goblet_Squat.webm
- **Creator/uploader:** Taco Fleur (Cavemantraining.com), Commons user Taco_fleur — "Items with VRTS permission confirmed"
- **License:** CC BY-SA 4.0 — attribution required
- **Measured:** codec vp8, 640×480, 25 fps, 23.11 s, 3,197,075 bytes
- **Orientation:** landscape
- **Camera angle:** side-on, single subject, kettlebell goblet squat (equipment/variant diversity vs. the other three clips)
- **Body coverage:** full body visible
- **Suitability for pose estimation:** Good — different equipment/hold position than the barbell/bodyweight clips, useful for variety testing.

### 5. `squat_kettlebell_racked_side.webm` (added Phase 2)
- **Source page:** https://commons.wikimedia.org/wiki/File:Kettlebell_Racked_Squats_(side_view).webm
- **Direct file:** https://upload.wikimedia.org/wikipedia/commons/9/93/Kettlebell_Racked_Squats_%28side_view%29.webm
- **Creator/uploader:** Taco Fleur (Cavemantraining.com), same creator as `squat_kettlebell_goblet.webm`
- **License:** CC BY-SA 4.0 — attribution required
- **Measured:** codec vp8, 640×480, 30 fps, 50.86 s, 7,368,364 bytes
- **Orientation:** landscape
- **Camera angle:** side view (confirmed both by the title AND by visual review of a sampled frame-grid contact sheet — see `docs/SQUAT_CALIBRATION.md`), single subject, kettlebell racked squat, outdoor beach setting
- **Body coverage:** full body visible throughout
- **Suitability for pose estimation:** **Primary Phase 2 calibration video** — 6 clear, complete, well-spaced squat cycles confirmed both visually and via independently-computed knee-angle/hip-depth signals agreeing with each other. Stable fixed camera, consistent lighting (backlit/silhouette — sharp edges, low internal-detail visibility, a documented characteristic not a defect).

### 6. `squat_kneemotion_valid.ogv` (added Phase 3)
- **Source page:** https://commons.wikimedia.org/wiki/File:Validity-and-inter-rater-reliability-of-medio-lateral-knee-motion-observed-during-a-single-limb-1471-2474-11-265-S1.ogv
- **Direct file:** https://upload.wikimedia.org/wikipedia/commons/8/8f/Validity-and-inter-rater-reliability-of-medio-lateral-knee-motion-observed-during-a-single-limb-1471-2474-11-265-S1.ogv
- **Creator:** Ageberg E, Bennell K, Hunt M, Simic M, Roos E, Creaby M — supplementary video from a peer-reviewed clinical study, *BMC Musculoskeletal Disorders* 2010, DOI 10.1186/1471-2474-11-265
- **License:** CC BY 2.0 — attribution required
- **Measured:** codec theora, 640×480, 25 fps, 16.72 s, 1,104,721 bytes
- **Orientation:** landscape
- **Camera angle:** genuine FRONT view (confirmed by frame-grid review) — the only front-view candidate found across two acquisition passes
- **Body coverage:** tightly cropped to mid-torso-through-feet ONLY — no shoulders, minimal hip visible in any frame
- **Suitability for pose estimation:** Single-limb (unilateral) mini-squat, not the bilateral squat FORMORA targets. Used specifically for front-view knee-alignment error analysis (docs/FORM_ERROR_ANALYSIS.md), not for rep-counting/full-form evaluation — the tight crop makes shoulder-dependent metrics (torso control) inherently NOT_ASSESSABLE regardless of pipeline quality.

### 7. `squat_kneemotion_deviated.ogv` (added Phase 3)
- **Source page:** https://commons.wikimedia.org/wiki/File:Validity-and-inter-rater-reliability-of-medio-lateral-knee-motion-observed-during-a-single-limb-1471-2474-11-265-S2.ogv
- **Direct file:** https://upload.wikimedia.org/wikipedia/commons/5/5f/Validity-and-inter-rater-reliability-of-medio-lateral-knee-motion-observed-during-a-single-limb-1471-2474-11-265-S2.ogv
- **Creator/license:** same study/authors as above, CC BY 2.0
- **Measured:** codec theora, 640×480, 25 fps, 16.16 s, 1,052,098 bytes
- **Content:** companion clip visibly showing the medial-collapse ("knee-medial-to-foot") case for contrast against the S1 clip's clean knee track
- **Suitability:** same framing constraints and use as `squat_kneemotion_valid.ogv` above

## Not used from this research pass

- A broader Phase 2 search (`docs/SQUAT_CALIBRATION.md`-adjacent research)
  found several other Cavemantraining clips (Cossack squats, overhead
  variants, combo lifts) — not used because they're squat *variants* with
  different kinematics than the bilateral squat FORMORA targets, or too
  short (<30s, likely 1-2 reps) for meaningful rep-count evaluation.
- `single-leg squat` clips were identified but not downloaded — a different
  exercise variant than the bilateral squat FORMORA targets.
- The 174s/224s multi-exercise Half Rack / Power Rack videos were not used —
  not squat-specific (mixed exercises), and one carried a "License review
  needed" Commons category flag.
- `squat_demo_proper_form.webm` and `squat_half_squat_cdc.webm` (both
  acquired in Phase 1) were **not used for Phase 2 calibration** — visual
  frame-grid review found inconsistent/close-up framing (the former) and
  front-facing camera angle with dark/inconsistent early framing (the
  latter), both poor for 2D side-view angle measurement. Kept in the repo
  as documented negative examples rather than deleted — see
  `docs/SQUAT_CALIBRATION.md` Part A.

## Rate-limit note

The Wikimedia API returned HTTP 429 ("Too many requests") after the first
two rapid downloads. Resolved by adding a descriptive `User-Agent` header
(per Wikimedia's API etiquette guidelines) and spacing requests ~8 seconds
apart — not by retrying aggressively or bypassing any protection.
