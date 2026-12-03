---
title: 'Administrator session uses one history entry, so the Back swipe has no guest data to show'
type: 'bugfix'
created: '2026-12-03'
status: 'done'
baseline_commit: 'dcb4815ddb382d1ca9d724508ed439da798daaaf'
route: 'dispatch'
review_loop_iteration: 0
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Lisa checked [spec-admin-sign-out-back-preview.md](spec-admin-sign-out-back-preview.md) (commit `371ee423`) in Chrome on a Samsung A57 on 2026-12-03. The back button after Sign out stays on Sign-in. The back **swipe** still shows the Booking list with guest data (30.11.2026 10:00: Reference, the name and part of the email), and swipes 2 and 3 show other dates, in history order. Chrome on Android shows a stored screenshot of each history entry while swiping. Every day change and every Booking list ↔ Outbox move adds an entry, and neither `no-store` nor a new document on Sign out removes the earlier entries.

**Approach:** The whole Administrator session uses one history entry. Sign-in → Booking list, every day change, and Booking list ↔ Outbox replace the current entry instead of adding one. Sign out already replaces it with Sign-in. After Sign out, no Administrator entry with guest data is left to swipe back to. Back from Sign-in goes to the page before Sign-in.

**Decisions (Lisa, 2026-12-03):**
- One history entry for the whole Administrator session. Accepted cost: Back no longer moves between days, or between Booking list and Outbox.
- The previous spec's next step (full page loads between Booking list and Outbox) is dropped.
- A manual check in Chrome on the A57 decides, as before.

## Boundaries & Constraints

**Always:**
- Keep everything from the previous spec: `no-store` on `/admin*` and Sign-in loaded as a new document on Sign out and on a 401.
- Links stay real links: keyboard, focus (FocusMover) and the address bar's `?date=` work as today.
- Guest pages keep adding history entries as today.

**Never:**
- No backend, API or Caddy change, no new dependency, no new copy.
- No change to how Sign-in, the Booking list or the Outbox look.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Sign in | Landing `/`, then Sign-in, then sign in | Booking list replaces Sign-in's entry; `history.length` unchanged | Wrong password: as today |
| Day changes | Next day, Previous day, a typed date, a calendar pick | Each replaces the entry; `history.length` unchanged; `?date=` in the address | — |
| Admin bar | Booking list → Outbox → Booking list | Each replaces the entry; `history.length` unchanged | — |
| Sign out, then Back | After the steps above, Sign out, then Back once | Back lands on `/` (the page before Sign-in); no guest name or Reference in the DOM at any moment | — |
| Guest pages | Landing → Book seats | Adds an entry, as today | — |

</frozen-after-approval>

## Code Map

- `frontend/components/SignIn.js:65`: `router.push(BOOKING_LIST_PATH)` after a successful sign-in → `router.replace`. Line 41 (already signed in) already uses `replace`.
- `frontend/components/BookingList.js:306-307`: "Previous day" and "Next day" are `TextLink`s, so a click pushes → make them replace. Lines 265 and 271 (typed date, calendar pick) already use `router.replace`; keep them.
- `frontend/components/TextLink.js`: add an optional `replace` prop passed to Next's `Link` (`replace` is a built-in `Link` prop). The default is unchanged, so guest pages keep pushing.
- `frontend/components/AdminBar.js:56`: the bar's `Link` gets `replace`. Update the header comment: the Administrator session keeps one history entry (the Back swipe shows stored screenshots of entries).
- `frontend/app/admin/page.js`: `redirect('/admin/bookings')` already replaces; no change.
- Keep `window.location.replace` in `AdminBar`, `AdminGuard`, `BookingList` and `Outbox`, and the Caddy `@admin` header.
- `tests/e2e/test_fr15_sign_in.py`:
  - `test_sign_in_and_out_with_the_keyboard_alone` (:49-91): Back after Sign out now leaves Sign-in. Start at `/`, open Sign-in by `page.goto`, and expect `/` after Back.
  - `test_back_after_sign_out_never_shows_guest_data` (:100): rewrite to the matrix. Start at `/`, open Sign-in, sign in, use the date field, Next day and Previous day to reach the Booking's date, then Outbox and Booking list. Assert `history.length` after each step, then Sign out and Back once to `/`. Keep `WATCH` and the leak checks. Never `page.goto` inside the session, because that adds an entry.
