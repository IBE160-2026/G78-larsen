---
title: 'End the Administrator sign-in when it is idle or closed'
type: 'feature'
created: '2026-12-30'
status: 'done'
route: 'dispatch'
baseline_commit: '88772a36fb2944c926e33248d91b40256712626a'
review_loop_iteration: 0
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** An Administrator stays signed in for 8 hours after the last request, with guest names and emails on screen. Closing the tab does not end the sign-in, and a browser that restores its last windows can bring the cookie back.

**Approach:** The server ends the Administrator sign-in after 2 minutes without activity, or about 30 seconds after the last Administrator tab is closed. The open page warns 1 minute before the idle limit, then leaves for Sign-in.

**Decided by Lisa 2026-12-30:** the 2 minutes, the warning, and "closed" as the last Administrator tab closed or left.

## Boundaries & Constraints

**Always:**
- The server decides, on `app_now()`. The browser only reports activity and closing.
- Pointer, key, scroll and touch input on the page is activity, not only requests. While the warning shows, only its button or Escape counts.
- Activity in one Administrator tab keeps all of them signed in; closing one does not sign out the others.
- Reload, Booking list ↔ Outbox and day changes never sign out.
- Only Administrator requests extend an Administrator sign-in; Guest pages in the same browser do not.
- Anonymous sessions keep 24 h, sliding.
- Expiry goes to Sign-in by `window.location.replace` after `forgetAdminView()`, with no extra copy there.
- Warning copy: heading "You are about to be signed out", text "You are signed out after 2 minutes without activity.", button "Stay signed in". Never "session".

**Never:** No migration, `localStorage`, new cookie or `Max-Age`. No change to Guest pages or Manage grants.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Idle | 1 min without input | Warning dialog, focus on its button | N/A |
| Stay | Button or Escape | Dialog closes, focus returns, full 2 min again | 401: Sign-in; no answer: guard's Notice |
| Expired | 2 min without input | Sign-in; the API answers `401 not_signed_in` | No answer: Notice, guest data gone |
| Active reader | Input, no other request | Signed in past 2 min, no warning | Failed report retried at next input |
| Other tab active | This tab idle | No warning, or an open one closes | N/A |
| Tab closed | Last Administrator tab | 401 after 30 s; reopened sooner, still signed in | Lost report: idle limit applies |
| One of two closed | Other tab open | Other tab stays signed in | N/A |
| Device wakes | Shown again past the limit | Guest data hidden before the check, then Sign-in | No answer: Notice, then Sign-in by itself once the server answers 401 |

</frozen-after-approval>

## Code Map

- `src/booking_platform/db/sessions.py` -- `lifetime()` is the one lifetime source; `resolve_and_touch` slides on every request; `rotate` sets the sign-in's expiry.
- `src/booking_platform/services/sessions.py` -- `resolve`, `open_session`. `src/booking_platform/api/deps.py` -- `current_session`, `require_admin`.
- `src/booking_platform/api/admin.py` -- `router` depends on `require_admin`; `/me` is the guard's check.
- `frontend/components/AdminGuard.js` -- wraps Booking list and Outbox; re-checks on `pageshow`.
- `frontend/lib/api.js` -- the only `fetch` module (AD-17). `frontend/lib/copy.js` -- `ADMIN`.
- `tests/test_fr21_sessions.py`, `tests/test_fr15_sign_in.py` -- assert 8 h. `tests/test_fr20_access.py` -- `ADMIN_CALLS`. `tests/client.py` -- `admin_client`. `tests/e2e/test_fr15_sign_in.py` -- 401 patterns; one test fulfils `/me` with `{}`.

## Tasks & Acceptance

**Execution:**
- [x] `src/booking_platform/db/sessions.py`, `src/booking_platform/services/sessions.py` -- Administrator lifetime 2 minutes; extend an Administrator row only when the caller asks for it; read seconds left; `leave` sets `expires_at = least(expires_at, app_now() + 30 s)`.
- [x] `src/booking_platform/api/deps.py`, `src/booking_platform/api/admin.py` -- `require_admin` extends, `current_session` does not; a second router with a non-extending Administrator check holds `GET /api/admin/time-left` → `{seconds_left}` and `POST /api/admin/leave`; `/me` adds `seconds_left`.
- [x] `frontend/lib/api.js`, `frontend/lib/copy.js` -- `keepalive` option; warning copy.
- [x] `frontend/components/AdminIdle.js` (new), `frontend/components/AdminGuard.js`, the stylesheet -- idle timer, activity reports, native `<dialog>` warning, close report (see Design Notes).
- [x] `tests/test_fr21_sessions.py`, `tests/test_fr15_sign_in.py`, `tests/test_fr20_access.py` -- new lifetime, non-extending reads, leave, Guest requests; fix tests that move the clock while signed in.
- [x] `tests/e2e/test_admin_idle.py` (new) -- every matrix row, with Playwright's clock where time must pass; axe on the warning.
- [x] `ARCHITECTURE-SPINE.md` (AD-8), `EXPERIENCE.md`, `epics.md`, `epic-2-context.md` -- replace 8 h and "on the next action" with this rule.
- [x] `README.md` -- remove the "Administrator-økten avsluttes ikke når siden forlates" line under known limitations -- it is no longer true.

