---
title: 'Booking list: a "Today" link in the date bar'
type: 'feature'
created: '2026-12-04'
status: 'ready-for-dev'
route: 'dispatch'
review_loop_iteration: 0
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Since B2 (spec-b2-booking-list-remembers-day) the Administrator bar's "Booking list" link returns to the last day shown, so on the phone the only ways back to today are the date field, the calendar or a new sign-in (open point from `.logs/lisa-larsen/920-2026-12-04-09-20-50-b2-booking-list-husker-dag.md`).

**Approach:** The Booking list's date bar gets a "Today" Text link after "Previous day" and "Next day" that opens the API's today.

**Decisions (Lisa, 2026-12-04):**
- All widths: one date bar for phone and laptop, no breakpoint rule.
- Always shown once today is known, also on today itself (then it just reloads today); the row never changes width.
- Order: Previous day · Next day · Today. Today in the middle would read as if Previous and Next meant yesterday and tomorrow, while they move relative to the day shown.

## Boundaries & Constraints

**Always:** The link targets the API's `today` (the Booking list response already carries `today`); the browser clock is never read (AD-4, AD-16). It replaces the history entry like the other day links (AD-27, `history.length` never grows). It is a real link (keyboard, focus ring, Text link style). Nothing overflows the page at 320 px or 200 % zoom (FR-51).

**Never:** No change to the Administrator bar's "Booking list" link (B2 stays). No new API field or endpoint. No `localStorage`/cookie.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Other day | `?date=` a day other than today | "Today" opens `?date=<today>`; list, field and last day (B2) show today | N/A |
| First load | list not yet answered | link not rendered until `today` is known (no guessed date) | N/A |
| Load failed | API error | link only if a `today` was known from an earlier answer | Notice as today |

</frozen-after-approval>

## Code Map

- `frontend/components/BookingList.js` -- `BookingList()` renders `.date-bar-links` (Previous day / Next day as `<TextLink href={dayHref(...)} replace>`); `result.data.today` is available after load; keep the last known `today` in a ref like `lastCount` so the bar does not jump while the next day loads. Update the header comment.
- `frontend/lib/copy.js` -- `BOOKING_LIST` (line ~408): add `today: 'Today'`.
- `frontend/app/styles.css` -- `.date-bar-links` (line ~1774), flex with `gap: var(--space-4)`.
- `src/booking_platform/services/booking_list.py` -- `day()` already returns `today`; do not change.
- `tests/e2e/test_fr16_booking_list.py` -- day-link tests (keyboard, ~264, ~594) and the date-bar layout check (~731) to extend.
- `tests/e2e/test_fr15_sign_in.py` -- `history.length` matrix; add the Today step.

## Tasks & Acceptance

**Execution:**
- [ ] `frontend/lib/copy.js` -- add `BOOKING_LIST.today` -- copy lives in one place.
- [ ] `frontend/components/BookingList.js` -- render the Today `TextLink` to `dayHref(today)` with `replace`, last in `.date-bar-links`; header comment -- the feature.
- [ ] `frontend/app/styles.css` -- only if the three links need wrapping at 320 px / 200 % zoom -- layout.
- [ ] `tests/e2e/test_fr16_booking_list.py` -- Today from another day shows today (field, URL, list); not rendered before the first answer; shown on today too and order is Previous day, Next day, Today; no horizontal overflow at 320 px -- behaviour.
- [ ] `tests/e2e/test_fr15_sign_in.py` -- matrix step: Next day, then Today; `history.length` unchanged -- AD-27.

**Acceptance Criteria:**
- Given the Administrator on another day, when they activate "Today" with the keyboard, then today's list shows and `history.length` is unchanged.
- Given Today was used, when they go to Outbox and back through the bar's "Booking list", then today shows (B2's last day is today).

## Verification

**Commands:**
- `uv run pytest tests/e2e/test_fr16_booking_list.py tests/e2e/test_fr15_sign_in.py` -- expected: all pass
- `uv run ruff check . && uv run ruff format --check .` -- expected: clean

**Manual checks (if no CLI):**
- Phone (Samsung A57): the date bar row with Today fits on one line or wraps cleanly; Lisa checks.
