---
title: 'FR-51: Fixed action bar on phones (Book seats, Private sauna)'
type: 'feature'
created: '2026-12-02'
status: 'done'
baseline_commit: 'bb7e24053ae4a30077a62def7eb2b1cf5e8d0ae1'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/.docs/implementation-artifacts/spec-fr-51-mobile-layout.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** On a phone, the Total and "Continue booking" on Book seats and Private sauna sit in `.rail-book` below the Session list, so the guest scrolls past every question before the action shows. EXPERIENCE.md (Narrow layout, Component table) and DESIGN.md (Fixed action bar) specify a bar fixed at the bottom that holds the page's one action, is always visible, exists once, and never covers focus or content.

**Approach:** Below 600 px, and only when the window is at least 500 px tall, the Total block and Continue on Book seats, and Continue on Private sauna, are drawn in a bar fixed to the bottom of the window. The bar's DOM place is unchanged. The page reserves room under its content and sets `scroll-padding-bottom`, so nothing (focus included) stays hidden behind the bar.

## Boundaries & Constraints

**Always:**
- Bar look per DESIGN.md: `--color-surface` fill, 1 px `--color-border` line on top, `--space-3` padding, a full-width Primary button. No shadow.
- One stylesheet (`frontend/app/styles.css`). The Total and Continue stay where they are in the DOM, in `.rail-book`, the rail stays last in tab order, and reading order is unchanged. Continue exists once.
- WCAG 2.4.11: no focused element is ever covered by the bar. Targets are at least 24×24 px. The `aria-live` total keeps working.
- At 600 px and wider, every page looks and behaves exactly as on PR #41's branch. Below 600 px but shorter than 500 px, the only change is the compact Wordmark.
- All existing e2e tests stay green.

**Never:**
- No `overflow-x: hidden` and no hiding content under the bar.
- No bar on Landing, Details, Review, Confirmation or the Administrator pages.
- No Landing reordering (still deferred). No copy changes.
- No second Continue, and no JS scroll listeners.

**Decisions:**
- Wordmark stays where it is (Lisa, 2026-12-02, for usability): on Book seats and Private sauna it stays in the rail below the Session list, so the page starts with the task, and what is seen matches the focus order. It is made more compact below 600 px on every guest page: the logo is 72 px instead of 117 px (`--wordmark-logo-size`), with a `--space-3` gap. The name keeps its 52 px type token (DESIGN.md: type tokens do not change on narrow screens). Logo and name do not fit side by side at 320 px, so the logo stays centred over the name. This gives Details, Review and Confirmation, where the rail is drawn above main, about 55 px more of the first view.
- The bar holds Total and Continue on Book seats, and Continue only on Private sauna (it has no Total).

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Phone, Book seats | 320×640, nothing chosen | the bar shows Continue; the Total line is empty (as today) | — |
| Total updates | seats and a Session chosen | "Total NOK X incl. VAT" in the bar, announced via the existing `aria-live` | — |
| Private sauna | 320×640 | the bar holds Continue only; it has no Total | — |
| Keyboard at 320×640 | Tab through date, calendar, seats, Sessions, then Continue | each focused element is fully visible and never under the bar | e2e fails and names the element |
| End of page | scrolled to the bottom | the last link (Privacy notice) sits above the bar, not under it | — |
| Short window | 320×480, or 400 % zoom (320×256), or a landscape phone | no fixed bar; the action is in the flow as today | — |
| 200 % zoom on a laptop | 683 or 960 px wide | no bar (600 px and wider) | — |
| Wordmark on phones | 320×640, Book seats and Review | Book seats: the Wordmark is in the rail below the Session list, as today. Both pages: the logo is 72 px and centred over the 52 px name | — |
| Wordmark at 600 px and up | 683 px (200 % zoom) | logo 117 px, as today | — |
| Continue with errors | nothing chosen, Continue pressed | the Error summary at the top takes focus, as today | — |

</frozen-after-approval>

