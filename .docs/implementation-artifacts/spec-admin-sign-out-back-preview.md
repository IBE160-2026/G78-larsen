---
title: 'Sign out: Back never shows guest data from an Administrator page'
type: 'bugfix'
created: '2026-12-03'
status: 'ready-for-dev'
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
- [ ] `tests/e2e/test_stack_routing.py`, `tests/e2e/test_fr24_https.py`, `tests/e2e/test_fr15_sign_in.py`: write the matrix rows as tests first and watch them fail.
- [ ] `Caddyfile`: add `no-store` on `/admin` and `/admin/*`.
- [ ] `frontend/components/AdminBar.js`, `AdminGuard.js`, `BookingList.js`, `Outbox.js`: load Sign-in as a new document on Sign out and on a 401.
- [ ] `ARCHITECTURE-SPINE.md` (AD-27) and `EXPERIENCE.md` ("After Sign out"): record the rule.

**Acceptance Criteria:**
- Given a signed-in Administrator who visited Booking list and Outbox, when they sign out and go back, then Sign-in shows and no guest data is in the DOM.
- Given the full suite, when it runs, then everything passes.

## Implementation Notes

## Spec Change Log

## Review Triage Log

## Verification

**Commands:**
- `uv run pytest tests/e2e/test_fr15_sign_in.py tests/e2e/test_stack_routing.py tests/e2e/test_fr24_https.py`: expected green.
- `uv run pytest`: expected everything green.
- `uv run ruff check .`, `uv run ruff format --check .` and `npm --prefix frontend run build`: expected clean.

**Manual checks:**
- In Chrome on Lisa's phone (LAN stack): sign in, open Booking list, then Outbox, then Sign out. Swipe back, and also use the back button. Expected: no guest name or booking is visible at any moment.