**Acceptance Criteria:**
- Given an Administrator booking as a Guest in the same browser, when the sign-in ends, then the booking continues through the existing `no_session` recovery.
- Given the warning, when used by keyboard and screen reader, then it is a named modal dialog and passes axe.

### Review Findings

Code review of `8da5b29` (2026-12-31), four layers. All five patches applied the same day; the four tests of the Notice fail when the logic they cover is removed.

- [x] [Review][Patch] The `online` test passes without the `online` listener (medium): Playwright's installed clock keeps running, so the 3 s interval signs the page out by itself [tests/e2e/test_admin_idle.py:242]
- [x] [Review][Patch] No test needs a second question (medium): polling that stops after one failed retry, or after one 200, passes every test, and the Notice would stay until a reload again [tests/e2e/test_admin_idle.py:252]
- [x] [Review][Patch] Asking when shown again, and not asking while hidden, has no test (medium) [frontend/components/AdminIdle.js:129]
- [x] [Review][Patch] The `useSignInRetry` comment is inaccurate (low): the Notice stays until a reload or until the sign-in ends, a hidden page does not ask, and only this hook's own question extends nothing (`useCloseReport` still sends `/me` when another tab closes) [frontend/components/AdminIdle.js:116]
- [x] [Review][Patch] The header comment is not rewrapped (low) [frontend/components/AdminGuard.js:8]
- [x] [Review][Defer] The guard's own `/me` has no time limit, so a request that hangs leaves a blank page, without the Notice or its retry (low) [frontend/components/AdminGuard.js:33] — deferred: pre-existing

Rejected:

- An `online` or "shown again" event is dropped while a question hangs: low. Real, but the page recovers by itself within about 13 s, guest data is hidden, and the fix adds state.
- The Notice stays, with no button, while the sign-in still has time left: low. Decided by Lisa (Spec Change Log); a reload gets the page back.
- `EXPERIENCE.md` promises Sign-in "once the network is back": false. The row is about a sign-in that has ended, so the server's answer is 401.
- The "Stay" and "Expired" matrix rows do not mention the retry: the fix is to edit this spec.
- The spec does not mention that a hidden page does not ask: the fix is to edit this spec.
- Retry after a failed first load or a failed "Stay signed in" is untested: low. Every path to the Notice sets the same status, which is the hook's only condition.
- Fixed 3 s interval without backoff: low. Decided by Lisa; one small request per visible tab, and none from hidden ones.
- The phone test was not repeated after the fix: false. PR #93 records it, on 2026-12-30, after `8da5b29`.

## Implementation Notes

## Spec Change Log

- 2026-12-30, review (intent gap, resolved by Lisa): the Administrator sign-in and the Guest pages of one browser share a `sessions` row, so a Manage grant, a reloaded Confirmation, a Hold and the retry of a lost Pay answer end with the sign-in. Decision: accepted, as Sign out already works, and documented in `README.md`. "No change to Guest pages or Manage grants" means their code and rules. No code was reverted.

- 2026-12-30, manual test on Lisa's phone (renegotiated by Lisa): the phone woke past the limit before its network was back, so the Notice stayed until she reloaded. Decision: while the Notice shows, the page asks `time-left` again on `online`, when shown again and every 3 s, and goes to Sign-in on 401. An answer with time left changes nothing, so an unused page never extends the sign-in. The matrix row "Device wakes" is changed accordingly.

## Review Triage Log

