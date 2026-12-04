---
title: 'Booking list and Outbox on a phone: Seats, emails, and an overview of active Bookings'
type: 'bugfix'
created: '2026-12-03'
status: 'ready-for-dev'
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
- [ ] `frontend/lib/admin-view.js` -- new: per-tab "Show cancelled" get/set and `forgetAdminView()`; guarded `sessionStorage` -- one home for Administrator view state.
- [ ] `frontend/lib/copy.js` -- the two new strings.
- [ ] `frontend/components/BookingList.js` -- Status after Reference; checkbox with count; active first, cancelled last and hidden unless on; muted row class; "Cancelled" in `<em>`; "No active bookings"; Seats name `num`; email cell parts unbreakable.
- [ ] `frontend/components/AdminBar.js`, `SignIn.js` -- `forgetAdminView()` before the Sign-out redirects and the post-sign-in redirect.
- [ ] `frontend/components/Outbox.js`, `EmailAsSent.js` -- recipient through `breakable`; lines accept nodes.
- [ ] `frontend/app/styles.css` -- muted cancelled rows, email column sizing, Outbox recipient wrap with `overflow-wrap: anywhere` fallback.
- [ ] `tests/e2e/test_fr16_booking_list.py` -- the matrix rows above (raw inserts for cancelled and long-email Bookings), Seats alignment, axe with the toggle on.
- [ ] `tests/e2e/test_fr17_outbox.py` -- long recipient at 320 and 384 px.
- [ ] `EXPERIENCE.md`, `DESIGN.md` -- record the decisions.

**Acceptance Criteria:**
- Given a cancelled Booking shown, when its text colour is measured, then contrast with the page is at least 4.5:1.
- Given the checkbox, when used with the keyboard alone, then Space toggles it and focus stays on it.
- Given the full e2e suite, when it runs, then it passes, and axe reports no A or AA failure on the Booking list and Outbox.

## Spec Change Log

## Review Triage Log

## Verification

**Commands:**
- `cd frontend && npm run build` -- expected: builds without errors
- `uv run ruff check . && uv run pytest tests/e2e/test_fr15_sign_in.py tests/e2e/test_fr16_booking_list.py tests/e2e/test_fr17_outbox.py -q` -- expected: all pass
- `uv run pytest -q` -- expected: whole suite passes (e2e run locally)

**Manual checks:**
- Phone (Chrome): Seats aligned, emails break before "@", cancelled hidden by default and easy to show, Outbox has no sideways scroll.

## Implementation Notes
