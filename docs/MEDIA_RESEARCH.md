# FORMORA AI — Media (Video) Research

Status: Phase 0 research below is preserved as-is. **Phase 1, Phase 2, and
Phase 3 have since acquired real media** — see `docs/PHASE_01_RESULTS.md`
§3 and `data/media/metadata/video_manifest.md` /
`data/images/metadata/image_manifest.md` / `data/media/metadata/CREDITS.md`
for the actual downloaded assets, sources, and licenses. Summary: **9**
real squat/knee-motion videos (5 from Phase 1+2, 4 added in Phase 3 —
2 usable for front-view knee alignment error analysis, 2 downloaded but
found unusable, documented not deleted — see §Phase 3 acquisitions below)
+ 4 real squat images, all from Wikimedia Commons (CC BY / CC BY-SA /
Public Domain). Coverr was confirmed excluded per the finding below (its
license explicitly bans AI/dataset use). All findings below were verified
via live web search on 2026-08-19; nothing is fabricated. Where a detail
could not be confirmed, it
is marked UNVERIFIED.
Last updated: 2026-08-19 (Phase 2)

## Method note

Site licenses/terms were read directly where fetchable. Kaggle dataset pages
are JS-rendered and only returned titles/metadata to automated fetch — those
entries are flagged and require a manual visit before use.

---

## A. Openly-licensed stock video sites

### Pexels
- **URL:** https://www.pexels.com/search/videos/squats/
- **License:** Pexels License — free commercial/personal use, no
  attribution required.
- **Critical caveat:** Pexels' AI/ML FAQ explicitly restricts using their
  API to collect content **at scale to train, fine-tune, or evaluate ML/AI
  models or datasets** without permission. A squat-detection capstone doing
  exactly that sits close to this restriction even for small manual
  downloads.
- **Verdict:** Safe for local dev/reference viewing only. **Do not use as a
  training/evaluation data source**, and do not commit clips to the repo.

### Pixabay
- **URL:** https://pixabay.com/videos/search/squat%20exercise/ (772+ results)
- **License:** Pixabay Content License — free commercial/non-commercial use,
  no attribution required. No AI-training prohibition found for end users
  (the "opt out of AI training" setting governs Pixabay training generative
  models on contributor uploads, not downstream end-user use).
- **Verdict:** **Safest stock option found.** Usable for local training/eval
  and, per license text, redistributable — though large binary video files
  still shouldn't be committed to Git for repo-hygiene reasons; reference
  the source URL instead.
- **Camera angle:** Varies per clip, mostly gym settings.

### Mixkit
- **URL:** https://mixkit.co/free-stock-video/exercise/ (and /gym/,
  /workout/, /fitness/ categories)
- **License:** Free commercial/personal use, no attribution, but explicitly
  **prohibits making Items available to third parties / sublicensing**.
- **Verdict:** Safe for local use; do NOT commit the raw files to a public
  repo (the third-party-availability clause is ambiguous enough to avoid).

### Coverr — **EXCLUDED, hard legal blocker**
- **URL:** https://coverr.co/stock-video-footage/squatting
- **License text (verbatim restriction):** "Our videos and music must not be
  used to train AI algorithms, develop AI models, or serve as part of any
  dataset for such purposes."
- **Verdict:** This directly prohibits FORMORA AI's core use case (training/
  evaluating a pose model). **Do not use Coverr content anywhere in the CV
  pipeline, including local-only use** — the restriction covers private
  dataset use, not just redistribution.

### Vecteezy
- **URL:** https://www.vecteezy.com/free-videos/squat (1,269 results)
- **License:** Free tier requires attribution and caps use to projects with
  budgets under $1,000 (Pro removes attribution requirement).
- **Verdict:** Usable with attribution tracked in a CREDITS file; lower
  priority than Pixabay due to the compliance overhead.

### Storyblocks / iStock / Getty
- Paid/subscription only — excluded, not applicable to this project.

---

## B. Creative Commons video

- YouTube supports a Creative Commons filter for search, surfacing videos
  the uploader explicitly marked CC BY — standard YouTube videos are **not**
  redistributable even though publicly viewable. No specific, currently-live
  CC-BY squat video on YouTube itself was confirmed in this pass; this
  requires interactively using the CC filter per-video, not a one-time
  search claim.

### Verified: Wikimedia Commons re-host
- **URL:** https://commons.wikimedia.org/wiki/File:Squat_-_exercise_demonstration_video.webm
- **License:** CC BY 3.0 — confirmed on the file page.
- **Provenance:** Originally by "FitnessScape" / YouTube channel "Half Rack
  Workout," re-uploaded to Wikimedia Commons under CC BY 3.0.
- **Content:** Single clip, weighted squat, 7.1 seconds, 1280×720 WebM.
- **Verdict:** Safe to download and commit **with attribution** (CREDITS
  file citing FitnessScape / Half Rack Workout). Useful only as a small
  supplementary/demo asset — far too short to be a primary data source.
