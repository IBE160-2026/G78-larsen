---
title: 'Sign out: Back never shows guest data from an Administrator page'
type: 'bugfix'
created: '2026-12-03'
status: 'done'
baseline_commit: '9e2b507bccb90f58e433e21c7456979e02b47e22'
route: 'dispatch'
review_loop_iteration: 0
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Lisa tested on a Samsung A57 on 2026-12-03. After Sign out, a swipe back shows guest names and bookings from an Administrator page for a moment, every time, before Sign-in appears. On a shared phone, the next person can read them. The live page cannot be the source: `AdminGuard` renders nothing until `GET /api/admin/me` answers, and that answers 401 after Sign out. The likely source is the browser's own copy of earlier Administrator pages: a screenshot preview for the back gesture, or the back/forward cache. This is not verified.

**Approach:** Make Administrator pages a kind the browser must not keep, and end the signed-in document on Sign out.
- Caddy sends `Cache-Control: no-store` on Administrator pages.
- Sign out, and every redirect to Sign-in on a 401, load Sign-in as a new document.
- A manual phone check on Lisa's browser decides whether this is enough.

**Decisions (Lisa, 2026-12-03):**
- **Browser:** the manual check runs in Chrome on Android (Samsung A57), the browser Lisa used.
- **If Chrome still shows guest data after this change:** go further. Make the Administrator bar's Booking list ↔ Outbox links full page loads, so that every Administrator view is its own `no-store` document. If that is still not enough, a new plan is needed.

## Boundaries & Constraints

**Always:**
- Only Caddy sets cache headers (AD-27). Every other page and asset keeps today's headers.
- Back after Sign out still ends at Sign-in (EXPERIENCE.md: "After Sign out").
- Sign-in itself is unchanged: its look, copy and focus, and the failed-sign-out Notice.
- The server still checks the role on every request (AD-10).

**Never:**
- No backend or API change, no new dependency, no new copy.
- No change to guest pages or Manage.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Admin page headers | GET `/admin`, `/admin/bookings`, `/admin/outbox`, `/admin/sign-in` | `Cache-Control: no-store` | — |
| Other pages | GET `/`, `/book-seats`, `/terms`, an asset | No `Cache-Control`, as today | — |
| Sign out | Signed in on Booking list → Outbox → Sign out | Sign-in loads as a new document; the old token gets 401 | Sign-out failure: Notice, page kept, as today |
| Back after Sign out | Sign out, then Back once and twice | Sign-in each time; no guest name or Reference is ever in the DOM | — |
| 401 on a page | Session expired while on Booking list or Outbox | Sign-in loads as a new document | — |

</frozen-after-approval>

## Code Map

- `Caddyfile`: add a matcher for `/admin` and `/admin/*` with `header Cache-Control no-store`. The existing `header_down -Cache-Control` in the frontend `reverse_proxy` stays, so only Caddy sets the header. `@manage` is the pattern to copy.
- `frontend/components/AdminBar.js:29-43` `signOut`: replace both `router.replace(SIGN_IN_PATH)` calls with `window.location.replace(SIGN_IN_PATH)`, and update the header comment at :7-9.
- `frontend/components/AdminGuard.js:28`, `BookingList.js:245`, `Outbox.js:35`: the 401 redirect does the same. Keep `SIGN_IN_PATH` as the one constant. Keep `AdminGuard`'s `pageshow` re-check.
- `tests/e2e/test_stack_routing.py:85-101` and `tests/e2e/test_fr24_https.py:155-173`: header expectations. `/admin*` now carries `no-store`; everything else is unchanged.
- `tests/e2e/test_fr15_sign_in.py:26-69`: the sign-in/out flow and Back. Extend it with Outbox, then Back twice, and assert that no guest name or Reference from the Booking list is in the DOM after each Back.
- `.docs/planning-artifacts/architecture/architecture-booking-platform-2026-11-03/ARCHITECTURE-SPINE.md`, AD-27 (proxy headers): record `no-store` on `/admin*`.
- `.docs/planning-artifacts/ux-designs/ux-booking-platform-2026-11-05/EXPERIENCE.md:521` "After Sign out": add that the browser keeps no copy of Administrator pages.

## Tasks & Acceptance

**Execution:**
- [x] `tests/e2e/test_stack_routing.py`, `tests/e2e/test_fr24_https.py`, `tests/e2e/test_fr15_sign_in.py`: write the matrix rows as tests first and watch them fail.
- [x] `Caddyfile`: add `no-store` on `/admin` and `/admin/*`.
- [x] `frontend/components/AdminBar.js`, `AdminGuard.js`, `BookingList.js`, `Outbox.js`: load Sign-in as a new document on Sign out and on a 401.
- [x] `ARCHITECTURE-SPINE.md` (AD-27) and `EXPERIENCE.md` ("After Sign out"): record the rule.

**Acceptance Criteria:**
- Given a signed-in Administrator who visited Booking list and Outbox, when they sign out and go back, then Sign-in shows and no guest data is in the DOM.
- Given the full suite, when it runs, then everything passes.

## Implementation Notes

