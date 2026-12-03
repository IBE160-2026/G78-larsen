---
title: 'FR-51: Landing order on narrow screens (Booking choices first, facts above Before you come)'
type: 'feature'
created: '2026-12-03'
status: 'ready-for-dev'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/.docs/implementation-artifacts/spec-fr-51-fixed-action-bar.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** When the layout stacks, Landing draws the whole rail above main. The rail facts (opening hours, Sessions, Price and the note) then sit between the Wordmark and the two Booking choices, so on a phone the guest scrolls through facts before reaching "Book seats". EXPERIENCE.md (Narrow layout) only has an [ASSUMPTION] for this, and `deferred-work.md` keeps it open.

**Approach:** On narrow screens Landing reads, top to bottom: the Wordmark, "Book seats" and "Book private sauna", the tagline "Heat, steam and the open sea", the hero, the Venue description, the rail facts, then Before you come and the rest as today. Laptop layout is unchanged.

## Boundaries & Constraints

**Always:**
- Order decided by Lisa (2026-12-02): the rail facts go directly above the Before you come box, and the Booking choices go directly above "Heat, steam and the open sea".
- Widths (Lisa, 2026-12-03): the new order applies below 1024 px, wherever the layout stacks, 200 % zoom on a laptop included.
- The facts are shown once and read once. Any copy that is not shown is also hidden from assistive technology (`display: none`), never only visually hidden.
- The Wordmark stays the page's one `h1`. The rail stays last in tab order. The facts contain no links, so tab order does not change.
- Copy, labels and type tokens do not change. The facts keep their rail look (A2 labels over values, then the muted note).
- At laptop widths (1024 px and up) Landing looks and behaves exactly as on PR #42's branch.
- No horizontal scroll at 320 px. axe passes at 320×640.

**Never:**
- No Fixed action bar on Landing. The Booking choices stay in the flow.
- No change to other pages, and no JS for the layout.
- No `display: contents` on `main` or the rail `header`, because landmark roles are at risk.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Phone | 320×640, venue loaded | Top to bottom: Wordmark, Book seats, Book private sauna, tagline, hero, description, facts, Before you come, The saunas, band, Find us | — |
| 200 % zoom | 683×384 and 960×540 | The same order as on the phone; no horizontal scroll | — |
| First view | 320×640 | Wordmark and both Booking choices are fully inside the first 640 px | — |
| Facts once | any width | Exactly one visible `.rail-facts` and one note. The accessibility tree holds each fact once | — |
| Laptop | 1366×768 and 1920×1080 | Rail as today (Wordmark, facts, note, choices) and in the first view at 1366×768. Main unchanged | — |
| Venue not loaded | backend stopped, 320×640 | The Notice stands where the facts would be. The Booking choices still sit directly under the Wordmark, and Book seats works | — |
| Before you come link | `/#before-you-come` at 320×640 | The section is shown and focused, with the facts above it | — |

</frozen-after-approval>

## Code Map

- `frontend/app/page.js:63-112` -- `RailFacts` (the `dl.rail-facts` plus `p.rail-fact-note`), the `rail` (Wordmark, facts or `<Notice>`, `div.booking-choices`), and main (tagline :118, hero, `.venue-description` :126, `#before-you-come` :131). Render the facts (or the Notice) a second time in main, between `.venue-description` and `#before-you-come`, in a wrapper (for example `div.landing-facts`). Give the rail copy a class that the stacked media query hides.
- `frontend/components/GuestShell.js` -- main first in the DOM, then the rail. Do not change it.
- `frontend/app/styles.css`:
  - `.rail-facts`, `.rail-fact-note`, `.rail .notice`, and the spacing rules `.rail .rail-fact + .booking-choices` at :412-470. Some selectors are scoped to `.rail`. Make the main copy look the same, with Landing's text gutter (`--space-9`, and `--gutter-narrow` below 600 px).
  - The stacked block is `@media (max-width: 1023px)` (:1940 onward). The phone block is `@media (max-width: 599px)`. Put the hide and show rules in the `max-width: 1023px` block, and keep laptop untouched: hide the main copy by default.
  - Once the facts leave, the rail needs the right gap between the Wordmark and `.booking-choices`.
- `tests/e2e/test_fr01_landing.py`:
  - `:75` `_lines(rail)`, which uses innerText, so hidden copies drop out.
  - `:123` `main > *` lists main's children. The new wrapper adds one entry, so update the expected list.
  - `:241` the 320 checks. `:306` the stopped-backend test.
- `tests/e2e/test_fr23_accessibility.py:74,216` -- the Landing states at 320×640 with axe.
- Docs:
  - EXPERIENCE.md Narrow layout, line 572: replace the [ASSUMPTION] with Lisa's decision. Also the "Below 1024 px" row's "Not built" note.
  - README "Ikke levert" (the Landing bullet).
  - `deferred-work.md`: mark the Landing entry resolved.

## Tasks & Acceptance

**Execution:**
- [ ] `tests/e2e/test_fr51_landing_order.py` (new) -- Test each matrix row, plus visible-once and accessibility-tree-once checks (for example `page.accessibility.snapshot()` or a count of visible `.rail-facts`). Run them and watch them fail first.
- [ ] `frontend/app/page.js` -- The second facts or Notice copy in main, and the class on the rail copy. No copy changes.
- [ ] `frontend/app/styles.css` -- The show and hide rules below 1024 px, the main copy's gutter and look, and the rail gap.
- [ ] `tests/e2e/test_fr01_landing.py` -- Update only the `main > *` expectation for the new wrapper.
- [ ] Docs from the Code Map.

**Acceptance Criteria:**
- Given Landing at 320×640, when a screen reader reads the page, then each fact is read once.
- Given the full e2e suite, when it runs, then everything passes, laptop and 200 % zoom tests included.

## Implementation Notes

## Spec Change Log

## Review Triage Log

## Design Notes

The facts must move out of the rail into main, and CSS alone cannot do that without `display: contents`, which is banned. So the facts and the Notice are rendered twice, and each width shows only one copy (`display: none` on the other, which removes it from the accessibility tree too). Planner's choice: when the venue is not loaded, the Notice moves with the facts, because it stands in for them.

## Verification

**Commands:**
- `uv run pytest tests/e2e/test_fr51_landing_order.py tests/e2e/test_fr01_landing.py tests/e2e/test_fr23_accessibility.py tests/e2e/test_fr23_keyboard_and_zoom.py` -- expected: green
- `uv run pytest` -- expected: everything green
- `uv run ruff check .` and `uv run ruff format --check .` -- expected: clean

**Manual checks:**
- On a phone, Landing from the top: Wordmark, the two choices, then the tagline. The facts sit just above Before you come.
