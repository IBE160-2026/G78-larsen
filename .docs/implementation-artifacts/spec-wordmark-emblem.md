---
title: 'The Saunalöyly emblem replaces the typeset Wordmark'
type: 'feature'
created: '2026-12-02'
status: 'done'
route: 'oneshot'
review_loop_iteration: 0
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The Wordmark shows the steam logo (option 22) above the typeset heading "Saunalöyly" (spec-wordmark-logo.md). Lisa wants the heading replaced by logo option 23 — the Saunalöyly emblem with the name in Finlandica in its ring and the blue fill stopping at the outer ring — at a size that suits the page.

**Approach:** The Wordmark draws only the emblem, still inside the h1 on Landing and the one link to Landing elsewhere. "Saunalöyly" stays as visually hidden text, so the heading text, the link name and the focus target are unchanged. The emblem is sized to fit every rail in the first view at 1366 × 768.

</frozen-after-approval>

## Implementation Notes

- The ring lettering is outlines, not SVG `<text>`: as text, Chrome's `innerText` read "SAUNALÖYLY\nSaunalöyly" and test_fr01 failed (an `aria-hidden` SVG still counts for `innerText`). Outlines also make the emblem independent of font loading. Generated once with fontTools from `frontend/public/fonts/finlandica-variable.woff2`, instanced at weight 500, font size 21, letter spacing 6, on a baseline arc of radius 111 centred at the top, matching the canvas design's `<textPath>`. The generator script stays outside the repo; the parameters are in the code comment.
- Size `--wordmark-logo-size: 240px`, the rail's content width (320 px less 2 × 40 px padding), so the emblem lines up with the rail's buttons. Measured at 176 px with the e2e stack at 1366 × 768: Landing rail ends at 505 px, the Book seats rail content is 652 px high, so +64 px still fits.
- Strokes in the emblem are a little heavier than on the canvas (outer ring 2, inner 1.75, wisps 3, bench 2), for the smaller size.
- `.wordmark` keeps `display: block` and `margin-bottom`, gets `width: fit-content` so the link's focus outline hugs the emblem, and loses the text type properties. The `--type-wordmark-*` tokens stay (DESIGN.md front matter) but are unused; DESIGN.md says so.
- Docs: DESIGN.md (Shapes, Wordmark component, type table), EXPERIENCE.md (open item 9, Wordmark row), ASSETS.md (Logo).
- Verified: full e2e suite at 240 px, 223 passed, 1 failed: test_fr17_outbox::test_a_401_on_the_read_goes_to_sign_in timed out, then passed on its own (an Administrator page, which does not use the Wordmark).

## Review Triage Log

- The Blind Hunter subagent layer was skipped (no user authorisation for subagents in this session); an inline review was done instead.
- false: two `aria-hidden` SVGs with the same id clash. The emblem has no ids any more (the arc `<defs>` went with the outlines).
- false: the visually hidden span is `position: absolute` with no positioned `.wordmark`, so it could land elsewhere. It has no offsets, so it stays at its static place, and it is 1 px and clipped.
- low, rejected: the old `--type-wordmark-*` tokens are unused. They are design-doc tokens; DESIGN.md marks the row unused.