## Code Map

- `frontend/components/BookSeats.js:253-285` -- `div.rail-book`: `<TotalBlock>` (255), `<PrimaryButton>` Continue (256), `dl.rail-facts`, `<Wordmark>`, `.rail-links`. Wrap TotalBlock and Continue in one `div.action-bar`. Keep their order and everything else.
- `frontend/components/PrivateSauna.js:454-488` -- the same rail with no TotalBlock. Wrap Continue (456) in `div.action-bar`.
- `frontend/components/TotalBlock.js:18-26` -- `p.total[aria-live=polite]`, empty until seats are chosen. Do not change it.
- `frontend/components/ErrorSummary.js:17-22` -- it focuses itself at the top of main. Do not change it.
- `frontend/app/styles.css`:
  - `.rail-book`, `.total-block`, `.total` are at :977-999.
  - The 1023 px block puts the rail under main (:1965-1980).
  - The phone block starts at :2018. Add the bar rules inside `@media (max-width: 599px) and (min-height: 500px)`.
  - No `position: fixed` or `scroll-padding` exists yet. `z-index: 10` is only on `.date-pop`, so the bar must stay under it, or the pop-up must win.
  - The global `* { box-shadow: none }` is at :162.
  - Tokens: `--color-surface`, `--color-border`, `--space-3`, `--button-height` 48 px.
  - Update the comment at :1940-1943, which says the bar is a later change.
- `tests/e2e/a11y.py:37-56,87-103` -- `press`/`tab_to` call `scrollIntoView({block:'nearest'})`, then require the element's centre to be in the viewport and topmost (`elementFromPoint`). `scroll-padding-bottom` makes `scrollIntoView` keep clear of the bar.
- `tests/e2e/test_fr23_keyboard_and_zoom.py:155` -- the `320x640-phone` run tabs through Book seats with the bar active. It must stay green.
- `tests/e2e/test_fr02_book_seats.py:86-113`, `tests/e2e/test_fr30_private_sauna.py:118,184-214` -- the rail DOM order, the button inside `.rail`, and one button in `.rail`. These run at laptop sizes and must stay green unchanged.
- Docs: EXPERIENCE.md (Narrow layout line 569, the Responsive table row "Below 1024 px"), README "Ikke levert" (the bar bullet), `deferred-work.md` (the bar entry: mark it resolved), `tests/manual/core-accessibility.md` if a row names the bar.

## Tasks & Acceptance

**Execution:**
- [x] `tests/e2e/test_fr51_action_bar.py` (new) -- At 320×640, write tests for each matrix row on Book seats and Private sauna. Check:
  - the bar is `position: fixed` at the bottom and holds Total and Continue;
  - a Tab walk with `a11y.tab_to` (focus is never covered);
  - the last link is above the bar when scrolled to the bottom;
  - no bar at 320×480 and at 683 px;
  - `no_horizontal_scroll`, and axe at 320.

  Run them and see them fail first.
- [x] `frontend/components/BookSeats.js`, `frontend/components/PrivateSauna.js` -- Wrap the existing Total block and Continue in `div.action-bar`. Change no other markup.
- [x] `frontend/app/styles.css` -- Bar rules under `(max-width: 599px) and (min-height: 500px)`:
  - the fixed bar, in DESIGN.md's look, full width;
  - the room it needs reserved at the bottom of the page;
  - `scroll-padding-bottom` on `html` while a bar is present (`:has(.action-bar)`);
  - the date pop-up still opens above the bar.
- [x] `frontend/app/styles.css` -- In the phone block: the compact Wordmark (logo 72 px, `--space-3` gap, centred over the name). Test it at 320×640 on Book seats and Review, and at 683 px (unchanged).
- [x] Docs from the Code Map -- the bar is built, and the Wordmark is compact on phones (DESIGN.md Narrow screens). EXPERIENCE.md's [ASSUMPTION] "The Wordmark moves to the top" is replaced by Lisa's decision.

