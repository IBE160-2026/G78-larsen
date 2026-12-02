---
title: 'Line logo over the typeset Wordmark'
type: 'feature'
created: '2026-12-02'
status: 'done'
route: 'oneshot'
review_loop_iteration: 0
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The Wordmark is the Saunalöyly emblem in place of the name (spec-wordmark-emblem.md). Lisa wants logo option 24 instead: the line logo (option 14: two thin rings, three steam wisps over a bench, no fill) with the typeset name "Saunalöyly" under it, at a size that suits the page.

**Approach:** The Wordmark draws the line logo, centred over the visible typeset name, inside the h1 on Landing and the one link to Landing elsewhere. The logo is decorative and in the text colour; the name is the heading text and link name again. The size keeps the sketch's proportion and every rail in the first view at 1366 × 768.

</frozen-after-approval>

## Implementation Notes

- Size `--wordmark-logo-size: 176px`, gap `--space-4`. The sketch has a 200 px logo over the name at 52 px (about 245 px wide); the name in the rail is about 240 px wide, so 176–196 px keeps the proportion. 176 keeps a margin on Book seats, whose rail content was 716 px high with the 240 px emblem; logo + gap + name is now about 251 px against 240 then.
- `.wordmark` is a column flex box, `width: fit-content`, `align-items: center`, so the logo is centred over the name and the focus outline hugs both. The wordmark type tokens are in use again.
- The logo uses `stroke: currentColor`, so it follows `.wordmark`'s `{colors.text}`; no fill.
- The visually hidden name and the outlined lettering of the emblem are gone; the h1 text is the visible name again.
- Docs: DESIGN.md (Shapes, Wordmark component, type table back to in use), EXPERIENCE.md (open item 9, Wordmark row), ASSETS.md (Logo).
- Verified: full e2e suite, 224 passed. Live stack at 1366 × 768: the Book seats rail content is 695 px high before a total is shown; screenshots of Landing and Book seats show the logo centred over the name, everything in the rail in the first view.
- Follow-up (Lisa, 2026-12-02): the logo a third smaller, `--wordmark-logo-size: 117px` (176 × 2/3). The Book seats rail content is now 636 px high; strokes unchanged, still visible at 117 px (screenshot).

## Review Triage Log

- The Blind Hunter subagent layer was skipped (no user authorisation for subagents in this session); an inline review was done instead.
- false: the flex column changes the h1 text or the rail lines. The text node is an anonymous flex item; test_fr01's inner_text assertions pass.
- false: the Book seats rail order (`.rail-book .wordmark { order: -1 }`) breaks. The rule acts on `.wordmark` as before; test_fr02's order test passes.
