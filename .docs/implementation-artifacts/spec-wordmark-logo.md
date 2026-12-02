---
title: 'Steam logo in the Wordmark'
type: 'feature'
created: '2026-12-02'
status: 'done'
route: 'oneshot'
review_loop_iteration: 0
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The site has no logo; the Wordmark is the typeset name "Saunalöyly" only (DESIGN.md "No logo…", EXPERIENCE.md open item 9, resolved 2026-11-19). Lisa has now chosen a logo (2026-12-02, design canvas option 22) and wants it on Landing and the booking pages, linked to Landing in the same way as the name.

**Approach:** Draw logo 22 (a light-blue disc filled up to its outer ring, a thin inner ring, three steam wisps over a bench, all in the site's own colour tokens) as an inline, decorative SVG inside the Wordmark component, above the name. It therefore inherits the Wordmark's behaviour: part of the h1 on Landing, part of the one link to Landing elsewhere. The accessible name stays "Saunalöyly". The design docs and the asset register record the new decision.

</frozen-after-approval>

## Implementation Notes

- Placement: above the name, not beside it. The rail's content box is 240 px (320 px rail less 2 × 40 px padding) and "Saunalöyly" at 52 px already fills it, so a mark beside it would force a wrap. Size 64 px, gap `--space-3`.
- Colours: disc `--color-primary` (#B5D2E1), lines `--color-on-primary` (#1E2D35), set through CSS classes, since the project allows no style props.
- The SVG is `aria-hidden="true"` and `focusable="false"`; the text node remains the only content, so the h1 text, the link name, and the e2e rail-line assertions are unchanged.
- The Administrator bar is out of scope (it is not the Wordmark component, and test_fr15 asserts it shows the name only).
- No favicon (not asked for).
- Strokes are about twice as thick as in the 340 px sketch (outer ring 4, inner 1.75, wisps and bench 6, lower bench 3 in a 264-unit box): at 64 px the sketch's lines came out under 1 px and faint (seen in a screenshot of /terms).
- Files: `frontend/components/Wordmark.js`, `frontend/app/styles.css`, `DESIGN.md` (Shapes, Wordmark), `EXPERIENCE.md` (open item 9, Wordmark row), `ASSETS.md` (new Logo section).
- Verified: `npm --prefix frontend run build` passes; `next start` + Playwright on /terms at 1366 and 400 px wide shows the logo above the name, one link named "Saunalöyly" to `/`. E2e suite not run: Docker was not running.

## Review Triage Log

- The Blind Hunter subagent layer was skipped (no user authorisation for subagents in this session); an inline review was done instead.
- false: e2e rail-line and h1 text assertions (test_fr01_landing) would change. The SVG has no text and is aria-hidden; inner_text is still "Saunalöyly".
- false: the Book seats rail moves the Wordmark with `order: -1`; the logo is inside the same element, so it moves with it.
- low, rejected: the Administrator bar shows no logo. Out of scope by intent; test_fr15 requires the name only.
