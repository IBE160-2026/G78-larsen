---
title: 'B2: the Booking list link returns to the last day shown'
type: 'bugfix'
created: '2026-12-04'
status: 'done'
route: 'oneshot'
review_loop_iteration: 0
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The Administrator bar's "Booking list" link always opens today (`/admin/bookings`). Since the whole Administrator session keeps one history entry (AD-27), Back no longer returns to the day the Administrator was looking at, so Booking list → Outbox → Booking list loses the day (Lisa's phone check, 2026-12-03, logged in `.logs/lisa-larsen/922-2026-12-03-18-30-28-utlogging-tilbake-spec.md`).

**Approach:** The bar's "Booking list" link goes to the last day shown in this tab.

**Decisions (Lisa, 2026-12-03, from `deferred-work.md`, split from Goal B):**
- The last day is kept per tab in `sessionStorage` through `frontend/lib/admin-view.js` (Goal B's per-tab helper), never `localStorage` or a cookie.
- It is forgotten at Sign out and at a new Sign-in, so a new sign-in starts on today.
- The link still replaces the history entry (`history.length` never grows).
- The `history.length` matrix test in `tests/e2e/test_fr15_sign_in.py` gains the step "Outbox, then Booking list returns to the last day"; the Back swipe is checked on the phone again afterwards (manual, Lisa).

</frozen-after-approval>

## Implementation Notes

- `frontend/lib/admin-view.js`: add `readLastDay()` / `writeLastDay(iso)` beside "Show cancelled", same pattern (key `admin:last-day`, in-memory fallback when storage throws, only `yyyy-mm-dd` accepted on read); `forgetAdminView()` clears it too. Update the header comment.
- `frontend/components/BookingList.js`: `writeLastDay(asked)` as soon as the address names a valid day (so clicking Outbox before the day has loaded still returns there), and `writeLastDay(data.date)` when the API answers (the API's today when the address has no `?date`). The browser clock is never read (AD-4).
- `frontend/components/AdminBar.js`: the Booking list link keeps `href="/admin/bookings"` (server render, open in new tab) but a plain left click is intercepted: `preventDefault()` and `router.replace('/admin/bookings?date=<last day>')`, or the bare path when no day is stored. Read at click time, so the day changed on the Booking list itself is always current. Modifier clicks keep the default. Next's `Link` skips its own navigation when `defaultPrevented`. Already-signed-in visits to Sign-in still open `/admin/bookings` (today) — unchanged.
- Tests: `test_fr15_sign_in.py::test_back_after_sign_out_never_shows_guest_data` waits for `?date={day}` after the bar link and sees the guest again; a reset check (Sign out, sign in, Booking list link → not the old day) and the blocked-storage test (`test_fr16_booking_list.py`) checks Next day → Outbox → Booking list returns to that day.

## Review Triage Log

Blind Hunter, one pass:

- Spec vs code on when the day is written: **false**. The Implementation Notes were already updated: the day is written at once from the address and again from the API. Keeping a day whose load failed is intended, because it is the day the Administrator was on.
- One-click back to today is gone: **false** as a defect. This is Lisa's decision (2026-12-03): the link goes to the last day shown. Today can still be reached through the calendar, the date field or a new sign-in.
- `LINKS[0].href` depends on the array order: **low**, fixed. The handler now takes `l.href`.
- `readLastDay` checks only the format: **low**, rejected. Only valid days are written (the address is checked round-trip, `data.date` comes from the API), so only a hand-edited value can get through, and BookingList then shows today.
- The 401 exits do not forget the day: **false**. Every way back in passes through Sign-in, whose `forgetAdminView()` clears the day, and the AdminBar comment only describes its own two exits.
- No test of modifier or new-tab clicks: **low**, rejected. The `ownClick` guard is a single line, and a test would need popup handling for little gain.
- No test of an already-signed-in visit to Sign-in: **low**, rejected. That behaviour is unchanged by this spec.
- The test reads the storage key: **low**, rejected. It follows the existing `STORE` pattern in `test_fr16_booking_list.py`, and it also checks `#date` and the URL.
- The SignIn header comment was outdated: **low**, fixed.
- No unit tests for the helpers: **low**, rejected. The frontend has no JS unit runner, and the e2e tests cover storage, the blocked fallback and the reset.
- CLAUDE.md steps (session log, open point for the phone check): **false** as a code finding. They are handled at the end of the session.

Verification: `tests/e2e/test_fr15_sign_in.py` + `tests/e2e/test_fr16_booking_list.py`, 43 passed; after the review fixes, fr15 + the blocked-storage test, 19 passed. `ruff check` / `ruff format --check` are clean.