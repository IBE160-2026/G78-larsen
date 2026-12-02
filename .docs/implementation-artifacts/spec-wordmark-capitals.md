---
title: 'Wordmark: small line logo over the name in tracked capitals'
type: 'feature'
created: '2026-12-02'
status: 'done'
route: 'oneshot'
review_loop_iteration: 0
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The Wordmark is a 117 px line logo over "Saunalöyly" in Finlandica at 52 px (spec-wordmark-line-logo.md). Lisa wants logo option 30 instead: the same logo over "SAUNALÖYLY" in tracked Finlandica capitals, with the logo at 80 px and the name in the same proportion.

**Approach:** Scale option 30 (117 px logo, 26 px capitals, 0.18em spacing, 18 px gap) to an 80 px logo: 18 px capitals, `--space-3` gap. Draw the capitals as outlines and keep "Saunalöyly" as visually hidden text, so the heading text, link name and screen-reader reading stay the name as it is spelt.

</frozen-after-approval>

## Implementation Notes

- Capitals as outlines, not `text-transform: uppercase`: `innerText` and Chrome's accessible name follow `text-transform`, so CSS capitals would have changed the h1 text to "SAUNALÖYLY" (test_fr01) and might be read letter by letter. Generated once with fontTools from `frontend/public/fonts/finlandica-variable.woff2`, weight 400, 18 px, 0.18em between glyphs (none after the last); the SVG is 125 × 16 px.
- `--wordmark-logo-size: 80px`. Logo strokes about 1.5 × those used at 117 px (outer 3.75, inner 1.5, wisps and bench 5, lower bench 3), so the weight matches the sketch.
- The visually hidden span is absolutely positioned, so it is not a flex item and adds no gap.
- The wordmark type tokens are unused again; DESIGN.md says so.
- Verified: live stack, Book seats rail content 552 px high; screenshot of Landing matches option 30. E2e: test_fr01, fr02, fr05, fr22, fr23 (both files): 95 passed.
- Follow-up (Lisa, 2026-12-02): 80 px was too small. Now option 30 at its own size: logo 117 px (strokes as at 117: 2.5, 1, 3.5, 2), capitals 26 px (the 18 px outlines drawn at 180 × 23), gap `--space-4`, and the pair centred in the rail (`margin-inline: auto`). The 26 px capitals sit between the rail's text (15–24 px) and the page headings. Book seats rail content 602 px high. E2e (fr01, fr02, fr05, fr22, fr23): 95 passed.

## Review Triage Log

- The Blind Hunter subagent layer was skipped (no user authorisation for subagents in this session); an inline review was done instead.
- false: the name could be read twice. Both SVGs are `aria-hidden` and hold no text nodes; the hidden span is the only text (test_fr01 inner_text passes).
