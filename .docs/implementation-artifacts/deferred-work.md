- source_spec: `.docs/implementation-artifacts/spec-1-1-capacity-slice-backend-structure.md`
  summary: Test the RequestGuard middleware's 500 fallback (JSON envelope, log by exception type only) for an exception no handler catches.
  evidence: No test reaches the `except Exception` branch in `app.py`; it needs a test-only fault seam that does not exist yet (verification-gap VG4).
  status: not done before delivery (F9 triage 2026-12-09): a known internal test or design gap with no effect on what the examiner runs; kept here, not in the README.
- source_spec: `.docs/implementation-artifacts/spec-1-1-capacity-slice-backend-structure.md`
  summary: Test migration 0002 on a legacy database that holds Windows and text-session Holds, and two migrate() runs at once.
  evidence: `test_a_legacy_database_counts_as_having_0001` uses an empty database and runners are always sequential; revisit when a migration must touch real data (verification-gap VG5).
  status: not done before delivery (F9 triage 2026-12-09): a known internal test or design gap with no effect on what the examiner runs; kept here, not in the README.
- source_spec: `.docs/implementation-artifacts/spec-1-2-compose-stack-terms-privacy.md`
  summary: Render the error boundary (`app/error.js`, `app/global-error.js`, TryAgain) in an e2e test and assert the "please try again" Notice, its title and that Next's default error page never shows.
  evidence: No route can fail on purpose in Story 1.2; Story 1.3's first `server-api.js` page (or a test switch) gives a reachable failure (verification-gap VG3).
  status: not done before delivery (F9 triage 2026-12-09): a known internal test or design gap with no effect on what the examiner runs; kept here, not in the README.