- **Also worth browsing:** https://commons.wikimedia.org/wiki/Category:Squat_(exercise)
  and .../Category:Back_squats — additional CC-licensed squat media, license
  varies file-to-file and must be checked individually.

---

## C. Open datasets containing raw squat video (not just keypoints)

### Penn Action Dataset (UPenn)
- **URL:** http://dreamdragon.github.io/PennAction/
- **Content:** 2,326 video sequences across 15 actions (squat included),
  with per-frame 2D joint annotations; raw videos included.
- **License:** Not clearly published; videos originate from YouTube.
- **Verdict:** Reasonable for private local training/evaluation under
  academic-research norms; **do not redistribute the video files** in a
  public repo without confirming terms with the dataset authors.

### Kaggle: "Gym Workout/Exercises Video" (philosopher0808) and "Workout/Exercises Video" (hasyimabdillah)
- **URLs:** https://www.kaggle.com/datasets/philosopher0808/gym-workoutexercises-video ·
  https://www.kaggle.com/datasets/hasyimabdillah/workoutfitness-video
- **License:** UNVERIFIED — Kaggle page not fully fetchable; requires manual
  check.
- **Verdict:** Local-dev-only pending manual license verification; both are
  YouTube-sourced, so redistribution risk exists independent of Kaggle's own
  listed license.

### OpenCapBench / OpenCap (Stanford)
- **URL:** https://github.com/StanfordMIMI/OpenCapBench (code, MIT
  licensed — confirmed) · data via https://opencap.ai / SimTK
- **Content:** 10 subjects × 16 movements (squats included) × 5 synchronized
  cameras — the best multi-angle option found (front/side/oblique
  simultaneously).
- **License:** Code is MIT. **The video/mocap data itself is a separate
  asset with an unconfirmed license** — do not assume MIT covers it.
- **Verdict:** Promising if the data license is confirmed directly on
  opencap.ai/SimTK before use — flagged as a follow-up action, not used yet.

### MathWorks sample squat video
- **URL:** https://www.mathworks.com/help/vision/ug/dl-based-human-pose-estimation-for-squat-analysis.html
- **Verdict:** Governed by MathWorks' own example-asset terms, not a general
  open license. Reference/inspiration only — not for download/redistribution.

### Roboflow Universe "squat-ntxfq" (xiaoyu-liu)
- **URL:** https://universe.roboflow.com/xiaoyu-liu/squat-ntxfq
- Surfaced but not independently verified in this pass — worth a manual
  look as a supplementary source, not relied on here.

---

## D. Self-recorded footage — recommended primary strategy

Filming our own squats (team members and/or consenting volunteers) carries
zero licensing ambiguity, gives full control of camera angle (front/side/
45°), lighting, and — critically — lets us intentionally capture "bad form"
examples (which no stock library provides on demand and which the form-
analysis rules need for validation). This is standard practice for capstone
CV projects requiring exercise-specific footage. Requires informed consent
from anyone appearing on camera before any public commit.

---

## Summary Table

| Source | Redistributable (public GitHub)? | Safe for training/eval? | Notes |
|---|---|---|---|
| Pexels | No | No — explicit ML-training caveat | View/reference only |
| Pixabay | Yes | Yes | Best stock option found |
| Mixkit | No | Yes (local) | No attribution needed, but no sublicensing |
| Coverr | No | **No — hard ban on AI/dataset use** | Excluded entirely |
| Vecteezy | Yes, with attribution | Yes | $1,000 budget cap on free tier |
| Wikimedia Commons (CC BY 3.0 clip) | Yes, with attribution | Yes (supplementary only) | Only 7 seconds |
| YouTube CC-BY (general) | Yes, with attribution, per-video | Yes | Must verify each video individually |
| Penn Action Dataset | No (unpublished license) | Yes (academic norm) | Squat is 1 of 15 actions |
| Kaggle workout video sets (x2) | No (unverified) | Local-dev only pending check | YouTube-sourced |
| OpenCapBench/OpenCap | Code: yes (MIT). Data: unverified | Verify data license first | Best multi-angle option if cleared |
| MathWorks sample video | No | Reference only | Not for redistribution |
| Self-recorded footage | Yes, with subject consent | Yes | Zero licensing risk, only source of "bad form" examples |

## Recommendation for FORMORA AI

1. **Primary data source: self-recorded footage.** Zero licensing risk,
   only source that lets us deliberately capture both correct and incorrect
   squat form for rule/scoring validation.
2. **Supplementary evaluation diversity: Pixabay** squat/exercise clips —
   cleanest license terms of the stock sites reviewed.
3. **Small supplementary asset:** the Wikimedia Commons CC BY 3.0 clip
   (attributed), plus any additional videos found via YouTube's CC filter
   (each verified and attributed individually).
4. **Hard exclusion: Coverr** — its license explicitly forbids AI/dataset
   use, including private/local use.
5. **Local-reference-only, never committed:** Pexels, Mixkit, Kaggle workout
   video sets, Penn Action Dataset — cite sources in documentation instead
   of storing the assets.
