---
title: 'Centre the Wordmark in the stacked layout, 600 to 1023 px'
type: 'feature'
created: '2026-12-30'
status: 'done'
route: 'oneshot'
review_loop_iteration: 0
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The Wordmark (logo and "Saunalöyly") is centred only below 600 px. From 600 to 1023 px the layout is also stacked, but the Wordmark stands to the left, as in the laptop rail.

**Approach:** Centre the Wordmark in the column from 600 to 1023 px too, on every guest page, and remove the matching line from "Kjente begrensninger" in the README.

</frozen-after-approval>

## Implementation Notes

- `margin-inline: auto` on `.wordmark` moved from the `max-width: 599px` block to the `max-width: 1023px` block in `frontend/app/styles.css`. It still applies below 600 px.
- Size and gap do not change: 117 px logo and `--space-4` from 600 px, compact only below 600 px. At 1024 px and up the Wordmark is still set left.
- `test_wordmark_is_unchanged_at_683` became one test that checks three pages at 600, 683, 1023 and 1024 px, so the README test count stays correct.
- DESIGN.md and EXPERIENCE.md state the new rule.
- The wish and its date come from Lisa's manual test round on 2026-12-13 (`.logs/lisa-larsen/901-2026-12-10-09-42-22-manuell-testrunde.md`), put off until after the exam.
- Verified: ruff clean; 135 e2e tests in the seven files that touch the Wordmark passed before the review fixes, and 64 in the three files closest to it passed after them. The full suite was not run locally. Screenshots at 600, 800 and 1023 px of Landing, Book seats and Terms show the Wordmark centred.

## Review Triage Log

| # | Finding (Blind Hunter) | Verdict | Outcome |
|---|---|---|---|
| 1 | EXPERIENCE.md's "Below 1024 px" row does not state the rule | low | patched |
| 2 | EXPERIENCE.md open item 9 still says "set left" with no width limit | low | patched |
| 3 | The centred Wordmark sits over left-aligned, narrower text on Terms, Details and Confirmation | false | the stated intent is centring in the column; Terms was seen in the screenshots and pointed out to Lisa |
| 4 | 599 px is not tested | low | patched: 599 with the compact checks |
| 5 | Below 600 px, centring in the column is asserted only on Landing | medium | patched in `assert_compact_wordmark` |
| 6 | The new test does not wait for the calendar or check the font size | low | font size patched; the calendar wait is not needed, since the horizontal position and the logo gap do not depend on it |
| 7 | One test loops over all pages and widths | low | rejected: the assertion message names the page and width, and splitting it only changes the README count |
| 8 | The spec has no verification or review record | low | patched: this section |
| 9 | The spec does not say where the 2026-12-13 decision comes from | low | patched above |
| 10 | The item in `issues.md` is still open | low | closed with the session log |
| 11 | The `updated` dates in EXPERIENCE.md and DESIGN.md are old | low | patched |
| 12 | Uneven wrapping in two CSS comments | low | header comment rewrapped; the phone comment is within the line limit and left as is |