- source_spec: `.docs/implementation-artifacts/spec-1-2-compose-stack-terms-privacy.md`
  summary: Make FocusMover also react to hash-only and query-only client navigation (fragment target, else h1).
  evidence: Its effect depends on `pathname` only; the first same-page fragment link (Landing's "Before you come", Story 1.3) would move no focus (edge-case EC2).
  status: not done before delivery (F9 triage 2026-12-09): a known internal test or design gap with no effect on what the examiner runs; kept here, not in the README.
- source_spec: `.docs/implementation-artifacts/spec-1-2-compose-stack-terms-privacy.md`
  summary: Decide in the architecture whether Caddy should also send `X-Content-Type-Options: nosniff`, a frame guard and a `Content-Security-Policy` (`default-src 'self'`).
  evidence: AD-27 enumerates the header set and has none of these; a CSP would let the browser enforce FR-21's same-origin rule (blind-hunter BH1).
  status: documented 2026-12-09 in README "Kjente begrensninger" ("Ingen CSP fra Caddy"); not built before delivery.
- source_spec: `.docs/implementation-artifacts/spec-1-2-compose-stack-terms-privacy.md`
  summary: Pin Landing's page title "Saunalöyly" and the "Error: " title prefix in e2e tests when Landing (Story 1.3) and the first form with an Error summary arrive.
  evidence: Neither has a test today; the stub is temporary and no page renders `[data-error-summary]` yet (verification-gap VG5, VG other 1).
  status: not done before delivery (F9 triage 2026-12-09): a known internal test or design gap with no effect on what the examiner runs; kept here, not in the README.
- source_spec: `.docs/implementation-artifacts/spec-1-3-landing-page-venue.md`
  summary: Decide whether the seed may insert a seeded Sauna again after the store deleted it, before Sauna administration is built.
  evidence: `seed_sauna` inserts any absent seeded id at every start (literal AD-18), and `test_fresh_start_restart_and_a_value_the_store_owns` pins it; an Administrator could never retire a seeded Sauna (blind-hunter, edge-case, verification-gap).
  status: not done before delivery (F9 triage 2026-12-09): a known internal test or design gap with no effect on what the examiner runs; kept here, not in the README.
- source_spec: `.docs/implementation-artifacts/spec-1-3-landing-page-venue.md`
  summary: Test `frontend/lib/venue-format.js` for a price with øre (25050, 25005), whole hours (120) and minutes only (45) when an Administrator story lets price and Session length change.
  evidence: Only 25000 and 90 are checked end to end, and the frontend has no unit-test runner (verification-gap VG2).
  status: not done before delivery (F9 triage 2026-12-09): a known internal test or design gap with no effect on what the examiner runs; kept here, not in the README.
- source_spec: `.docs/implementation-artifacts/spec-1-4-book-seats-date-seats-session.md`
  summary: Add a test that `seed.apply()` checks the schedule's daylight-saving rule against the store's `settings.venue_tz`, not the Europe/Oslo default.
  evidence: Every schedule test uses the default zone, so reverting `apply` to `load(directory)` passes the suite; it matters once an Administrator can change `venue_tz`.
  status: not done before delivery (F9 triage 2026-12-09): a known internal test or design gap with no effect on what the examiner runs; kept here, not in the README.
- source_spec: `.docs/implementation-artifacts/spec-1-5-pay-and-confirmation.md`
  summary: Test the sample-Booking seed's skip paths (an entry with no Window at its time, and one the store refuses) so startup continues and logs one "sample booking N skipped" line.
  evidence: `services/seed.py:apply_bookings` handles both, but the shipped seed always matches the shipped schedule, so no test reaches them; it matters once the schedule or seed is Administrator-editable.
  status: not done before delivery (F9 triage 2026-12-09): a known internal test or design gap with no effect on what the examiner runs; kept here, not in the README.
- source_spec: `.docs/implementation-artifacts/spec-1-5-pay-and-confirmation.md`
  summary: E2e-test Review's refusal path (Notice shown, Pay re-enabled, the draft key unchanged; after 401 a new session and a successful retry).
  evidence: `frontend/components/Review.js` `pay()` catch branch has no test; Story 1.6 replaces the refusal Notices, so the test belongs there (a Playwright `page.route` stub returning 409 suffices).
  status: done (Story 1.6, `tests/e2e/test_fr11_refusals.py`: every refusal state on Review against the real stack, including `401 no_session` with a successful retry under the same key).
- source_spec: `.docs/implementation-artifacts/spec-1-6-refusals-charged-nothing.md`
  summary: E2e-test Review's fallback to the listing's `nearest` (other dates) when the refused session's date has no other session with room, and that choosing one reloads Review for that date.
  evidence: Unverified (maybe-false, medium if true): every refusal in `tests/e2e/test_fr11_refusals.py` uses a date with eight empty Windows, so the fallback branch in `Review.js` `nearestSessions` never runs; settle by filling the date's other seven Windows in the seats-taken test.
  status: not done before delivery (F9 triage 2026-12-09): a known internal test or design gap with no effect on what the examiner runs; kept here, not in the README.
- source_spec: `.docs/implementation-artifacts/spec-2-1-admin-sign-in-out.md`
  summary: Bound the cost of sign-in: the Argon2id verify (64 MiB, t=3) runs inside the `db.run` transaction while holding the throttle row lock and a pool connection, so a burst of sign-ins can starve the pool.
  evidence: `services/auth.py` `sign_in` `work`; prescribed by the Story 2.1 intent (AD-11). Options: a verify semaphore, or verify outside the transaction with a re-check of the lock.
  status: documented 2026-12-09 in README "Kjente begrensninger" ("Mange innlogginger samtidig"); not built before delivery.
- source_spec: `.docs/implementation-artifacts/spec-2-1-admin-sign-in-out.md`
  summary: E2e-test that an Administrator page restored from the back/forward cache after sign-out re-checks `GET /api/admin/me` (`AdminGuard` `pageshow`) and goes to Sign-in.
  evidence: The current Back step returns to the first Sign-in entry (sign-out uses `router.replace`), so no Administrator page is restored and the `pageshow` listener never runs in a test.
  status: not done before delivery (F9 triage 2026-12-09): a known internal test or design gap with no effect on what the examiner runs; kept here, not in the README.
- source_spec: none
  summary: Update mockups/key-booking-list.html to the denser Booking list style in DESIGN.md (commit 1541485) and fix DESIGN.md front matter, which still lists heading-md for the session group.
  evidence: Split from the Story 2.3 Outbox intent (2026-11-21); independently shippable design-doc work, not part of the Outbox.
  status: not done before delivery (F9 triage 2026-12-09): a known internal test or design gap with no effect on what the examiner runs; kept here, not in the README.
- source_spec: none
  summary: Story 2.4 part B — rewrite the README in the order the story lists (tools, compose, dev, tests, test login and sample Bookings, Outbox, create-admin and switches, folders), add the security and "Not delivered" sections, run the fresh-clone check, add `tests/manual/core-accessibility.md` with Lisa's manual passes (keyboard, 200 % zoom, tab order, NVDA), and record "Core done" in the session log.
  evidence: Split from the Story 2.4 intent (2026-11-21, Lisa chose "A first"); independently shippable docs and manual work that needs Lisa at the laptop; Story 2.4 stays in progress until it is done.
  status: resolved 2026-11-21 (Story 2.4 part B: README rewritten, fresh-clone check, `tests/manual/core-accessibility.md`; Story 2.4 is done in sprint-status).
- source_spec: `.docs/implementation-artifacts/spec-2-4-core-done-automated-checks.md`
  summary: Make the other keyboard flows that change the Seat number and then Tab to a Session (`test_fr02_book_seats.py:139`, `test_fr05_book_and_pay.py:57`) wait on the `/api/windows?…seats=N` response instead of `networkidle`.
  evidence: Unverified (maybe-false, medium if true): the same pattern failed 1 in 5 runs in the new zoom test (focus lost when the rows were replaced after Tab reached them); the older tests have not been seen failing.
  status: resolved 2026-12-04 in spec-f8-e2e-state-waits (state waits via `sessions_read` in `tests/e2e/guest.py`).
- source_spec: `.docs/implementation-artifacts/spec-3-1-serve-website-api-https-only.md`
  summary: `tests/test_fr15_sign_in.py::test_five_failures_lock_the_email_for_15_minutes_even_with_the_right_password` is flaky under load.
  evidence: Failed twice on 2026-11-24 (once beside a parallel e2e run, once just after it), then passed 6 of 6 alone; likely the `14:59 < locked_until - now` window, since `now` is read after five Argon2 sign-ins. Story 3.1 touches no backend or API-layer test file.
  status: resolved 2026-12-02 in PR #39 ("Time checks that hold on a loaded machine": the test no longer needs the lock and the clock read within one second).
- source_spec: `.docs/implementation-artifacts/spec-3-1-serve-website-api-https-only.md`
  summary: `tests/e2e/test_fr17_outbox.py::test_a_401_on_the_read_goes_to_sign_in` timed out once (30 s, still on `/admin/bookings`) in a full e2e run.
  evidence: 161 of 162 passed in that run; the file re-run with `test_fr24_https.py` gave 12 passed. A second full e2e run is needed to tell flakiness from an HTTPS-related cause.
  status: not seen again: passed in every full e2e run since (2026-11-24, 2026-12-01) and in CI on 2026-12-09; closed as not reproducible.
- source_spec: `.docs/implementation-artifacts/spec-4-1-manage-link-opens-booking.md`
  summary: `change_allowed` and `manage_token_valid` (migration 0010) ignore `bookings.status`, so a cancelled Booking with a live token would open and show "You can change this booking until …".
  evidence: Unverified (medium if true): no code sets `status = 'cancelled'` yet (only the CHECK in 0006). Settle it when the first cancellation path is built (Epic 5): either revoke the token on cancel or add `status = 'active'` to the predicates, and give the Manage page a cancelled state.
  status: not done before delivery (F9 triage 2026-12-09): a known internal test or design gap with no effect on what the examiner runs; kept here, not in the README.
- source_spec: `.docs/implementation-artifacts/spec-4-1-manage-link-opens-booking.md`
  summary: `db.manage.samples_without_token` re-issues a token and a "Manage your booking" email on every restart for any sample whose token was revoked without a replacement.
  evidence: Unverified (medium if true): today only `manage.issue` revokes, and it inserts a replacement in the same transaction. Settle it when Story 4.2 or Epic 5 adds a revoke without replacement: limit the query to Bookings that never had a token.
  status: not done before delivery (F9 triage 2026-12-09): a known internal test or design gap with no effect on what the examiner runs; kept here, not in the README.
- source_spec: `.docs/implementation-artifacts/spec-4-3-give-up-seats-for-a-voucher.md`
  summary: The voucher step's own "Valid until" rule (29 February -> 28 February in `GiveUpSeats.js` `lastValidDate`) has no test; consider returning `last_valid_date` from the API instead of recomputing it in the browser.
  evidence: Backend rule is tested with a 29 Feb clock, but the e2e runs at the real clock and the frontend has no unit runner; settled by a test with the stack clock on 29 Feb or by removing the browser computation.
  status: not done before delivery (F9 triage 2026-12-09): a known internal test or design gap with no effect on what the examiner runs; kept here, not in the README.
- source_spec: `.docs/implementation-artifacts/spec-4-4-pay-with-a-voucher.md`
  summary: Seats paid with a Voucher can be given up (Story 4.3) for a new Voucher at full value with a fresh one-year expiry, so a near-expiry Voucher can be renewed indefinitely by booking and giving up.
  evidence: 4.3 values the give-up at the stored price per Seat and issues `app_now() + 1 year`; Lisa decides whether the voucher-paid share should keep the spent Voucher's expiry (FR-27/AD-30 policy).
  status: documented 2026-12-09 in README "Kjente begrensninger" ("En Voucher kan fornyes"); Lisa: not fixed before delivery.
- source_spec: `.docs/implementation-artifacts/spec-5-1-a-guest-sees-which-saunas-can-be-booked-whole.md`
  summary: Add an e2e case for the Private sauna page where Saunas have different free sessions, checking both regroupings.
  evidence: Every e2e date in Story 5.1 has Rauha and Lumo free in all eight sessions, so a wrong filter in `PrivateSauna.js` passes; nothing is bookable before 5.2.
  status: not done before delivery (F9 triage 2026-12-09): a known internal test or design gap with no effect on what the examiner runs; kept here, not in the README.
- source_spec: `.docs/implementation-artifacts/spec-5-1-a-guest-sees-which-saunas-can-be-booked-whole.md`
  summary: `whole_bookable(wid, sid, ignore_booking)` must judge Room ahead as if the ignored capacity row did not exist (Story 5.3 move list).
  evidence: Only the "not booked whole" clause skips the row; `room_ahead` uses `sauna_open_for_seats`, which still sees it, so a same-Window move to a later Sauna is understated. No 5.1 caller passes `ignore_booking` except the trigger, where the row already holds the new values.
  status: resolved in Story 5.3 part 2 (`migrations/0015_whole_move.sql`; `test_fr33_whole_change.py::test_the_room_ahead_honours_ignore_booking` and `::test_a_move_in_the_same_window_to_a_later_sauna_counts_its_own_sauna_as_open`).
- source_spec: `.docs/implementation-artifacts/spec-5-1-a-guest-sees-which-saunas-can-be-booked-whole.md`
  summary: Restore the whole-sauna cases removed with `/api/admin/whole-bookings` (retry in test_fr14, access/unknown Sauna in test_fr20, int4 bounds in test_fr2) against Story 5.2's `POST /api/bookings` with `kind = 'whole'`.
  evidence: The slice endpoint was removed in 5.1 as AD-23 requires; its retry, access and input checks have no whole-sauna write path until 5.2.
  status: resolved in Story 5.2 (whole-sauna cases in `tests/test_fr14_retry.py`, `tests/test_fr20_access.py` and `tests/test_fr2_input.py`).
- source_spec: `.docs/implementation-artifacts/spec-5-1-a-guest-sees-which-saunas-can-be-booked-whole.md`
  summary: `seat_guest_refund_forbidden` (0012) applies to every Booking and will refuse a Whole-sauna cancel with refund; limit it to `kind = 'seats'` in Story 5.3's migration. Resolved 2026-11-25 in 5.1's migration 0013 (Lisa's request).
  evidence: Reported by the 5.1 implementation; the CHECK predates `kind`.
  status: not done before delivery (F9 triage 2026-12-09): a known internal test or design gap with no effect on what the examiner runs; kept here, not in the README.

- source_spec: `.docs/implementation-artifacts/spec-5-2-book-and-pay-for-a-private-sauna.md`
  summary: Add a positive e2e check that going Back from the Private sauna Details re-selects a still-offered Sauna and session from `draft:whole`.
  evidence: The only related assertion (`test_a_sauna_taken_while_on_review_...`) expects nothing checked, so deleting the restore in `PrivateSauna.js` would pass every test. Resolved 2026-11-25: `test_back_from_details_chooses_the_same_sauna_and_session_again` in `tests/e2e/test_fr30_private_sauna.py` (fails with the restore removed).
  status: not done before delivery (F9 triage 2026-12-09): a known internal test or design gap with no effect on what the examiner runs; kept here, not in the README.
- source_spec: none
  summary: Story 5.3 part 2 — move a Private sauna to another session or Sauna (`POST …/whole/move`, move list via the AD-24 listing with `ignore_booking`, `sauna_unavailable`/`price_differs`/`same_target` refusals, Change email).
  evidence: Split 2026-11-26 (Lisa) from Story 5.3 at the bmad-build scope check; cancel ships first in spec-5-3-cancel-a-private-sauna, move follows as its own spec under the same story.
  status: resolved 2026-11-26 in spec-5-3-move-a-private-sauna (Story 5.3 is done).
- source_spec: `.docs/implementation-artifacts/spec-5-3-move-a-private-sauna.md`
  summary: In a full e2e run, the four `test_fr30_private_sauna.py` tests error at setup with "no second later date without bookings" because earlier e2e files have used up the free dates.
  evidence: Seen twice on 2026-11-26 (215/218 passed, 4 errors, all in fr30). fr30 runs before both fr33 files and passes alone together with `test_fr33_whole_move.py` (13 passed), so the date pool, not the move code, runs out. Unverified whether main fails the same way at the same time of day; a full e2e run on main would settle it.
  status: resolved in spec-e2e-free-dates (each module finds its own free dates, `guest.free_windows`).
- source_spec: `.docs/implementation-artifacts/spec-5-4-the-administrator-sees-where-seats-are-counted.md`
  summary: Row 3 of `.docs/sensorveiledning-kravsporing.md` still reports the test count of 2026-11-25 (812 tests: 610 API, 202 e2e).
  evidence: Story 5.3 and 5.4 added tests without refreshing it; the full run on 2026-11-27 had 223 e2e tests passing (the API count is in the session log).
  status: resolved 2026-11-27 (row 3 now reads 904 tests: 680 API, 224 e2e, from `pytest --collect-only` on main after PR #32/#33).
- source_spec: none
  summary: Story 5.5 part 2 — group-C race tests (C2–C5 and the Seat move X→Y against a Whole-sauna booking or opposite move in Y, 100 runs each, INV-1..INV-5 after each run) plus the story's closing README changes (SM-5 note, drop SC2/SC4/FR-29..FR-33 from "Not delivered") and recorded run times; the races must fail under `BP_TEST_MUTATE=nolock+noverify` (corrected 2026-12-01 by Lisa from `nocheck`: every service locks the Windows and re-checks before writing, so `nocheck` is unreachable by a race, confirmed by the 2026-12-01 run: all 5 races pass under `nocheck`), which the sequential model test of part 1 cannot reach (its review, 2026-12-01).
  evidence: Split 2026-11-27 (Lisa) from Story 5.5 at the bmad-build scope check; the Hypothesis model test ships first in spec-5-5-placement-model-test, the races follow as their own spec under the same story.
  status: resolved 2026-12-01 in spec-5-5-group-c-races (`tests/test_fr32_races.py`; the mutation outcomes are in that spec's Implementation Notes).

## Deferred from: code review of spec-5-5-placement-model-test (2026-12-01)

- source_spec: spec-5-5-placement-model-test
  summary: The grading guide's test count is stale — `.docs/sensorveiledning-kravsporing.md` row 3 reads 904 tests (680 API, 224 e2e); the model test makes it 681 API.
  evidence: Code review 2026-12-01; refresh with Story 5.5 part 2's closing README changes, when the count changes again.
  status: resolved 2026-12-01 in spec-5-5-group-c-races (row 3 now reads 910 tests: 686 API, 224 e2e, from `pytest --collect-only`).
- source_spec: spec-5-5-placement-model-test
  summary: ARCHITECTURE-SPINE's Stack table lists hypothesis 6.170.15; `uv.lock` pins 6.170.22.
  evidence: Code review 2026-12-01; the spine lets the lock decide the version, so only the table is stale.
  status: not done before delivery (F9 triage 2026-12-09): a known internal test or design gap with no effect on what the examiner runs; kept here, not in the README.
- source_spec: none
  summary: `tests/test_dr4_migrations.py::test_0013_keeps_seat_bookings_and_drops_slice_whole_bookings` fails from 2026-12-01 09:00Z on — it inserts Windows at 2026-12-01 09:00Z/10:30Z into a scratch database on the real clock, so `trg_check_whole` raises "Window has started and has Seat bookings". A time bomb in the test, not a product bug; move its Windows to a date far ahead or set the scratch database's clock.
  evidence: Full API run during the code review of spec-5-5-placement-model-test (2026-12-01): 1 failed, 680 passed; the test does not use `world` or `reset_world`.
  status: resolved 2026-12-01 (the test pins the scratch database's clock to `EARLY` with `set_clock` before inserting; `tests/test_dr4_migrations.py` 15 passed).

## Deferred from: code review of spec-5-5-group-c-races (2026-12-01)

- source_spec: `.docs/implementation-artifacts/spec-5-5-group-c-races.md`
  summary: C2, C3 and the cross-Window race (Seat or move against a Whole-sauna booking) have never been seen to fail under any mutation; the guard that orders them when `nolock` removes the Window lock is not named.
  evidence: Under `nolock+noverify`, `nolock` and `nocheck` they pass 100 of 100 (spec Implementation Notes); only C4/C5 bite through counter drift. A mutation that also drops the remaining guard (likely the shared `windows` row UPDATE plus `trg_check_whole`), or a note naming it, would settle whether these three races can catch an interleaving.
  status: partly resolved 2026-12-01 (the guard is named: without the Window lock, the trigger's `UPDATE windows` row lock orders the two requests, and the second is refused by `whole_bookable` (Lumo, `sauna_unavailable`) or by the CHECK `booked_within_capacity` (the Seat, `no_seat_free`). New mutation `nolock+nocheck` drops both: C2 fails in round 0 with both requests 201. C3 and the cross-Window race still pass under it; they check only allowed end states that no single guard removal can break (a give-up only frees Seats; a move that loses to Kajo still fits), so they prove the end state, not the guard. Recorded in `tests/test_fr32_races.py`'s docstring and the spec's Implementation Notes).
- source_spec: `.docs/implementation-artifacts/spec-5-5-group-c-races.md`
  summary: No race counts how often each allowed outcome occurs over its 100 rounds, so a one-sided race (always the same winner) would pass while proving only a serial order.
  evidence: Unverified (maybe-false, medium if true). In C5 the start is 19-34 booked and Kajo whole needs 17 or fewer ahead of it, so Kajo can win only in rare seeds. Logging per-branch counts for one run of each race settles it.
  status: not done before delivery (F9 triage 2026-12-09): a known internal test or design gap with no effect on what the examiner runs; kept here, not in the README.
- source_spec: `.docs/implementation-artifacts/spec-5-5-group-c-races.md`
  summary: `.docs/sensorveiledning-kravsporing.md` still opens with "Status per 2026-10-31", and row 3's Gjenstår column still lists the parallel capacity test (FR-11) as remaining.
  evidence: Pre-existing lines the code review of spec-5-5-group-c-races noticed (2026-12-01); refresh in the freeze (row 6 plans a final pass 12.-15.12).
  status: resolved 2026-12-01 (the header now reads "Status per 2026-12-01" and names rows 1, 4 and 5 as not refreshed since planning; row 3's Gjenstår no longer lists FR-11, which `tests/test_fr11_last_seat_race.py` covers).
- source_spec: `.docs/implementation-artifacts/spec-fr-51-mobile-layout.md`
  summary: Fixed action bar on narrow screens for Book seats and Private sauna (Total and Continue always visible), as EXPERIENCE.md "Narrow layout" suggests; Landing wordmark-on-top ordering stays unbuilt with it.
  evidence: Lisa chose reflow first (2026-12-02) so 1.4.10 closes with the least risk; the bar comes in its own PR with three guards: fixed only when the window is tall enough (e.g. `min-height: 500px`, so 320×256 at 400 % zoom, landscape phones and the 200 % zoom test keep it in flow), `scroll-padding-bottom` so focus is never covered (2.4.11), and an e2e tab test at 320 px asserting the focused element never intersects the bar.
  status: resolved 2026-12-02 in spec-fr-51-fixed-action-bar (all three guards: `(max-width: 599px) and (min-height: 500px)`, `scroll-padding-bottom` on `html:has(.action-bar)`, and `tests/e2e/test_fr51_action_bar.py`). The Landing reordering stays unbuilt; the Wordmark stays in the rail (Lisa, 2026-12-02).
- source_spec: `.docs/implementation-artifacts/spec-fr-51-mobile-layout.md`
  summary: `a11y.no_horizontal_scroll` only compares the page's `scrollWidth` with `clientWidth`, so content clipped or overlapping inside the page at 320 px would pass, and axe has no 1.4.10 rule.
  evidence: Review of FR-51 (2026-12-02), maybe-false (medium if true). No clipped content has been shown, and the 320 px screenshots looked right. To settle it, add a check that no visible element outside `.table-scroll` has `getBoundingClientRect().right > innerWidth`, and run it over `STATES` at 320 × 640.
  status: not done before delivery (F9 triage 2026-12-09): a known internal test or design gap with no effect on what the examiner runs; kept here, not in the README.
- source_spec: `.docs/implementation-artifacts/spec-fr-51-fixed-action-bar.md`
  summary: Landing is not reordered for narrow screens (EXPERIENCE.md Narrow layout: rail facts under the hero); below 600 px it keeps the simple stack.
  evidence: The Fixed action bar spec built the bar only and kept Landing out of scope ("No Landing reordering (still deferred)", Lisa 2026-12-02). The Wordmark stays where it is on every page by Lisa's decision, so only the rail-facts placement on Landing is open.
  status: resolved 2026-12-03 in spec-fr-51-landing-narrow-order (below 1024 px the Booking choices sit directly under the Wordmark and the facts, or the Notice, directly above Before you come; rendered twice, one copy `display: none`; `tests/e2e/test_fr51_landing_order.py`).
- source_spec: `.docs/implementation-artifacts/spec-fr-51-fixed-action-bar.md`
  summary: The e2e layer, including `tests/e2e/test_fr51_action_bar.py`, does not run in CI, so a regression in the Fixed action bar can merge with green CI.
  evidence: `.github/workflows/ci.yml` runs `uv run pytest --ignore=tests/e2e`; the mutation run in the spec showed 4 bar tests fail when the reserve and scroll padding are removed, and CI would not see it. Repo-wide decision predating this change.
  status: resolved 2026-12-09: CI runs the e2e layer on every pull request and on `main` (job "e2e tests" in `.github/workflows/ci.yml`, PR #60; first run 312 passed).
- source_spec: `.docs/implementation-artifacts/spec-fr-51-fixed-action-bar.md`
  summary: `--action-bar-height` is a fixed token sum, so text-only zoom, WCAG 1.4.12 text spacing or a wrapped Total/Continue can make the bar taller than the room kept for it.
  evidence: Review of the bar (2026-12-02), maybe-false (medium if true). Holds at default text size in the tests. To settle it, run `assert_end_clear_of_bar` and the Tab walk with a 1.4.12 text-spacing stylesheet injected; a fix would measure the bar at runtime.
  status: not done before delivery (F9 triage 2026-12-09): a known internal test or design gap with no effect on what the examiner runs; kept here, not in the README.
- source_spec: `.docs/implementation-artifacts/spec-fr-51-fixed-action-bar.md`
  summary: On a real phone the on-screen keyboard shrinks the visual viewport, and the fixed bar may cover `#date` while the guest types.
  evidence: Review of the bar (2026-12-02), maybe-false (medium if true). Browser-dependent and not reproducible in desktop Playwright. To settle it, check on a real Android and iOS phone with focus in `#date`.
  status: resolved 2026-12-02, false. Lisa tested on her own phone (Book seats and Private sauna): the on-screen keyboard covers the bar, the bar never covers `#date`, and the date and calendar stay visible while typing. The bar shows again once the guest scrolls past the calendar, which Lisa accepts. With seats chosen the bar does not jump, Privacy notice sits above it, and in landscape the bar is gone and Continue is in the flow.
- source_spec: `.docs/implementation-artifacts/spec-fr-51-landing-narrow-order.md`
  summary: The Landing "facts read once" criterion is checked only by `aria_snapshot()` and `display: none`, not with a real screen reader.
  evidence: Unverified (maybe-false, would be medium). A manual pass with NVDA or Narrator on Landing at 320 px and at 200 % zoom, recorded in `tests/manual/core-accessibility.md`, would settle it.
  status: not done before delivery (F9 triage 2026-12-09): a known internal test or design gap with no effect on what the examiner runs; kept here, not in the README.
- source_spec: `.docs/implementation-artifacts/spec-fr-51-landing-narrow-order.md`
  summary: The Landing narrow order is guarded only by e2e tests (`tests/e2e/test_fr51_landing_order.py`), which CI does not run, so a regression can merge with green CI.
  evidence: `.github/workflows/ci.yml` runs `uv run pytest --ignore=tests/e2e`; same repo-wide decision as the Fixed action bar entry above.
  status: resolved 2026-12-09: CI runs the e2e layer on every pull request and on `main` (job "e2e tests" in `.github/workflows/ci.yml`, PR #60; first run 312 passed).
- source_spec: `.docs/implementation-artifacts/spec-review-voucher-pay-feedback.md`
  summary: CI runs no e2e tests, so the Review.js Pay/Voucher behaviour (and every other frontend flow) is unguarded by the green-CI merge gate.
  evidence: `.github/workflows/ci.yml:39` runs `uv run pytest --ignore=tests/e2e -q`; the only tests of Review.js are Playwright tests in `tests/e2e/`, run locally with Docker.
  status: resolved 2026-12-09: CI runs the e2e layer on every pull request and on `main` (job "e2e tests" in `.github/workflows/ci.yml`, PR #60; first run 312 passed).
- source_spec: none
  summary: Booking list on phones: align the Seats column (numbers and Sauna names), break long emails only before "@", and make Cancelled easy to see (Lisa: red tint on the whole row; maybe Status further left), as found in Lisa's Administrator phone check on 2026-12-03.
  evidence: Split from the Administrator phone-findings intent (Lisa, 2026-12-03) so the sign-out privacy fix ships first; the findings are logged in `.logs/lisa-larsen/923-2026-12-03-17-48-11-samlet-telefonsjekk-main.md`.
  status: resolved 2026-12-03 in spec-admin-phone-goal-b (Seats column aligned, emails break only before "@", "Show cancelled ({n})").
- source_spec: `.docs/implementation-artifacts/spec-admin-single-history-entry.md`
  summary: Two more Administrator phone findings, for the same Goal B spec as the Booking list entry above (Lisa, 2026-12-03). (1) The Outbox scrolls sideways on a phone: the "To {email}" line above the email body has no wrap, so a long address makes the page 397 px wide at 384 px; break it only before "@", as on the Booking list. (2) The Administrator bar's Booking list link always opens today, and since the session keeps one history entry, Back no longer returns to the day shown; the link goes to the last day shown instead (kept per tab in `sessionStorage`, cleared at Sign out, so a new sign-in starts on today). It must still replace the history entry. The `history.length` matrix test in `tests/e2e/test_fr15_sign_in.py` gains the step "Outbox, then Booking list returns to the last day", and the Back swipe is checked on the phone again.
  evidence: Lisa's phone check on 2026-12-03 (A57, Chrome, LAN stack at `8072868`): after Sign out the Back swipe left for the page before Sign-in, never the Booking list (passed). Measured at 384 × 832: `main.admin-main` scrollWidth 397, from `p.reference-label` "To fredrikkelangtnavnkjempelangeposttestidag@testepost.no" (381 px in 352 px). Logged in `.logs/lisa-larsen/922-2026-12-03-18-30-28-utlogging-tilbake-spec.md`.
  status: resolved 2026-12-04 in spec-admin-phone-goal-b (Outbox "To" line) and spec-b2-booking-list-remembers-day (last day shown).
- source_spec: `.docs/implementation-artifacts/spec-admin-sign-out-back-preview.md`
  summary: CI runs no e2e, so neither the `no-store` header on `/admin*` nor the Sign-in-as-a-new-document behaviour is checked by the green-CI merge gate.
  evidence: `.github/workflows/ci.yml:39` runs `uv run pytest --ignore=tests/e2e -q`; every test of this fix is under `tests/e2e/`, and the phone's Back preview cannot be reproduced in headless Chromium at all.
  status: resolved 2026-12-09: CI runs the e2e layer on every pull request and on `main` (job "e2e tests" in `.github/workflows/ci.yml`, PR #60; first run 312 passed).
- source_spec: `.docs/implementation-artifacts/spec-admin-sign-out-back-preview.md`
  summary: `test_back_after_sign_out_never_shows_guest_data` may be flaky if `page.go_back()` is interrupted by the guard's `window.location.replace` (unverified, medium if real).
  evidence: Passed in two full runs; repeated runs (e.g. 20x) would settle it; if it flakes, `go_back(wait_until="commit")` before `_wait_for_sign_in` is the likely fix.
  status: not done before delivery (F9 triage 2026-12-09): a known internal test or design gap with no effect on what the examiner runs; kept here, not in the README.

- source_spec: `.docs/implementation-artifacts/spec-admin-single-history-entry.md`
  summary: The e2e layer (including the Administrator history-entry tests in `tests/e2e/test_fr15_sign_in.py`) is not run by CI, so a regression from `replace` back to `push` would pass a green PR.
  evidence: `.github/workflows/ci.yml:2` and `:39` (`pytest --ignore=tests/e2e`); the only guard is a local `uv run pytest` with Docker and Playwright.
  status: resolved 2026-12-09: CI runs the e2e layer on every pull request and on `main` (job "e2e tests" in `.github/workflows/ci.yml`, PR #60; first run 312 passed).
- source_spec: `.docs/implementation-artifacts/spec-admin-phone-goal-b.md`
  summary: The Administrator bar's Booking list link returns to the last day shown in this tab (kept in `sessionStorage` through `frontend/lib/admin-view.js` from Goal B, forgotten at Sign out and at a new Sign-in, still replacing the history entry), with the step "Outbox, then Booking list returns to the last day" added to the `history.length` matrix test in `tests/e2e/test_fr15_sign_in.py`, and the Back swipe checked on the phone again.
  evidence: Split from Goal B by Lisa (2026-12-03) because the spec reached about 2 100 tokens after the "Show cancelled" toggle was added; the remembered day is shippable on its own and reuses Goal B's per-tab storage helper.
  status: resolved 2026-12-04 in spec-b2-booking-list-remembers-day (PR #47).
- source_spec: `.docs/implementation-artifacts/spec-booking-list-today-link.md`
  summary: The Today link's behaviour (fresh today, replace, not rendered before an answer) is covered only by e2e, which CI does not run, so a regression would pass a green PR.
  evidence: `.github/workflows/ci.yml` runs `uv run pytest --ignore=tests/e2e -q`; the guard is a local `uv run pytest` with Docker and Playwright before the PR.
  status: resolved 2026-12-09: CI runs the e2e layer on every pull request and on `main` (job "e2e tests" in `.github/workflows/ci.yml`, PR #60; first run 312 passed).
- source_spec: `.docs/implementation-artifacts/spec-booking-list-today-link.md`
  summary: `test_sign_in_and_out_with_the_keyboard_alone` may be flaky ("no element has focus after the key press") (unverified, medium if real).
  evidence: Failed once in a full run of `test_fr16_booking_list.py` + `test_fr15_sign_in.py` on 2026-12-04, then passed 3/3 alone, 18/18 in its module and on the baseline; repeated full runs would settle it.
  status: resolved 2026-12-04 (confirmed race, not the app: `a11y.press` checked focus after Enter on Sign out, and once `location.replace` had loaded Sign-in nothing had focus; a 300 ms wait after the press failed 3/3. The test now uses `a11y.press_to_leave`, which checks the ring before the press and waits for the navigation; 13/13 passed, 3 of them with the sign-out answer delayed 2 s).
- source_spec: `.docs/implementation-artifacts/spec-booking-list-today-link.md`
  summary: A modifier or middle click on the Booking list's Today link keeps the browser default and opens the link's `href`, the last known `today`, which is untested and can be stale past the Venue's midnight.
  evidence: `goToday` in `frontend/components/BookingList.js` returns early on a modifier or non-primary button; no test in `tests/e2e/` clicks Today with a modifier. A test would wrap `link.click(modifiers=["ControlOrMeta"])` in `context.expect_page()`.
  status: not done before delivery (F9 triage 2026-12-09): a known internal test or design gap with no effect on what the examiner runs; kept here, not in the README.
- source_spec: `.docs/implementation-artifacts/spec-f8-e2e-state-waits.md`
  summary: Add a committed e2e test that delays the `/api/windows?date=` read in the page and checks that "Choose a session" focuses a Session radio, so no test can go back to waiting for `.session-rows`.
  evidence: F8's proof was a temporary test (old wait → `FIELDSET#sessions` in 2 of 3 runs, `sessions_read` → radio in 3 of 3); nothing in the suite now fails if a new test uses the racy wait.
  status: not done before delivery (F9 triage 2026-12-09): a known internal test or design gap with no effect on what the examiner runs; kept here, not in the README.

- source_spec: `.docs/implementation-artifacts/spec-fr-22-e2e-back-from-terms.md`
  summary: `test_fr23_keyboard_and_zoom.py` types into `#name` on Details right after a client navigation without waiting for FocusMover's h1 focus, the same race fixed in FR-22's Back test.
  evidence: Book seats -> Details is a client navigation; the test waits only for the URL and `#name`, so a late h1 focus can take focus before `keyboard.type`.
- source_spec: none
  summary: End the administrator session when it has been idle for a set time or the browser has been closed.
  evidence: Split from a three-goal request on 2026-12-30 (admin session expiry, wordmark centring at 600–1023 px, finishing the Change-page hook); each is a separate shippable PR, and the hook was taken first.
- source_spec: none
  summary: Centre the wordmark at viewport widths from 600 px to 1023 px.
  evidence: Split from a three-goal request on 2026-12-30 (admin session expiry, wordmark centring at 600–1023 px, finishing the Change-page hook); each is a separate shippable PR, and the hook was taken first.

## Deferred from: code review of spec-admin-session-expiry (2026-12-31)

- source_spec: `.docs/implementation-artifacts/spec-admin-session-expiry.md`
  summary: `AdminGuard`'s own `GET /api/admin/me` has no time limit, so a request that hangs leaves a blank page, without the "please try again" Notice or its retry.
  evidence: `check` in `frontend/components/AdminGuard.js` calls `api()` without a signal, while `AdminIdle.js` uses `ask()` with a 10 s limit. Older than `8da5b29`; low.
