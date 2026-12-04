---
title: 'Booking list: a "Today" link in the date bar'
type: 'feature'
created: '2026-12-04'
status: 'done'
route: 'dispatch'
baseline_commit: '49d93cf0469ff1652306de8d59f588616d5debd0'
review_loop_iteration: 1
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
- Always fresh (review loop 1): activating Today asks the API for its today again and loads that list, also when today is already shown. A page left open past the Venue's midnight therefore opens the new today, not the day before.

## Boundaries & Constraints

**Always:** The link targets the API's `today` (the Booking list response already carries `today`); the browser clock is never read (AD-4, AD-16). It replaces the history entry like the other day links (AD-27, `history.length` never grows). It is a real link (keyboard, focus ring, Text link style). Nothing overflows the page at 320 px or 200 % zoom (FR-51).

**Never:** No change to the Administrator bar's "Booking list" link (B2 stays). No new API field or endpoint. No `localStorage`/cookie.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Other day | `?date=` a day other than today | "Today" opens `?date=<today>`; list, field and last day (B2) show today | N/A |
| On today | `?date=<today>` shown | "Today" reads the API again and shows today's list anew; address and `history.length` unchanged | N/A |
| Past midnight | last answer's `today` is now yesterday | "Today" opens the API's new today, not the remembered one | N/A |
| First load | list not yet answered | link not rendered until `today` is known (no guessed date) | N/A |
| Load failed | API error | link only if a `today` was known from an earlier answer | Notice as today |

</frozen-after-approval>

## Code Map