**Acceptance Criteria:**
- Given Book seats at 320×640, when the guest scrolls anywhere, then the Total and Continue stay visible at the bottom, and Continue is still the last stop before the rail facts in tab order.
- Given any focused element at 320×640, when it is reached with Tab or Shift+Tab, then no part of it is under the bar.
- Given the full e2e suite, when it runs, then everything passes, including the zoom and tab-order tests at laptop sizes.

## Implementation Notes

- Markup: `div.action-bar` wraps `<TotalBlock>` + Continue (BookSeats.js) and Continue alone (PrivateSauna.js), first in `.rail-book`. At 600 px and up the wrapper is a plain block, so the laptop layout and the rail DOM-order tests are unchanged.
- CSS (last section of `styles.css`, `@media (max-width: 599px) and (min-height: 500px)`): `--action-bar-height` is set on `html:has(.action-bar)` from tokens: 1 px line + 2 x `--space-3` + `--button-height` (73 px, Private sauna); plus the one-line Total (`--type-total-size` x `--type-total-line`) and its `--space-3` gap when the bar holds `.total-block` (about 118 px, Book seats; kept even while the Total is empty, so nothing jumps); 200 px when the "could not be loaded" Notice stands in for the Total. The rail keeps `--space-8 + --action-bar-height` under its content; `scroll-padding-bottom` is the bar height plus `--space-3` for the focus ring. `z-index: 5`, under `.date-pop` (10), which today is only on the Booking list.
- Compact Wordmark in the `max-width: 599px` block: `--wordmark-logo-size: 72px` on `:root` and `gap: var(--space-3)`; the logo was already `align-self: center`.
- Tests: `tests/e2e/test_fr51_action_bar.py` (22 tests). They failed first (no `.action-bar`). A mutation without `scroll-padding-bottom` and without the reserved room failed 4 of them (both Tab walks and both end-of-page checks), so the guards are tested.
- "The date pop-up still opens above the bar" is not verified by a test: `.date-pop` is only on the Booking list, never on a page with the bar. The bar's `z-index: 5` is below the pop-up's 10, so it would lose, but that is not testable today.
- Review fixes (2026-12-02): the empty Total line keeps its one-line height in the bar (`.action-bar .total` min-height), so the bar does not grow when seats are chosen (tested); the bar section is wrapped in `@supports selector(:has(a))`, so a browser without `:has()` keeps the action in the flow instead of a fixed bar with no room kept; the Tab walks check the browser's own focus scroll before `a11y.assert_focus_visible` scrolls, and count the focus ring; new tests cover the venue-unavailable Notice in the bar (backend stopped) and the Error summary links on both pages.
- The Error summary check does not assert the focus ring: the Continue press is a mouse click, so `:focus-visible` draws none (as today). It asserts the summary is in view and clear of the bar.

## Spec Change Log

## Review Triage Log

Review 1 (2026-12-02): blind-hunter, edge-case-hunter, verification-gap. No intent_gap or bad_spec; review_loop_iteration stays 0.

