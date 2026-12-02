---
title: 'FR-51: mobile layout and any window size (WCAG 1.4.10 Reflow)'
type: 'feature'
created: '2026-12-02'
status: 'ready-for-dev'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/.docs/planning-artifacts/ux-designs/ux-booking-platform-2026-11-05/EXPERIENCE.md'
  - '{project-root}/.docs/planning-artifacts/ux-designs/ux-booking-platform-2026-11-05/DESIGN.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Below 1024 px the site has only a simple stack, built for 200 % zoom. Fixed paddings, fixed table columns and a `min-width: 320px` table still overflow at 320 px, so WCAG 1.4.10 Reflow is a stated known gap (FR-23, README "Ikke levert", sensor guide row 4).

**Approach:** Make every guest and Administrator page work from 320 px up with no horizontal page scroll, in the one stylesheet. Then remove 1.4.10 from the known gaps and prove it with a 320 px e2e pass that runs axe and the scroll check on every state.

## Boundaries & Constraints

**Always:**
- Use `frontend/app/styles.css` only. Do not add a CSS framework, CSS modules, `style` props or another stylesheet (architecture Styling).
- Keep the layouts at 1024 px and up exactly as they are. All existing e2e tests stay green.
- Keep reading order and tab order unchanged. The rail stays last in tab order. Focus is never hidden (WCAG 2.4.11).
- Targets stay at least 24×24 px. Type tokens do not change (DESIGN.md Narrow screens).

**Never:**
- No `overflow-x: hidden` on `html`, `body` or the shell to mask overflow.
- No new pages and no change to copy or behaviour, except what Decisions below says.
- No Fixed action bar and no Landing reordering (decision, Lisa 2026-12-02: reflow now; the bar is its own PR, see deferred-work.md). Total and "Continue booking" stay in `.rail-book` below the Session list.

**Decisions:**
- Scope is reflow only. The existing simple stack is made to fit from 320 px (Lisa, 2026-12-02).
- Each Booking list table sits in its own scroll container: `div.table-scroll` with `overflow-x: auto`, `tabindex="0"`, `role="region"` and an `aria-label` that names the table. 1.4.10 exempts data tables, so the page itself never scrolls sideways (Lisa, 2026-12-02).

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Every state at 320 | each `STATES` entry at 320×640 | `scrollWidth <= clientWidth`; axe reports no A or AA failure, 1.4.10 included | test fails and names the state |
| Wordmark | 52 px wordmark at 320 | fits, or wraps inside its own box | — |
| Long values | long email or Sauna name in the Booking summary or Booking list | wraps; the page does not scroll | — |
| Date picker | `.date-pop`, 348 px, at 320 | fits inside the gutter (max-width 100 %) | — |
| Session row | `minmax(112px, max-content)` time column at 320 | the row fits, and its text wraps | — |

</frozen-after-approval>

## Code Map

- `frontend/app/styles.css` -- the one stylesheet.
  - Tokens are at :134-140.
  - The stack is at :1912-1975 (`max-width: 1023px`). Extend it, or add `max-width: 599px` for phones.
  - Overflow sources at 320 px:
    - `--space-9` (56 px) horizontal padding is never reduced at :528/538/540/546/556/599/642/655 (Landing) and :1629/1635 (`.admin-main`, `.admin-notice`).
    - `.session-row` :919; `.summary-row` 96/140 px at :1264/1296.
    - `.button-primary` `nowrap` at :400.
    - `.booking-table` fixed columns at :1832-1884.
    - `.placement-table` `min-width: 320px` at :1893; `.col-sauna` 160 px at :1900.
    - `.seat-picker` 10 columns at :899; calendar 7 columns at :818.
    - `.date-bar-field` and `.date-pop` 348 px at :1676/1710.
- `frontend/components/BookingList.js:89,142` -- the two tables. Today they sit directly in `section.session-group`.
- `frontend/components/BookSeats.js:253-288`, `PrivateSauna.js:455-491` -- `div.rail-book`. Do not change these; it stays below the Session list.
- `frontend/components/GuestShell.js`, `Rail.js`, `AdminBar.js` -- the shells. `.admin-bar` already wraps.
- `tests/e2e/a11y.py`:
  - :27-28 `KNOWN_GAPS = {"wcag1410"}`. Empty it.
  - :30 `WIDTHS`. Add `320: 640`.
  - `no_horizontal_scroll`, `check_axe`.
- `tests/e2e/test_fr23_accessibility.py` -- `STATES` :180 and `test_axe_and_no_horizontal_scroll` :204, which cover every guest and admin state. The docstring is at :7. `test_the_only_known_gap_is_reflow` at :55-56 must be inverted.
- Docs to update:
  - `README.md:24,27` (Ikke levert).
  - `tests/manual/core-accessibility.md:10`.
  - `.docs/sensorveiledning-kravsporing.md:12` (row 4).
  - `styles.css:1912-1919` comment.
  - EXPERIENCE.md Responsive table (mark FR-51 as built).

## Tasks & Acceptance

**Execution:**
- [ ] `tests/e2e/a11y.py`, `tests/e2e/test_fr23_accessibility.py` -- Add 320×640 to the widths and empty `KNOWN_GAPS`. Turn the known-gap test into "no known gaps", then run it to see it fail first.
- [ ] `frontend/app/styles.css` -- Add a phone section (`max-width: 599px`, plus the existing 1023 px block):
  - gutters of `--gutter-narrow` (16 px), and `--space-9` padding goes to the gutter;
  - `.button-primary` may wrap;
  - `.session-row` and `.summary-row` columns shrink;
  - the seat picker goes to 5×2;
  - `.table-scroll` gets `overflow-x: auto` and a visible focus ring; the tables keep their columns inside it;
  - remove `min-width: 320px` on `.placement-table`, or keep it inside the scroll box.
- [ ] `frontend/components/BookingList.js` -- Wrap both tables (:89, :142) in `div.table-scroll`, labelled as Decisions says. The page does not scroll; only the table scrolls, and it can be reached by keyboard.
- [ ] Docs listed in the Code Map -- 1.4.10 is no longer a gap. FR-51 is delivered.

**Acceptance Criteria:**
- Given any page in `STATES`, when it is shown at 320×640, 1024, 1366 and 1920, then it has no horizontal page scroll and axe reports no A or AA failure, with no known gaps.
- Given the booking flow at 320 px, when it is done by keyboard alone, then focus is always visible and never covered.
- Given the README and the sensor guide, when they are read after the merge, then neither lists 1.4.10 or FR-51 as not delivered.

## Implementation Notes

## Spec Change Log

## Review Triage Log

## Verification

**Commands:**
- `uv run pytest tests/e2e/test_fr23_accessibility.py` -- expected: green, with the 320 px states included.
- `uv run pytest tests/e2e` -- expected: everything green; no regression at laptop widths.
- `uv run ruff check .` -- expected: clean.

**Manual checks:**
- Look at screenshots at 320 px of Landing, Book seats, Review, Confirmation and the Booking list. The 52 px wordmark fits, and nothing is cut off.