- `frontend/components/BookingList.js` -- `BookingList()`: the `[asked]` effect reads `/api/admin/bookings?date=…` (or without `?date` for the API's today), writes the last day (B2) and the field; `.date-bar-links` holds Previous day / Next day as `<TextLink href={dayHref(...)} replace>`. Keep the last known `today` in a ref like `lastCount` (only for rendering the link and its `href`). `dayHref`, `BOOKINGS_PATH`, `api`, `ApiError`, `SIGN_IN_PATH`, `writeLastDay` are already imported. Update the header comment.
- `frontend/components/TextLink.js` -- wraps `next/link`; `onClick` runs before navigation, so `e.preventDefault()` in it stops Next's navigation. A same-URL `next/link` click does not re-run the `[asked]` effect (why "On today" needs its own read). Do not change.
- `frontend/lib/copy.js` -- `BOOKING_LIST` (~408): add `today: 'Today'`.
- `frontend/app/styles.css` -- `.date-bar` comment (~1675) and `.show-cancelled` comment (~1781) name "Previous day and Next day": add Today. `.date-bar-links` (~1774) needs no rule if the 320 px / 200 % tests pass.
- `src/booking_platform/services/booking_list.py` -- `day()` already returns `today` and `date`; do not change.
- `tests/e2e/test_fr16_booking_list.py` -- helpers `today()`, `wait_for_day()` (URL + `#date`), `open_day()`, `group()`, `a11y.tab_to/press/zoomed/no_horizontal_scroll`.
- `tests/e2e/test_fr15_sign_in.py` -- `history.length` matrix test (~174): add the Today step.

## Tasks & Acceptance

**Execution:**
- [x] `frontend/lib/copy.js` -- add `BOOKING_LIST.today`.
- [x] `frontend/components/BookingList.js` -- render Today last in `.date-bar-links` as `<TextLink href={dayHref(lastToday)} replace onClick=…>` once a today is known. On a plain activation (no modifier key, primary button; Enter counts) `preventDefault`, then read `/api/admin/bookings` without `?date` through the same path as the effect (list shows loading, then the answer; 401 → Sign-in; failure → the Notice, address unchanged, link kept). On the answer: show it, write last day and field, and if its `date` differs from the address `router.replace(dayHref(date))` without a second read of that day (e.g. a ref the `[asked]` effect checks). A modifier click keeps the browser default. Header comment.
- [x] `frontend/app/styles.css` -- the two comments; a wrap rule only if the layout test needs it.
- [x] `tests/e2e/test_fr16_booking_list.py` -- (a) Other day with the keyboard: URL, field, a today element present (a Session group or "No sessions on this day", not only another day's name absent), `history.length`, last day, then Outbox → Booking list shows today, order Previous day, Next day, Today, axe. (b) On today: Today triggers a new `/api/admin/bookings` read (`page.expect_request`), list shown, URL and `history.length` unchanged. (c) Past midnight: `page.route` rewrites the first answer's `today` to yesterday; Today's read without `?date` lands on the real today. (d) First load / Load failed: hold the first read and wait on the request itself (no fixed timeout) — no Today; after a 500 the link stays; failed first read — no Today. (e) Layout at 320 px and 200 % zoom: all three links inside the view, no horizontal scroll.
- [x] `tests/e2e/test_fr15_sign_in.py` -- matrix step: Next day, then Today; `history.length` unchanged; take today from the Today link's `href` or the admin answer.

**Acceptance Criteria:**
- Given the Administrator on another day, when they activate "Today" with the keyboard, then today's list shows and `history.length` is unchanged.
- Given Today was used, when they go to Outbox and back through the bar's "Booking list", then today shows (B2's last day is today).

## Spec Change Log

- Loop 1 (2026-12-04). Trigger: review findings 1 and 2 (intent_gap) — Today kept the remembered `today` past midnight, and on `?date=<today>` a same-URL `next/link` click reloaded nothing although the intent says it reloads today. Lisa chose "always fresh"; recorded as a decision, matrix rows On today and Past midnight added. Amended: Code Map (TextLink, effect), Tasks (fresh read on activation, tests b–c). Known-bad state avoided: a Today link whose `href` is the only source of today, which goes stale and is a no-op on today. KEEP: `BOOKING_LIST.today` copy; `lastToday` ref beside `lastCount` for rendering; link last in the row with `replace`; no CSS rule needed (fits at 320 px / 200 %); the tests for other day (keyboard, Outbox round trip, axe), first load, failed read and layout, with review patches 4–7 applied (assert today's list is present; `.show-cancelled` comment; wait on the held request instead of 300 ms; check all three links at zoom). Previous implementation saved outside the repo as a reference patch.

## Implementation Notes

- Loop 1: `BookingList` reads through one `read(day, then)` with a sequence ref (`reads`), so only the latest read's answer is shown (replaces the effect's `live` flag; the effect's cleanup bumps it). Today's `onClick` (`goToday`) prevents Next's navigation on a plain activation, reads without `?date`, and only if the answer's `date` differs from `asked` sets `answered` and `router.replace`s; the `[asked]` effect skips its read when `asked === answered`. On `/admin/bookings` without `?date` the answer's day differs from `asked` (null), so the address becomes `?date=<today>` in the same entry.
- No CSS rule: the three links fit at 320 px and 200 % zoom (test e).

## Review Triage Log

| # | Source | Finding | Verdict | Evidence | Route |
|---|--------|---------|---------|----------|-------|
| 1 | edge-case | Page open past the Venue's midnight: Today still opens the previous day, since `lastToday` holds the earlier answer's `today` | medium | `BookingList.js` sets `lastToday` only from an answer; with no new answer the href stays on the old date. The intent says "opens the API's today" but fixes no freshness rule | intent_gap |
| 2 | edge-case + blind | On `?date=<today>` clicking Today does nothing (intent: "then it just reloads today"); a failed or stale list is not reloaded | medium | `TextLink` is `next/link`; same URL → same `searchParams` → the `[asked]` effect does not run, so nothing reloads | intent_gap |
| 3 | edge-case | On `/admin/bookings` without `?date`, Today blanks and reloads the same day | false | `asked` goes null → today and the list reloads; that is the intent's "reloads today", not a defect | rejected |
| 4 | blind + edge-case | Main Today test checks the list only by Ingrid Berg's absence | low | `wait_for_day` checks URL and `#date` (field claim false), but nothing asserts today's list rendered | patch |
| 5 | blind | `.show-cancelled` comment still says "under Previous day and Next day" | low | `styles.css` ~1780 | patch |
| 6 | blind | Held-request test asserts `held` after a fixed 300 ms wait | low | `wait_for_timeout(300)` then `assert held`; a slow runner can fail falsely | patch |
| 7 | blind | 200 % zoom check covers only the Today link | low | Previous/Next day boxes unchecked at zoom; one-loop fix | patch |
| 8 | blind | `.date-bar-links` has no `flex-wrap`; styles task ticked with no CSS change | false | The task was conditional; the 320 px and 200 % tests pass with no overflow | rejected |
| 9 | blind | Failed-read check thin; 500 route not unrouted before the last `goto` | false | The last `goto` relies on the 500 route on purpose (failed first read) | rejected |
| 10 | blind | Sign-in test reads `today` from `/api/windows`, not the admin answer | false | Verification-gap layer traced both to the same service `today` | rejected |
| 11 | blind | Session log missing from the diff | false | Logged at the end of the workflow, before the PR | rejected |
| 12 | verification-gap | Today behaviour only covered by e2e, which CI does not run | medium | `ci.yml` runs `pytest --ignore=tests/e2e`; repo-wide decision | defer |
| 13 | run (orchestrator) | `test_sign_in_and_out_with_the_keyboard_alone` failed once in the full run, passed 3/3 alone and 18/18 in its module | maybe-false | Untouched by this diff; needs repeated full runs to settle flakiness | defer |
| 14 | edge-case | The `[asked]` effect's skip path (`asked === done`) returns no cleanup, so a Today read still in flight when the page is left is not made stale | low | `BookingList.js` effect: the early `return;` skips `reads.current += 1`; the late answer then runs `writeLastDay` and Today's `then` (`router.replace`) after unmount. Direct fix: return the same cleanup on both paths | patch |
| 15 | edge-case | Today on bare `/admin/bookings` turns the address into `?date=<today>`, contrary to the comment | false | The header comment says the address is replaced "only if the answer's day differs from it"; a bare address differs, and the matrix row On today covers `?date=<today>` only. Same reading as row 3 | rejected |
| 16 | verification-gap | "No second read of that day" after Today is unasserted | low | Pre-verified: no test counts `?date=<today>` requests after Today; dropping `answered` would pass every test | patch |
| 17 | verification-gap + blind | The `reads` sequence guard has no race test (a late Today answer after a day change) | medium | Pre-verified: no test changes the day while a read is held; removing the guard or the cleanup bump would let a late Today answer jump the list and address back to today undetected | patch |
| 18 | verification-gap + blind | A modifier or middle click on Today is untested; its new tab opens the last known `today`, which can be stale past midnight | low | Pre-verified gap; the spec's task keeps the browser default on a modifier click, and a fresh href would need a read before the click | defer |
| 19 | verification-gap | Test (d) "Today failing too" cannot tell a new Notice from the earlier one | low | The Notice from the failed Next-day read is on screen before the click; `.notice.wait_for()` may match it before React re-renders. Direct fix: wait on Today's response before the Notice | patch |
| 20 | verification-gap + blind | No test starts on bare `/admin/bookings` (where Sign-in lands) and activates Today | low | `SignIn.js` `router.replace(BOOKING_LIST_PATH)` lands without `?date`, so this is the everyday path, and test (b) always opens `?date=<now>` | patch |
| 21 | blind | `while not held` in test (d) has no deadline, so a broken route hangs the run | low | No pytest timeout configured in `pyproject.toml`; direct fix: a deadline and `assert held` | patch |
| 22 | blind | Pressing Today with an edited, uncommitted date field: the blur commit wins, or `setError(null)` hides a malformed date's Field error | low | Real (`onBlur={commit}` runs `router.replace` first, and the effect's cleanup discards Today's answer), but rare in use, and Next day has the same blur race today; a fix would add a branch | rejected |
| 23 | blind | No announcement after Today on today; focus after a keyboard Today is unchecked | false | The link stays mounted through loading (`lastToday` ref), so focus stays; Previous/Next day announce nothing either, and the intent asks for none | rejected |
| 24 | blind | The past-midnight test's `assert rewritten` depends on `open_day` waiting for the answer | false | `open_day` ends with `wait_for_load_state("networkidle")`, so the rewritten answer has arrived | rejected |
| 25 | blind | The spec change is missing from the reviewed patch | false | The spec is excluded from the review diff on purpose; it is committed on the same branch | rejected |
| 26 | blind | No CI coverage of the Today behaviour | medium | carried — row 12 | defer |

## Verification

**Commands:**
- `uv run pytest tests/e2e/test_fr16_booking_list.py tests/e2e/test_fr15_sign_in.py` -- expected: all pass
- `uv run ruff check . && uv run ruff format --check .` -- expected: clean

**Manual checks (if no CLI):**
- Phone (Samsung A57): the date bar row with Today fits on one line or wraps cleanly; Lisa checks.
