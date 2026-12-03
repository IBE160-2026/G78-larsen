---
title: 'FR-51: Landing order on narrow screens (Booking choices first, facts above Before you come)'
type: 'feature'
created: '2026-12-03'
status: 'done'
baseline_commit: '6449c1e263674450b9c2c8f0ed1190f2b82205f6'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/.docs/implementation-artifacts/spec-fr-51-fixed-action-bar.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** When the layout stacks, Landing draws the whole rail above main. The rail facts (opening hours, Sessions, Price and the note) then sit between the Wordmark and the two Booking choices, so on a phone the guest scrolls through facts before reaching "Book seats". EXPERIENCE.md (Narrow layout) only has an [ASSUMPTION] for this, and `deferred-work.md` keeps it open.

**Approach:** On narrow screens Landing reads, top to bottom: the Wordmark, "Book seats" and "Book private sauna", the hero, the Venue description, the rail facts, then Before you come and the rest as today. The tagline "Heat, steam and the open sea" is not shown there (Lisa, 2026-12-03). Laptop layout is unchanged.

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
| Phone | 320×640, venue loaded | Top to bottom: Wordmark, Book seats, Book private sauna, hero, description, facts, Before you come, The saunas, band, Find us | — |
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
- [x] `tests/e2e/test_fr51_landing_order.py` (new) -- Test each matrix row, plus visible-once and accessibility-tree-once checks (for example `page.accessibility.snapshot()` or a count of visible `.rail-facts`). Run them and watch them fail first.
- [x] `frontend/app/page.js` -- The second facts or Notice copy in main, and the class on the rail copy. No copy changes.
- [x] `frontend/app/styles.css` -- The show and hide rules below 1024 px, the main copy's gutter and look, and the rail gap.
- [x] `tests/e2e/test_fr01_landing.py` -- Update only the `main > *` expectation for the new wrapper.
- [x] Docs from the Code Map.

**Acceptance Criteria:**
- Given Landing at 320×640, when a screen reader reads the page, then each fact is read once.
- Given the full e2e suite, when it runs, then everything passes, laptop and 200 % zoom tests included.

## Implementation Notes