| Finding | Verdict | Evidence | Route |
|---|---|---|---|
| VG1 hidden page shown again is untested | medium | No test passes the local deadline while the server has time left; deleting `conceal(false)` in `askTimeLeft` fails nothing. | patch |
| VG2 `/me` repeat after a reload is untested | medium | The reload test does not control the order of `leave` and `/me`; the late-leave test covers only the channel answer. | patch |
| VG3 401 on the list and Outbox: forgotten view choices untested | low | Both 401 tests assert only the URL, heading and new document. One assertion each. | patch |
| BH1 Guest retry key and Confirmation end with the sign-in | medium | `booking.create` compares `k_session`, and `confirmation` reads by `session_id`. The retry is refused (409), not charged twice. | intent_gap, resolved: accepted and documented |
| BH2 Holds and Manage grants end with the sign-in | medium | `manage_grants.session_id` and `manage_grant_valid` follow the session; README sends the reader from Outbox to a Manage link. | intent_gap, resolved: accepted and documented |
| BH3 no fallback for `BroadcastChannel`, `showModal` | false | Next 16 supports Safari 16.4+, Chrome 111+ and Firefox 111+; all have both. The README's older browsers lack only the Navigation API. | reject |
| BH4 stale `time-left` answer over a newer extension | low | `inputs === before` holds when `/me` for earlier input is in flight, so the warning opens over an active user for up to 10 s. | patch |
| BH5 clock set backwards disables hiding | low | Real, but needs a manual clock change while a page is idle; the server has ended the sign-in anyway. The fix adds a branch. | reject |
| BH6 throttled timer in a hidden tab | false | Chrome's once-a-minute throttling needs a timer chain of 5; this is a single `setTimeout` from an event, delayed about 1 s. | reject |
| BH7 closing a tab extends an idle one | low | Prescribed by Design Notes (`/me` as the answer); closing a tab is a person's act. An open warning closes at the next question, within 10 s. | reject |
| BH8 warning invisible in a background tab | low | Signing out someone who works elsewhere is the intent; a title change is new copy nobody asked for. | reject |
| BH9 blank page for up to 10 s at the limit | low | Only without an answer from the server; hiding before the check is required by the matrix. | reject |
| BH10 guest data may flash back at the limit | low | Shown only while the server says the sign-in is valid, and the warning opens over it at once. | reject |
| BH11 `scroll` without a person | false | The lists have no live updates, and input is ignored while the warning shows; no unattended scroll was found. Scroll is activity by the frozen block. | reject |
| BH12 README documents nothing in place of the removed limit; test count is old | medium | Confirmed at the session bullet and the test section. | patch |
| BH13 privacy notice says 24 hours | low | True for Guests; it was already untrue for an Administrator's browser (8 h). Guest pages are excluded by the frozen block. | reject |
| BH14 hidden and shown again untested | medium | Same as VG1. | patch (with VG1) |
| BH15 back/forward cache untested | low | Playwright starts Chromium with that cache disabled, and Administrator pages are not kept in it; a test cannot reach it. | reject |
| BH16 `time-left` still writes | low | A no-op UPDATE every 10 s per warned tab; negligible, and the fix adds a second query path. | reject |
| BH17 limits in several places | low | The API and e2e tests pin 2 minutes, 30 s and the copy, so drift fails a test. | reject |
| EC1 Manage link from Outbox ends early | medium | Same as BH2. | intent_gap, resolved: accepted and documented |
| EC2 Confirmation reload 404 | medium | Same as BH1. | intent_gap, resolved: accepted and documented |
| EC3 retry of Pay gets 409 | medium | Same as BH1. | intent_gap, resolved: accepted and documented |
| EC4 rows from before the change keep up to 8 h | low | Once, at the upgrade, for a sign-in nobody uses again; the first Administrator request cuts it to 2 minutes. | reject |
| EC5 `BroadcastChannel` missing | false | Same as BH3. | reject |
| EC6 clock set back stops reports | low | Same cause as BH5. | reject |
| EC7 clock set back while idle | low | Same as BH5. | reject |
| EC8 warning opens while a report is in flight | low | Same as BH4. | patch (with BH4) |
| EC9 both answers to a closed tab fail | low | Needs an outage of over 2 s just after `leave` arrived; the warning-time question then gets 401 within a minute. | reject |
| EC10 focus lost when page and warning appear together | low | The warning effect runs before the effect that restores focus, so the dialog records `body`. Swapping the two effects fixes it. | patch |

## Design Notes

- Activity: at most one `GET /me` per 10 s, the first at once and a trailing one for later input, so the server's limit is never earlier than 2 minutes after the last input.
- At the local warning time, read `time-left` first: another tab may have been active. Repeat it every 10 s while the warning shows.
- Close: on `pagehide`, send `leave` with `keepalive`, then post on a `BroadcastChannel`; other Administrator tabs answer with `/me` at once and again 2 s later, in case `leave` arrives late. A new page also repeats `/me` once after 2 s. Close the channel on `pagehide`, reopen it on `pageshow` (back/forward cache).
- Accepted: a tab the browser has frozen cannot answer, so closing another tab may sign it out.

## Verification

**Commands:**
- `uv run ruff check . && uv run ruff format --check .` -- clean
- `uv run pytest --ignore=tests/e2e` -- all pass
- `uv run pytest tests/e2e` -- all pass (Docker)
