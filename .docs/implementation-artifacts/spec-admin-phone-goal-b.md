---
title: 'Booking list and Outbox on a phone: Seats, emails, and an overview of active Bookings'
type: 'bugfix'
created: '2026-12-03'
status: 'done'
baseline_commit: 'aea0d3793b3ddf6584f6cf8fef34cd422edcb309'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/.docs/planning-artifacts/ux-designs/ux-booking-platform-2026-11-05/DESIGN.md'
  - '{project-root}/.docs/planning-artifacts/ux-designs/ux-booking-platform-2026-11-05/EXPERIENCE.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Lisa's phone check of the Administrator pages (2026-12-03, Samsung A57, Chrome) found: in the Booking list's Seats column numbers and Sauna names do not line up; long emails break inside the name as well as before "@"; a cancelled Booking is hard to tell apart because Status sits far right; and the Outbox scrolls sideways because the "To {email}" line never wraps.

**Approach:** Line up the Seats column, break emails only before "@" on both pages, and let the Booking list show at a glance who holds an active Booking.

**Decisions (Lisa, 2026-12-03):**
- Cancelled Bookings are hidden by default. A clearly visible native checkbox "Show cancelled ({n})", with the day's number of cancelled Bookings, sits in the date bar under Previous day and Next day and shows them on request.
- Its state is kept per tab across days and Outbox and back, and starts off again at Sign out and at a new Sign-in.
- When shown, cancelled Bookings come last in their Session group. Their row and history lines are in a muted, greyer text colour that still meets 4.5:1; the word "Cancelled" in Status is in italics. Never strikethrough.
- The Status column moves to right after Reference.
- A Session group whose Bookings are all cancelled shows "No active bookings" while they are hidden.
- An email in the Booking table never breaks inside its name or domain, only before "@": the Email column grows to fit and the table scrolls further in its own box.
- A Private sauna's name in Seats is right-aligned like the numbers and the header.

## Boundaries & Constraints

**Always:** AD-27 holds: nothing here adds a history entry (the checkbox changes no address). Cancelled stays said in words (WCAG 1.4.1). Nothing scrolls the page sideways from 320 px; tables scroll in their own box. Stored text stays React text (IV-5).

**Never:** No API or database change; no new dependency; `breakable` keeps its behaviour on guest pages; no `localStorage` or cookie; the session figures (Seats booked/left) do not change with the toggle.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Default | Day with 3 active, 2 cancelled | Only the 3 active; checkbox "Show cancelled (2)" unticked | N/A |
| Toggle on | Tick it | Cancelled shown after the active ones in each group, muted | N/A |
| Kept | Ticked, then Next day / Outbox and back | Still ticked | N/A |
| Reset | Ticked, Sign out, Sign in | Unticked | N/A |
| All cancelled | Group with only cancelled, unticked | "No active bookings"; no table | N/A |
| None cancelled | Day with 0 cancelled | "Show cancelled (0)" | N/A |
| Storage blocked | `sessionStorage` throws | Starts unticked, toggling still works in the page | Swallowed |
| Long email | "fredrikkelangtnavnkjempelangeposttestidag@testepost.no" at 320 and 384 px | Booking table: two whole lines; Outbox: breaks before "@", page scrollWidth ≤ clientWidth | Outbox only: a part longer than the line may break |

</frozen-after-approval>

## Code Map