- Markup (`page.js`): the facts (or the Notice) are one React element rendered twice: in the rail inside `div.rail-landing-facts`, and in main inside `div.landing-facts` between `.venue-description` and `#before-you-come`. No copy changed.
- CSS: `.landing-facts { display: none }` by default; in `@media (max-width: 1023px)` `.rail-landing-facts` is `display: none` and `.landing-facts` is shown with `--space-6` on top and the `--space-9` gutter (`--gutter-narrow` below 600 px), first child's margin zeroed, Notice capped at `--measure-text`. The rail gap comes from a new `.rail .rail-landing-facts + .booking-choices { margin-top: --space-5 }`, which also keeps the laptop gap as before.
- Laptop unchanged: a geometry dump of every visible element in `.rail` and `main` at 1024x768, 1366x768 and 1920x1080, before and after the change, was identical apart from the new wrapper `div` (same box as its contents).
- Tests: `tests/e2e/test_fr51_landing_order.py` (16 tests) failed first (the description sat below the facts). "Read once" is checked with `locator.aria_snapshot()` (Playwright 1.65 has no `page.accessibility`), plus `display: none` on the copy not shown.
- The `/#before-you-come` test does not use `a11y.assert_focus_visible`: it wants the element's centre in view, and at 320 px the section is taller than the window. It checks focus, that the heading is in view, and that the facts sit above the section.
- Review fixes (2026-12-03): the main copy also has the `hidden` attribute, so it stays hidden without the stylesheet (the stacked rule's `display: block` still shows it); the dead `.rail .rail-fact + .booking-choices` and `.rail .notice + .booking-choices` selectors are gone; tests added for the laptop 24 px gap under the note and under the Notice, and for the main facts' left edge on the text gutter at 320 and 800 px.
- Also updated `.docs/sensorveiledning-kravsporing.md` row 4, which still listed the Landing reordering as remaining.

## Spec Change Log

- 2026-12-03, after the phone check (Lisa renegotiated the frozen intent): the tagline "Heat, steam and the open sea" is not shown below 1024 px. At 320 px it took 152 px between the Booking choices and the hero. Amended: Approach and the Phone matrix row. Built as `.landing .hero-tagline { display: none }` in the `max-width: 1023px` block, with the hero taking the tagline's `{spacing.6}` gap under the choices (`.landing .hero { margin-top: var(--space-6) }`); laptop unchanged. Test: `test_tagline_is_laptop_only_and_the_hero_keeps_its_gap`. Known-bad state avoided: the hero butting against the choices once the tagline is gone. KEEP: everything else in this spec as built and reviewed.

## Review Triage Log

Iteration 0 (blind-hunter, edge-case-hunter, verification-gap):

| # | Source | Finding | Verdict | Route | Evidence |
|---|---|---|---|---|---|
| 1 | verification-gap | Laptop rail gap (note or Notice → Booking choices) has no test; only the new `.rail .rail-landing-facts + .booking-choices` rule holds it | medium | patch | Pre-verified gap; `test_laptop_keeps_the_rail_and_main_as_before` only checks sorted y, so dropping the rule stays green |
| 2 | verification-gap | Main facts copy not checked against Landing's text gutter | low | patch | Pre-verified gap; dropping `.landing-facts` from the 599 px padding rule keeps every test green |
| 3 | blind-hunter, verification-gap | `.rail .rail-fact + .booking-choices` and `.rail .notice + .booking-choices` are dead | low | patch | `.booking-choices` exists only on Landing (`page.js:113`), where the facts and Notice are now wrapped in `.rail-landing-facts` |
| 4 | blind-hunter | README "Ikke levert" gets a bullet reporting nothing missing | low | patch | The replaced bullet lists delivered work inside the not-delivered list |
| 5 | blind-hunter | README heading `Status (2026-12-02)` now describes 2026-12-03 work | low | patch | Direct date correction |
| 6 | blind-hunter, edge-case-hunter | Without the stylesheet both copies show and are read twice | low | patch | `.landing-facts { display: none }` is the only guard; a `hidden` attribute on the main copy keeps read-once without CSS, and the 1023 px rule's `display: block` still overrides it |
| 7 | blind-hunter | Tab-order check misses `[tabindex]`, buttons and inputs in `.rail-landing-facts` | low | patch | `test_facts_are_shown_once_and_read_once` uses different selectors for the two wrappers |
| 8 | blind-hunter | New `page.js` comment line is 151 characters | low | patch | Line 5 of `frontend/app/page.js` against the 120-character style |
| 9 | blind-hunter | Screen-reader AC checked only by `aria_snapshot()` and `display: none`, no real screen reader | maybe-false | defer | The tree check strongly suggests read-once; a manual pass with NVDA or Narrator at 320 px and at 200 % zoom would settle it |
| 10 | verification-gap, blind-hunter | All verification is e2e, which CI does not run | medium | defer | Pre-existing repo-wide decision (`ci.yml` runs `--ignore=tests/e2e`), already in `deferred-work.md` |
| 11 | blind-hunter | Notice in the rail at laptop width untested; 200 % zoom Notice path untested | false | reject | `test_fr01_landing.py:307` runs at Playwright's default 1280×720 and checks the rail lines with the Notice; 200 % zoom hits the same `max-width: 1023px` rule as the 320 px test |
| 12 | blind-hunter | Facts in main have no heading or landmark | false | reject | They sit inside the `main` landmark; in the rail they had no heading either, and the spec keeps their rail look |
| 13 | blind-hunter | Spec still `in-progress`; width change not in Spec Change Log | false | reject | The status moves with the workflow (now `in-review`); the 1024 px width is in the frozen intent, not a spec change |
| 14 | blind-hunter | Test counts in sensorveiledning row 3 not updated | false | reject | Row 3's count is dated 2026-12-02 and true for that date |
| 15 | blind-hunter | `deferred-work.md` resolved note does not mention that CI skips e2e | false | reject | The very next entry records it; the note is not wrong |
| 16 | edge-case-hunter | Two `role="status"` Notices; crossing 1024 px with the backend down may announce again | low | reject | Needs the backend down and a resize across 1024 px; the fix adds a prop to `Notice` |
| 17 | edge-case-hunter | Assert inside `finally` masks the real failure | low | reject | Python chains the exceptions, so pytest still shows the original failure; this only happens when the API never comes back |

## Design Notes

The facts must move out of the rail into main, and CSS alone cannot do that without `display: contents`, which is banned. So the facts and the Notice are rendered twice, and each width shows only one copy (`display: none` on the other, which removes it from the accessibility tree too). Planner's choice: when the venue is not loaded, the Notice moves with the facts, because it stands in for them.

## Verification

**Commands:**
- `uv run pytest tests/e2e/test_fr51_landing_order.py tests/e2e/test_fr01_landing.py tests/e2e/test_fr23_accessibility.py tests/e2e/test_fr23_keyboard_and_zoom.py` -- expected: green
- `uv run pytest` -- expected: everything green
- `uv run ruff check .` and `uv run ruff format --check .` -- expected: clean

**Manual checks:**
- On a phone, Landing from the top: Wordmark, the two choices, then the hero, with no tagline. The facts sit just above Before you come. Passed on Lisa's phone, 2026-12-03.
