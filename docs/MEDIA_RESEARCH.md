# FORMORA AI — Media (Video) Research

Status: Phase 0 research below is preserved as-is. **Phase 1 and Phase 2
have since acquired real media** — see `docs/PHASE_01_RESULTS.md` §3 and
`data/media/metadata/video_manifest.md` / `data/images/metadata/image_manifest.md`
/ `data/media/metadata/CREDITS.md` for the actual downloaded assets, sources,
and licenses. Summary: **5** real squat videos (4 from Phase 1 + 1 added in
Phase 2, `squat_kettlebell_racked_side.webm`, CC BY-SA 4.0 — selected as
the primary calibration video after visual frame-grid review confirmed
single-person, full-body, stable side-view framing; see
`docs/SQUAT_CALIBRATION.md`) + 4 real squat images, all from Wikimedia
Commons (CC BY / CC BY-SA / Public Domain), acquired 2026-08-19. Coverr was
confirmed excluded per the finding below (its license explicitly bans
AI/dataset use). All findings below were verified via live web search on
2026-08-19; nothing is fabricated. Where a detail could not be confirmed, it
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