- `frontend/components/BookingList.js` -- `SessionGroup` (header, "No bookings", Booking table with `<colgroup>` and `COLUMNS = 7`); `statusText(b)`; whole-sauna Seats is a plain `<td>`, numbers `td.num`; `col-email` uses `breakable`; date bar with `date-bar-links`.
- `frontend/lib/copy.js:408` -- `BOOKING_LIST`; add "Show cancelled ({n})" and "No active bookings".
- `frontend/lib/draft.js` -- pattern for guarded `sessionStorage` (try/catch, effects only).
- `frontend/components/AdminBar.js` -- `signOut`: both `window.location.replace(SIGN_IN_PATH)` paths.
- `frontend/components/SignIn.js:67` -- redirect after a successful sign-in (line 43, already signed in, keeps state).
- `frontend/components/Outbox.js`, `EmailAsSent.js` -- recipient line passed as `lines` text into `p.reference-label`.
- `frontend/components/BookingSummary.js:7` -- `breakable(text)`: `<wbr>` before "@". Reuse, do not change.
- `frontend/app/styles.css:1838-1895, 2038-2050` -- `.booking-table` (fixed layout, `td { overflow-wrap: anywhere }`, column widths, `min-width: 960px` below 1024 px).
- `tests/e2e/test_fr16_booking_list.py:289` (320 px box and email test), `tests/e2e/test_fr17_outbox.py`, `tests/e2e/test_fr15_sign_in.py` (sign-in/out helpers).
- `EXPERIENCE.md:239, 264, 571`, `DESIGN.md:456` -- Status column, narrow screens, Booking table.

## Tasks & Acceptance

**Execution:**
- [x] `frontend/lib/admin-view.js` -- new: per-tab "Show cancelled" get/set and `forgetAdminView()`; guarded `sessionStorage` -- one home for Administrator view state.
- [x] `frontend/lib/copy.js` -- the two new strings.
- [x] `frontend/components/BookingList.js` -- Status after Reference; checkbox with count; active first, cancelled last and hidden unless on; muted row class; "Cancelled" in `<em>`; "No active bookings"; Seats name `num`; email cell parts unbreakable.
- [x] `frontend/components/AdminBar.js`, `SignIn.js` -- `forgetAdminView()` before the Sign-out redirects and the post-sign-in redirect.
- [x] `frontend/components/Outbox.js`, `EmailAsSent.js` -- recipient through `breakable`; lines accept nodes.
- [x] `frontend/app/styles.css` -- muted cancelled rows, email column sizing, Outbox recipient wrap with `overflow-wrap: anywhere` fallback.
- [x] `tests/e2e/test_fr16_booking_list.py` -- the matrix rows above (raw inserts for cancelled and long-email Bookings), Seats alignment, axe with the toggle on.
- [x] `tests/e2e/test_fr17_outbox.py` -- long recipient at 320 and 384 px.
- [x] `EXPERIENCE.md`, `DESIGN.md` -- record the decisions.

**Acceptance Criteria:**
- Given a cancelled Booking shown, when its text colour is measured, then contrast with the page is at least 4.5:1.
- Given the checkbox, when used with the keyboard alone, then Space toggles it and focus stays on it.
- Given the full e2e suite, when it runs, then it passes, and axe reports no A or AA failure on the Booking list and Outbox.

## Spec Change Log

## Review Triage Log

