# Phase 1 — Acquired Squat Image Manifest

Downloaded 2026-08-19 from Wikimedia Commons via its public MediaWiki API.
Dimensions below were verified directly with OpenCV (`cv2.imread().shape`)
after download, not copied from the source page.

---

### 1. `squat_marine_barbell.jpg`
- **Source page:** https://commons.wikimedia.org/wiki/File:1st_Lt._Nsikakabasi_Ndem_barbell_squats.jpg
- **Creator:** Lance Cpl. Christian Salazar (U.S. Marine Corps)
- **License:** Public domain (U.S. federal government work)
- **Description:** U.S. Marine Corps 1st Lt. Nsikakabasi Ndem performing barbell squats during a fitness event
- **Measured resolution:** 4324 × 2883 (landscape)
- **Camera angle:** side-on, single subject, full body visible
- **Suitability:** Excellent — official press photo, high resolution, clean single-subject composition, unambiguous license.

### 2. `squat_mcas_iwakuni_weighted.jpg`
- **Source page:** https://commons.wikimedia.org/wiki/File:MCAS_Iwakuni_Women%E2%80%99s_Power_Lifting_(9352354).jpg
- **Creator:** Lance Cpl. Siwan Lewis (U.S. Marine Corps)
- **License:** Public domain (U.S. federal government work)
- **Description:** MCAS Iwakuni resident performing a weighted squat during a women's powerlifting club event
- **Measured resolution:** 4118 × 6177 (portrait)
- **Camera angle:** front/three-quarter, single subject, full body visible
- **Suitability:** Excellent — different gender/orientation/angle than image 1, adds diversity; portrait orientation is a useful edge case for the pipeline.

### 3. `squat_flickr_embhoo.jpg`
- **Source page:** https://commons.wikimedia.org/wiki/File:Squat_woman.jpg
- **Creator:** Em Bhoo (Flickr)
- **License:** CC BY 2.0 — attribution required
- **Description:** "Squat lifting"
- **Measured resolution:** 5184 × 3456 (landscape)
- **Camera angle:** side-on, single subject, full body visible
- **Suitability:** Good — high resolution, clear single-subject squat pose.

### 4. `squat_flickr_backview.jpg`
- **Source page:** https://commons.wikimedia.org/wiki/File:Woman_doing_squat_workout_in_gym_with_barbell,_back_view.jpg
- **Creator:** Nenad Stojkovic (Flickr)
- **License:** CC BY 2.0 — attribution required
- **Description:** Woman doing a barbell squat workout, back view
- **Measured resolution:** 6016 × 4016 (landscape)
- **Camera angle:** back view — the only rear-angle sample in the set, useful for testing pose robustness when the face/front torso isn't visible
- **Suitability:** Good — highest resolution image acquired; back view is a deliberately harder case for keypoint visibility (e.g., nose/eyes may be occluded).

## Attribution file

A consolidated `CREDITS.md` covering both video and image attribution
requirements (CC BY / CC BY-SA) is maintained at
[`data/media/metadata/CREDITS.md`](../media/metadata/CREDITS.md) — public-
domain items are credited there too as good practice even though not
legally required.
