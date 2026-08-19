# FORMORA AI — UI/UX Direction

Status: Direction document only. **No UI has been implemented.** This
defines intent for when frontend work begins in a later phase.
Last updated: 2026-08-19

## 1. Brand

**Name:** FORMORA AI
**Tagline:** Your Form. Your Progress. Your Coach.

FORMORA should read as a serious athletic-performance tool, not a consumer
fitness app or a gamified tracker. The tone is closer to a sports-science
lab instrument than a social fitness app.

## 2. Visual Principles

- **Premium, dark, minimal.** Dark charcoal foundation (not pure black —
  avoid OLED-crush; a warm-neutral dark gray reads more premium than #000).
- **One energetic accent color** used sparingly (for primary actions, score
  highlights, and the skeleton overlay) — not spread across every element.
  Exact hex to be chosen during design implementation, not invented here.
- **High-contrast typography.** A confident, technical typeface for numbers/
  metrics (tabular figures for scores and angles so they don't jitter), a
  clean humanist sans for body copy.
- **Subtle gradients**, not flat corporate SaaS blocks and not neon-gamer
  glow. Gradients should suggest depth/motion, not decoration for its own
  sake.
- **Strong video visualization is the centerpiece.** The annotated video
  with skeleton/keypoint overlay is the hero element of the analysis screens
  — the UI chrome around it should recede, not compete.
- **Clear numerical metrics** — form score, rep count, angle readouts — shown
  as precise data, not vague badges. This is a data-driven product; the UI
  should look like it trusts its own numbers.
- **Elegant, restrained motion.** Transitions and score reveals can animate,
  but nothing should feel game-like (no confetti, no slot-machine reveals).
- **Restrained cards, excellent spacing.** Generous whitespace/dark-space,
  clear visual hierarchy, no dense dashboard clutter.
- **Responsive by default.** Primary use case is likely a laptop/desktop for
  video upload/review, but mobile viewing of session results should work.

## 3. Information Hierarchy

On any analysis/result view, in priority order:
1. The annotated video/skeleton visualization
2. The overall form score
3. Rep count and phase timeline
4. Per-rule feedback (what to improve)
5. Secondary metrics (angle traces, symmetry, consistency)
6. Session metadata (date, duration, exercise)

## 4. User Journey

```
Landing
  → Start Training
    → Exercise Selection   (Squat only in MVP, UI should still show it as a selection step for extensibility)
      → Camera Setup / Video Upload
        → Live/Video Analysis   (processing state, then annotated playback)
          → Session Result       (score, feedback, rep breakdown)
            → Progress            (stretch — historical trend, not MVP-blocking)
```

## 5. Page List

| Route | Purpose | MVP? |
|---|---|---|
| `/` | Landing — brand, value proposition, entry point | Yes |
| `/app` | Dashboard — entry to start a session, recent activity | Yes |
| `/app/session` | Start Session — exercise selection (Squat), video upload | Yes |
| `/app/session/live` | Live/Video Analysis — processing + annotated playback | Yes |
| `/app/session/result` | Session Result — score, rep breakdown, feedback | Yes |
| `/app/progress` | Progress — historical trend across sessions | Stretch |
| `/app/exercises` | Exercise Library — Squat detail page now, extensible later | Stretch (can ship as Squat-only static page) |
| `/app/settings` | Settings — account/preferences | Stretch |

## 6. Component Philosophy

- Components are built around **data shapes from the API**, not designed
  first and back-filled with fake data. No component ships with hard-coded
  placeholder scores.
- The skeleton/keypoint overlay is a first-class visual component (canvas or
  SVG layer synced to the video), not an afterthought.
- Score and metric displays are typographic and numeric first — avoid
  decorative gauge/dial widgets unless they clearly earn their space over a
  plain number.
- Feedback items are rendered as a short, scannable list tied to specific
  rules (traceable to `cv_engine` rule names), not free-form paragraphs.

## 7. Accessibility Principles

- Maintain WCAG AA contrast minimums against the dark background, especially
  for the single accent color used on interactive elements.
- Never encode meaning by color alone (e.g., a "good"/"needs work" rule
  result should have an icon/label, not just a green/red dot) — relevant
  given the accent-color-on-dark direction.
- All video/skeleton visualizations need a non-visual equivalent (e.g., the
  feedback list and score) so the core result is understandable without
  parsing the video overlay.
- Full keyboard navigability for upload and review flows.

## 8. Responsive Strategy

- Desktop-first design (primary workflow: upload/review a video), but every
  page must degrade gracefully to mobile width — video player scales, score/
  feedback stack vertically below it.
- No horizontal scrolling on any core flow at mobile widths.

## 9. Explicit Non-Goals for This Document

This document defines direction only. It does not include: component code,
a design system implementation, color hex values, or actual page builds.
Those are Phase-appropriate implementation work, not Phase 0 documentation.
