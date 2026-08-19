# Phase 1 — Acquired Squat Video Manifest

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

## Not used from this research pass

- `squat_kettlebell_racked` and `single-leg squat` clips were identified but not
  downloaded — 4 clips were judged sufficient for the Phase 1 inference/
  tracking baseline; single-leg squat is a different exercise variant than
  the bilateral squat FORMORA targets.
- The 174s/224s multi-exercise Half Rack / Power Rack videos were not used —
  not squat-specific (mixed exercises), and one carried a "License review
  needed" Commons category flag.

## Rate-limit note

The Wikimedia API returned HTTP 429 ("Too many requests") after the first
two rapid downloads. Resolved by adding a descriptive `User-Agent` header
(per Wikimedia's API etiquette guidelines) and spacing requests ~8 seconds
apart — not by retrying aggressively or bypassing any protection.