| # | Layer | Finding | Verdict | Route | Evidence |
|---|-------|---------|---------|-------|----------|
| 1 | verification-gap | Blocked-storage test never remounts the list, so the in-memory fallback is untested | medium | patch | "Next day" keeps `BookingList` mounted; only the Outbox trip calls `readShowCancelled` with `memory` set |
| 2 | verification-gap | Muted colour of a cancelled Booking's history lines is not asserted | low | patch | Only `tr.booking-row` cells are checked; fr27 shows a cancelled Booking with history but checks text only |
| 3 | edge-case | Checkbox unmounts on every day change (`cancelledCount` null while loading) | low | patch | `setResult({status:'loading', data:null})` at BookingList.js:282; the date bar jumps on every Previous/Next day |
| 4 | edge-case + blind | Raw Outbox row in fr17 long-recipient test is never deleted | low | patch | `module_leaves_no_rows` deletes outbox rows only by booking_id/change_id (conftest.py:185) |
| 5 | blind | CSS comment still says the Booking table has fixed columns and wraps emails | low | patch | Bookings table is now `table-layout: auto`; the first sentence contradicts the rule below it |
| 6 | blind | Test never shows unticking is stored | low | patch | Unchecked is the default, so the final assert passes without `writeShowCancelled(false)` |
| 7 | blind | DESIGN.md lacks the Outbox caveat that an over-long part may break | low | patch | EXPERIENCE.md, CSS and fr17 accept it; DESIGN.md says only "breaks before @" |
| 8 | edge-case | `setItem` quota error leaves a stale stored value over `memory` | low | reject | A one-word value under quota pressure is not met in everyday use; fix adds a nested guard |
| 9 | edge-case | Non-email text in Email cell cannot wrap | low | reject | Emails are validated on booking; worst case the table scrolls in its own box, never the page |
| 10 | blind | `statusText` slices on the "Cancelled" prefix | false | reject | fr27/fr33/fr16 assert the full Status text by regex, so a copy drift fails CI |
| 11 | blind | `emailText` duplicates `breakable` | low | reject | Spec keeps `breakable` unchanged on guest pages; merging adds a parameter for no user harm |
| 12 | blind | `OUTBOX.to('')` depends on the template's shape | false | reject | fr17 asserts the full "To {email}" text, so a template change fails CI |
| 13 | blind | No per-group hint that cancelled Bookings are hidden | low | reject | Out of scope by intent: Lisa chose a day count in the date bar and "No active bookings" only for all-cancelled groups |
| 14 | blind | 401 Sign-out branch is untested | low | reject | `SignIn.js` forgets the view on the next sign-in anyway; no user-visible effect |
| 15 | blind | Outbox test at 320 px is weak; `LONG_EMAIL` duplicated | low | reject | The matrix allows a mid-name break at 320 px; duplication is two test constants |
| 16 | blind | Contrast helper ignores scroll-shadow gradients; colours pinned | low | reject | Shadows are only at the box edges; the 4.5:1 floor is the acceptance criterion |
| 17 | blind | Other e2e tests not checked for hidden cancelled rows | false | reject | Full suite ran: 990 passed |
| 18 | blind | Spec/log look unfinished ("not committed") | low | reject | The log is updated and committed with the code at the end of the session |
| 19 | edge-case | Rerun on the same stack finds an earlier LONGMAIL row | low | patch | Same root cause as #4; deleting the row fixes both |

## Verification

**Commands:**
- `cd frontend && npm run build` -- expected: builds without errors
- `uv run ruff check . && uv run pytest tests/e2e/test_fr15_sign_in.py tests/e2e/test_fr16_booking_list.py tests/e2e/test_fr17_outbox.py -q` -- expected: all pass
- `uv run pytest -q` -- expected: whole suite passes (e2e run locally)

**Manual checks:**
- Phone (Chrome): Seats aligned, emails break before "@", cancelled hidden by default and easy to show, Outbox has no sideways scroll.

## Implementation Notes

- The Bookings table (not the Saunas table) uses `table-layout: auto`: every column but Email keeps its width, so Email takes the rest as before and grows only when an email's name or "@domain" is wider. Email parts are `.email-part` spans (`white-space: nowrap`) around a `<wbr>`; `breakable` is unchanged and still used by the Booking summary and now the Outbox recipient.
- `lib/admin-view.js` keeps "Show cancelled" in `sessionStorage` (`admin:show-cancelled`) with an in-memory fallback when storage throws; `forgetAdminView()` runs before both Sign-out redirects and before the post-sign-in redirect (not when already signed in).
- The checkbox renders once the day's data is loaded (the count needs it), inside `.date-bar-nav` under the day links.
- Existing e2e tests updated for the new column order and for cancelled Bookings being hidden (`admin.show_cancelled`): fr26, fr27, fr30 (Seats name now `num`), fr33 cancel.
- Verified: `npm run build` OK; `ruff check` and format check OK; fr15+fr16+fr17 e2e 49 passed; full `uv run pytest -q` 990 passed after the review patches (2026-12-03).
