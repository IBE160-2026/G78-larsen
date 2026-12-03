---
title: 'FR-51: Fixed action bar on phones (Book seats, Private sauna)'
type: 'feature'
created: '2026-12-02'
status: 'ready-for-dev'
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
- [ ] `tests/e2e/test_fr51_action_bar.py` (new) -- At 320×640, write tests for each matrix row on Book seats and Private sauna. Check:
  - the bar is `position: fixed` at the bottom and holds Total and Continue;
  - a Tab walk with `a11y.tab_to` (focus is never covered);
  - the last link is above the bar when scrolled to the bottom;
  - no bar at 320×480 and at 683 px;
  - `no_horizontal_scroll`, and axe at 320.

  Run them and see them fail first.
- [ ] `frontend/components/BookSeats.js`, `frontend/components/PrivateSauna.js` -- Wrap the existing Total block and Continue in `div.action-bar`. Change no other markup.
- [ ] `frontend/app/styles.css` -- Bar rules under `(max-width: 599px) and (min-height: 500px)`:
  - the fixed bar, in DESIGN.md's look, full width;
  - the room it needs reserved at the bottom of the page;
  - `scroll-padding-bottom` on `html` while a bar is present (`:has(.action-bar)`);
  - the date pop-up still opens above the bar.
- [ ] `frontend/app/styles.css` -- In the phone block: the compact Wordmark (logo 72 px, `--space-3` gap, centred over the name). Test it at 320×640 on Book seats and Review, and at 683 px (unchanged).
- [ ] Docs from the Code Map -- the bar is built, and the Wordmark is compact on phones (DESIGN.md Narrow screens). EXPERIENCE.md's [ASSUMPTION] "The Wordmark moves to the top" is replaced by Lisa's decision.

**Acceptance Criteria:**
- Given Book seats at 320×640, when the guest scrolls anywhere, then the Total and Continue stay visible at the bottom, and Continue is still the last stop before the rail facts in tab order.
- Given any focused element at 320×640, when it is reached with Tab or Shift+Tab, then no part of it is under the bar.
- Given the full e2e suite, when it runs, then everything passes, including the zoom and tab-order tests at laptop sizes.

## Implementation Notes

## Spec Change Log

## Review Triage Log

## Design Notes

The bar's height can change: the Total line is empty or one line, and Continue may wrap. Reserve room from a measured custom property (for example, `--action-bar-height`, sized for a one-line Total plus a 48 px button plus padding). The test then asserts that the reserved space is at least the bar's rendered height, so a guess that is too small fails loudly. The `min-height: 500px` guard keeps the bar out of short windows. There a fixed bar would take a large part of the screen (400 % zoom, landscape phones).

## Verification

**Commands:**
- `uv run pytest tests/e2e/test_fr51_action_bar.py tests/e2e/test_fr23_keyboard_and_zoom.py tests/e2e/test_fr02_book_seats.py tests/e2e/test_fr30_private_sauna.py` -- expected: green.
- `uv run pytest` -- expected: everything green.
- `uv run ruff check .` and `uv run ruff format --check .` -- expected: clean.

**Manual checks:**
- Screenshots at 320×640 of Book seats (top, middle, bottom of the page) and Private sauna: the bar sits on top of the page, nothing is hidden behind it at the end of the page, and it has a line and no shadow.