- `test_fr15_sign_in.py`: the Booking list → Outbox → Sign out → Back twice flow is a new test next to the keyboard
  test (it needs a guest Booking and a click on the Outbox link, which the keyboard-only test does not have). A
  `MutationObserver` init script records in `sessionStorage` any guest name or Reference that enters the DOM of any
  document of the tab after Sign out, so a momentary leak is caught, not only the final state. A window marker set
  before Sign out proves that Sign-in is a new document.
- Two more tests cover the 401 row: the session rows are deleted, then "Next day" (Booking list's own read) or the
  Outbox link (with `/api/admin/me` routed to 200 so the Outbox's own read is the one that gets 401).
- Headless Chromium does not reproduce the phone's back-gesture preview: before the change, the DOM-leak assertion
  already passed and only the new-document marker and the header tests failed. The manual check on the A57 decides.
- `useRouter` is gone from `AdminBar`, `AdminGuard` and `Outbox`; `BookingList` keeps it for day changes.

## Spec Change Log

## Review Triage Log

| # | Source | Finding | Verdict | Route | Evidence |
|---|--------|---------|---------|-------|----------|
| 1 | verification-gap, blind | `AdminGuard`'s 401 → new document has no marker test (the Outbox test stubs `/api/admin/me` to 200; "Next day" does not remount the guard) | medium | patch | Pre-verified gap; reverting `AdminGuard.js:27` to `router.replace` fails no test. |
| 2 | verification-gap, blind | `AdminBar` Sign out's 401 branch has no test | medium | patch | Pre-verified gap; only the success path and a mocked 500 are tested. |
| 3 | verification-gap | CI runs no e2e, so green CI says nothing about this fix; the phone preview cannot be reproduced headless | medium | defer | `ci.yml` runs `--ignore=tests/e2e` by documented project policy (pre-existing); the A57 check decides. |
| 4 | verification-gap (other) | "Back once and twice" may hide that the guard's redirect, not history, does the work | low | reject | Fix would edit this spec's Implementation Notes; the AC is met either way. |
| 5 | blind | A57 manual result is recorded nowhere while tasks are ticked | low | reject | Fix edits this build's spec; the manual check is presented to Lisa in step 5. |
| 6 | blind | `WATCH` only reacts to mutations, so a page restored whole from bfcache with guest data is never scanned | medium | patch | Init scripts do not rerun on a bfcache restore; the guard's `pageshow` replace runs before `page.content()`, so the test would pass with guest data shown. |
| 7 | blind | Comments say `no-store` means the browser keeps no copy; recent Chrome may bfcache `no-store` pages unless cookies change, so the claim overstates | low | patch | Caddyfile and `AdminBar.js` comments state it as a guarantee; the `pageshow` re-check is the backstop. Direct comment correction. |
| 8 | blind | ARCHITECTURE-SPINE records only the Caddy half; the "Sign-in as a new document" rule is in no AD | low | patch | Approach names both halves; a later `router.replace` would contradict no recorded rule. One-sentence addition. |
| 9 | blind | EXPERIENCE.md rows "Sign-in expires during work" and "Anonymous at an Administrator address" don't say "new page" | false | reject | Those rows say "Sent to Sign-in", which stays true; nothing contradicts. |
| 10 | blind | Test books a guest Booking with magic `free_windows(...)[2]` and `DELETE FROM sessions` deletes all sessions | false | reject | `free_windows` returns a date with no Bookings on every call (`tests/e2e/guest.py:14`); indexing and `DELETE FROM sessions` are existing patterns (`test_fr15_sign_in.py:188`, many `free_windows(...)[n]`). |
| 11 | blind | `/api/admin/me` stub body `{}` is unrealistic | false | reject | `AdminGuard.js:21-22` ignores the body; only the status matters. |
| 12 | blind | RSC requests (`/admin/...?_rsc=`) not asserted `no-store` | low | reject | The `@admin` path matcher ignores the query, so they match today; extra test adds surface for an unlikely regression. |
| 13 | blind | Spec bookkeeping incomplete; MARK relies on Sign-in's client navigation | false | reject | Fix edits the spec; MARK is set after Sign-in lands on the Booking list, so it marks the signed-in document whichever way Sign-in navigates. |
| 14 | edge-case | `go_back` may be interrupted by the guard's `location.replace` → flaky | maybe-false | defer | Passed in two full runs; would need repeated runs to show flakiness. If real: medium. |
| 15 | edge-case | Watcher misses guest data in attributes/input values | false | reject | `BookingList.js` puts no guest name or Reference in attributes (aria-labels are table/session labels; the only `value` is the date field). |

## Verification

**Commands:**
- `uv run pytest tests/e2e/test_fr15_sign_in.py tests/e2e/test_stack_routing.py tests/e2e/test_fr24_https.py`: expected green.
- `uv run pytest`: expected everything green.
- `uv run ruff check .`, `uv run ruff format --check .` and `npm --prefix frontend run build`: expected clean.

**Manual checks:**
- In Chrome on Lisa's phone (LAN stack): sign in, open Booking list, then Outbox, then Sign out. Swipe back, and also use the back button. Expected: no guest name or booking is visible at any moment.