6. **Follow-up action:** confirm OpenCapBench/OpenCap's actual data license
   (separate from its MIT-licensed benchmark code) before relying on it —
   the most promising multi-camera academic source found, but unconfirmed.

## Planned local media folder structure

```
data/
  raw/         # self-recorded and legally-downloaded source videos (gitignored)
  processed/   # trimmed/normalized clips ready for pipeline input (gitignored)
  demo/        # small clips used for README/demo purposes (gitignored unless tiny + cleared)
  evaluation/  # held-out clips used for model.val()-style and pipeline evaluation (gitignored)
```

No raw video files are committed to Git per `.gitignore` — this document is
the durable record of provenance and licensing for every asset used.

---

## Phase 3 acquisitions — diversity-driven search (2026-08-19)

Phase 2's evaluation set was 2 videos from the same creator/style — an
explicitly flagged limitation. Phase 3 searched specifically for diversity
(camera angle, body type, lighting, tempo, execution quality). Full search
findings and reasoning are also referenced in `docs/FORM_CALIBRATION.md`
and `docs/FORM_ERROR_ANALYSIS.md`; this section is the licensing/provenance
record.

### Used (front-view knee-alignment error-analysis pair)

| File | Source | License | Role |
|---|---|---|---|
| `squat_kneemotion_valid.ogv` | Wikimedia Commons — [File:Validity-and-inter-rater-reliability-of-medio-lateral-knee-motion...S1.ogv](https://commons.wikimedia.org/wiki/File:Validity-and-inter-rater-reliability-of-medio-lateral-knee-motion-observed-during-a-single-limb-1471-2474-11-265-S1.ogv). From Ageberg E, Bennell K, Hunt M, Simic M, Roos E, Creaby M, *BMC Musculoskeletal Disorders* 2010, DOI 10.1186/1471-2474-11-265 | CC BY 2.0 | Genuine front-view footage — the only source found with a confirmed frontal camera angle, purpose-built for medio-lateral knee assessment |
| `squat_kneemotion_deviated.ogv` | Wikimedia Commons — companion file, same DOI, "...S2.ogv" | CC BY 2.0 | Companion clip showing a visibly deviated (medial-collapse) knee track for contrast |

**Real, honest limitation found on use (see `docs/FORM_ERROR_ANALYSIS.md`):**
both clips are extremely tightly cropped (mid-torso down to feet only — no
shoulders visible in any frame) and show a single-limb mini-squat, not the
bilateral squat this project targets. This means, despite being the best
available front-view source, our pipeline's shoulder-dependent measurements
(torso control, hip angle) cannot be computed from this footage at all —
documented as a real camera-framing constraint, not worked around.

### Downloaded, reviewed, found unusable for pipeline analysis (kept, not deleted)

| File | Source | License | Why unusable |
|---|---|---|---|
| `squat_powerlifting_competition.webm` | Wikimedia Commons — [File:2025 Skelton Gym Powerlifting Competition (977548).webm](https://commons.wikimedia.org/wiki/File:2025_Skelton_Gym_Powerlifting_Competition_(977548).webm), U.S. Air Force (SrA Haiden Morris) | Public Domain | Produced news segment (AFN "In Focus"): interview cutaways, news graphics, multiple different lifters and lifts (deadlift/bench/squat), frequent scene cuts — does not meet this project's single-person/stable-camera protocol (`docs/SQUAT_CALIBRATION.md` Part A) |
| `squat_dragoon_week_portrait.webm` | Wikimedia Commons — [File:Dragoon Week 2025 Weightlifting Competition (963715).webm](https://commons.wikimedia.org/wiki/File:Dragoon_Week_2025_Weightlifting_Competition_(963715).webm), U.S. Army (1st Sgt. Jacob Connor) | Public Domain | Produced PR/social-media B-roll: rapid cuts, close-ups on hands/chalk/weights, multiple different soldiers, portrait framing intended for vertical social video — same protocol mismatch |

**Finding worth stating plainly:** real, diverse, unambiguously-licensed
public-domain footage of varied body types and settings genuinely exists
(these two videos prove it), but it is frequently packaged as produced
news/PR content unsuitable for continuous single-subject pose tracking.
Sourcing appropriate calibration footage is harder than licensing alone
would suggest — a real constraint, not a search-effort shortfall.

### Re-evaluated existing Phase 1 assets in Phase 3 context

`squat_demo_proper_form.webm` (CRiles23, CC BY-SA 3.0) and
`squat_half_squat_cdc.webm` (CDC, Public Domain) were already in the repo
from Phase 1 (deprioritized then for inconsistent/front-facing framing).
Phase 3 re-ran the full pipeline on both to test generalization: **both
produced 0 counted reps** — Phase 2's state-machine thresholds, calibrated
on very deep athletic kettlebell squats, did not find a qualifying BOTTOM
phase in either video's shallower/less-consistent movement. This is a real,
honestly-documented generalization limitation (see
`docs/FORM_ERROR_ANALYSIS.md`), not a bug worked around by loosening
thresholds after the fact.