| # | Source | Finding | Verdict | Route | Evidence |
|---|---|---|---|---|---|
| 1 | blind, edge | The bar grows ~33 px when the Total appears (empty `p.total` is 0 px high); the "nothing jumps" claim is wrong | medium | patch | `TotalBlock.js:19-25` renders an empty `<p>`; fixed with `min-height` on `.action-bar .total` and a same-height assert |
| 2 | verif, blind, edge | The venue-unavailable Notice state (fixed 200 px reserve) is never rendered at phone size | maybe-false (medium) | patch | No test opened `/book-seats` at 320 with the backend down; the new test passes, so 200 px is enough |
| 3 | verif | The e2e layer (and the new tests) does not run in CI | medium | defer | `.github/workflows/ci.yml` runs `--ignore=tests/e2e`; a repo-wide decision that predates this change |
| 4 | blind, edge | The reserved height is a fixed token sum, so larger text-only zoom, text spacing (1.4.12) or a wrapped label can make the bar taller than the room | maybe-false (medium) | defer | Holds at default text; a fix needs runtime measurement (JS), beyond this spec's CSS-only approach |
| 5 | blind | `assert_fixed_bar` checks only button height >= 24, not bar height <= reserve | false | reject | `assert_end_clear_of_bar` asserts the lowest content is above the bar's top, which fails if the bar is taller than the reserve |
| 6 | blind | The under-bar check ignores the focus ring | low | patch | `_UNDER_BAR` used the border box only; outline width + offset now added |
| 7 | blind, edge | The on-screen keyboard on a real phone may cover `#date` or flip the height query | maybe-false (medium) | defer | Browser-dependent (visual vs layout viewport); not reproducible in Playwright desktop Chromium |
| 8 | blind | CSS comment says "about 55 px"; the sum is 51 px | low | patch | 117-72 + 18-12 = 51; comment now "about 50 px" |
| 9 | blind | Compact Wordmark not tested on Details, Confirmation, Landing | low | reject | One shared `:root` rule in the phone block; Book seats and Review cover both rail placements |
| 10 | blind | EXPERIENCE.md says the bar is "last in tab order" | low | patch | The rail facts and links follow it; reworded |
| 11 | blind | Stale doc text (1024 px [ASSUMPTION], "always visible" bullet, DESIGN.md wordmark check, bar holds only a button) | low | patch | Each line contradicted the built behaviour; reworded |
| 12 | blind | The Landing reordering lost its open tracking entry once the bar entry was marked resolved | medium | patch | New open entry appended to `deferred-work.md` |
| 13 | blind | Sensor guide row 3 test counts are stale | low | patch | Updated from the full run before the PR |
| 14 | blind | The Error summary test only clicks with the mouse | low | reject | The summary takes focus at the top of main, far from the bar; the keyboard path through its links is covered by #17 |
| 15 | blind | The ticked date pop-up sub-task is unverified | low | patch | `.date-pop` is only on the Booking list; recorded in Implementation Notes |
| 16 | edge | `tab_walk` checks after `a11y.press`, whose own `scrollIntoView` hides how the browser scrolls focus | medium | patch | `a11y.py:40` scrolls before measuring; the walk now checks after `page.keyboard.press` and before the a11y check |
| 17 | edge | The Error summary links focus fields with `focus()`; no test checks they land clear of the bar | maybe-false (medium) | patch | `BookSeats.js:34-45`, `PrivateSauna.js:46-50,403`; new tests follow every link at 320×640 |
| 18 | edge | Without `:has()` the fixed rule survives but the reserve and scroll padding do not | low | patch | Direct fix: the block is wrapped in `@supports selector(:has(a))` |
| 19 | edge | No Private sauna test for the matrix row "Continue with errors" | medium | patch | The matrix row covers both pages; test added |

## Design Notes

The bar's height can change: the Total line is empty or one line, and Continue may wrap. Reserve room from a measured custom property (for example, `--action-bar-height`, sized for a one-line Total plus a 48 px button plus padding). The test then asserts that the reserved space is at least the bar's rendered height, so a guess that is too small fails loudly. The `min-height: 500px` guard keeps the bar out of short windows. There a fixed bar would take a large part of the screen (400 % zoom, landscape phones).

## Verification

**Commands:**
- `uv run pytest tests/e2e/test_fr51_action_bar.py tests/e2e/test_fr23_keyboard_and_zoom.py tests/e2e/test_fr02_book_seats.py tests/e2e/test_fr30_private_sauna.py` -- expected: green.
- `uv run pytest` -- expected: everything green.
- `uv run ruff check .` and `uv run ruff format --check .` -- expected: clean.

**Manual checks:**
- Screenshots at 320×640 of Book seats (top, middle, bottom of the page) and Private sauna: the bar sits on top of the page, nothing is hidden behind it at the end of the page, and it has a line and no shadow.