- Guest row: a new short test in `test_fr15_sign_in.py`: from `/`, click "Book seats", and assert that `history.length` grew by one.
- `.docs/planning-artifacts/ux-designs/ux-booking-platform-2026-11-05/EXPERIENCE.md:521` "After Sign out": Back goes to the page before Sign-in. Add that Administrator pages share one history entry, so Back does not move between days or between Booking list and Outbox.
- `ARCHITECTURE-SPINE.md`, AD-27 Headers bullet: the sentence on Sign-in as a new document. Add that every navigation inside the Administrator pages replaces the history entry.

## Tasks & Acceptance

**Execution:**
- [x] `tests/e2e/test_fr15_sign_in.py` -- write the matrix rows as tests first, update the keyboard test's Back step, and watch them fail -- they prove the history shape
- [x] `frontend/components/TextLink.js` -- optional `replace` prop -- lets admin links replace without changing guest links
- [x] `frontend/components/SignIn.js`, `BookingList.js`, `AdminBar.js` -- replace instead of push, and update header comments -- one entry per session
- [x] `EXPERIENCE.md` ("After Sign out") and `ARCHITECTURE-SPINE.md` (AD-27) -- record the rule -- Back behaviour changes for Administrators

**Acceptance Criteria:**
- Given a signed-in Administrator who changed days and moved between Booking list and Outbox, when they sign out, then history holds no Administrator entry with guest data, and Back leaves for the page before Sign-in.
- Given the full suite, when it runs, then everything passes.

## Implementation Notes

## Spec Change Log

## Review Triage Log

| # | Source | Finding | Verdict | Route / evidence |
|---|--------|---------|---------|------------------|
| 1 | blind | Booking list -> Outbox -> Booking list lands on today, not the shown day | low | rejected: the bar link never carried `?date`; losing Back between Booking list and Outbox is the cost the intent accepted |
| 2 | blind, edge | EXPERIENCE.md claims no Administrator page is left in history, but a typed or bookmarked URL still adds one | medium | patch: sentence narrowed to pages with guest data and the known limit recorded; AD-27 says "in-app navigation" |
| 3 | blind | EXPERIENCE.md row wording "Back, button or swipe," is hard to read | low | patch: rewritten in the same edit as #2 |
| 4 | blind | AD-27 rule sits in the Headers bullet | false | the same bullet already holds the frontend Sign-out rule it extends; the Code Map places it there |
| 5 | blind | Spec bookkeeping (verification notes, Code Map line numbers) | — | rejected: fix edits this build's spec |
| 6 | blind | Keyboard test checks only the URL after Back | low | rejected: the matrix test checks DOM and leak on the same Back |
| 7 | blind | `SignIn.js` already-signed-in `router.replace` is untested for history | low | rejected: not changed by this diff |
| 8 | blind | `history.length` equality is weak proof | false | both tests also go Back once after Sign out and require `/`, which fails if any session entry remained |
| 9 | blind, edge | `strftime('%B')` depends on locale | false | nothing in tests or backend calls `setlocale`, so Python stays in the C locale; `test_fr16_booking_list.py` uses the same pattern |
| 10 | verification-gap | e2e layer, and so these tests, never runs in CI | medium | defer: pre-existing project choice (`ci.yml:2`, README) |
| 11 | verification-gap, edge | Guest test clicks `BookingChoice`, not a `TextLink`, so the `replace=false` default is not tested there | false | the matrix row is Landing -> Book seats, which the test covers; `test_fr05_book_and_pay.py:244-247` (Privacy notice `TextLink`, then Back to `#name`) fails if the default became replace |

## Design Notes

A URL the Administrator types or bookmarks during the session still adds an entry: that is the browser's own navigation, and no page code runs before it. This is a known limit. It is not in the matrix.

## Verification

**Commands:**
- `uv run pytest tests/e2e/test_fr15_sign_in.py tests/e2e/test_fr16_booking_list.py tests/e2e/test_fr17_outbox.py` -- expected: green
- `uv run pytest` -- expected: everything green
- `uv run ruff check .`, `uv run ruff format --check .` and `npm --prefix frontend run build` -- expected: clean

**Manual checks:**
- In Chrome on Lisa's A57 (LAN stack): open the landing page, then Sign-in, sign in, change days a few times, open Outbox, then sign out. Swipe back. Expected: the landing page, with no Booking list at any moment.
