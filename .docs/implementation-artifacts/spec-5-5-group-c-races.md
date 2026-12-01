---
title: 'Story 5.5 (part 2): Placement holds under any race — the group-C tests and the closing README'
type: 'feature'
created: '2026-12-01'
status: 'done'
route: 'dispatch'
baseline_commit: 'f5c58afdc33d926d1f30a30609763040b97514e7'
review_loop_iteration: 0
context:
  - '{project-root}/.docs/implementation-artifacts/epic-5-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** FR-32 (Seat and Whole-sauna requests never interleave) has no parallel test: only C1 (two payments for one pair) exists, and part 1's sequential model test cannot reach a race. Story 5.5 also stays open until the README reports Epic 5 as delivered.

**Approach:** One new file `tests/test_fr32_races.py` with C2, C3, C4, C5 and the cross-Window race, each 100 rounds through the real API in parallel (`parallel()` from `test_fr10_through_the_api`), with `assert_invariants` from `tests/placement.py` after every round; then the closing README and grading-guide changes, and Story 5.5 is marked done.

**Decisions (Lisa, 2026-12-01):** The races must fail under `BP_TEST_MUTATE=nolock+noverify` (at least C2 or C5), not `nocheck`: every service locks the Windows and re-checks before writing, so `nocheck` is likely unreachable by a race. The outcomes under `nocheck` and `nolock` are recorded as observed, and the part-2 entry's `nocheck` wording in `deferred-work.md` is corrected. The spec is kept whole (about 2000 tokens): closing the story is one goal.

## Boundaries & Constraints

**Always:**
- Every race goes through HTTP against the session backend (`world`/`before_cutoff`), 100 rounds (`ROUNDS = 100`), `clear(pg)` and a fresh setup per round. Setup Seats are raw rows (`fill`/`raw_booking`); only Bookings a race gives up are paid through the API and opened (`opened()`), so they have a payment, a grant and a price.
- After each round: `assert_invariants(pg, wid)` for every Window involved, `seats_of(...)` equals one of the allowed end states, stored counters equal the rows (`state(pg, wid)`), Seats left ≥ 0, and every loser is `409` with exactly the allowed code.
- Changes run with the clock at `BEFORE` (`before_cutoff`), so Windows 1 and 2 are before the 12-hour Seat Cutoff.
- README stays Norwegian; spec and test text English.

**Never:** no change to `src/` or `migrations/`; no test-only endpoint; no Placement computed outside `tests/placement.py`; no threads or HTTP added to the part-1 model test.

## I/O & Edge-Case Matrix

| Race | Setup (Window 1 unless named) | Parallel requests | Allowed outcomes |
|---|---|---|---|
| C2 | 29 raw Seats `[7,10,12,0]` | A books 1 Seat; B books Lumo whole | A 201 + B `sauna_unavailable` → `[7,10,12,1]`; or B 201 + A `no_seat_free` → `[7,10,12,None]` |
| C3 | 17 raw + one opened 2-Seat Booking `[7,10,2,0]` | give up both Seats; book Kajo whole | give-up always 200; Kajo 201 → `[7,10,None,0]` or Kajo `sauna_unavailable` → `[7,10,0,0]`; never a Whole row on a Sauna holding Seats |
| C4 | 27 raw + two opened 3-Seat Bookings `[7,10,12,4]` | each gives up 3 Seats | both 200 → `[7,10,10,0]`; exactly two Vouchers, each `value_ore` 75000 |
| C5 | seeded `random.Random(round)`: raw fill 15–30, two opened 2-Seat Bookings | 2 Seat bookings (1–3 Seats), 2 give-ups, Kajo whole, Lumo whole | each 200/201 or 409 `no_seat_free`/`sauna_unavailable`; `assert_invariants` in each thread right after its response (own connection) and at the end |
| Cross-Window | Window 1: opened 2-Seat Booking; Window 2: 16 raw | move the 2 Seats 1→2; book Kajo whole in 2 | move always 200; Kajo 201 only if it went first; total Seats conserved; invariants in both Windows |

</frozen-after-approval>

## Code Map

- `tests/test_fr10_through_the_api.py:23` `parallel(fns)` (barrier + thread pool), `:44` `guests(base, n)`, `:58` `left(api, wid)`.
- `tests/test_fr26_move.py:29` `move(client, ref, wid, seats, version)`, `:67` `fill(pg, wid, n)`, `:79` `before_cutoff` fixture (clock `BEFORE` = 2026-11-30 20:00Z), `:38` `opened(api, wid, seats)`. The two opposite-move races (`:474`, `:486`) are the cross-Window "opposite Seat move" case: add `assert_invariants(pg, 1)` and `(pg, 2)` per round there instead of duplicating them.
- `tests/test_fr27_voucher_for_seats.py:33` `give_up(client, ref, seats, version)`.
- `tests/test_fr29_whole_booking.py:47` `book_whole(client, wid, sid)`, `KAJO, LUMO = 3, 4`, `UNAVAILABLE`; C1 at `:241` is the pattern (loser body, session check, counters).
- `tests/conftest.py`: `clear`, `raw_booking`, `state(pg, wid)`, `world`; `MUTATIONS` (`nocheck`, `nolock`, `nolock+noverify`).
- `tests/placement.py`: `assert_invariants(pg, wid)` (own REPEATABLE READ snapshot; safe between parallel requests), `placement`, `seats_of`. Reuse, do not change.
- `README.md:15-25` Status / «Ikke levert»; `:116` the `thorough` line (already there); `.docs/sensorveiledning-kravsporing.md` rows 2 and 3 (test count 904/680 is stale).
- `.docs/implementation-artifacts/deferred-work.md:99` the part-2 entry; `:104` the test-count entry; `sprint-status.yaml` key `5-5-placement-and-private-saunas-hold-under-any-sequence-and-any`.

## Tasks & Acceptance

**Execution:**
- [x] `tests/test_fr32_races.py` (new) -- the five races in the matrix, module docstring naming FR-32/C2–C5 and the mutation outcome -- FR-32 parallel proof.
- [x] `tests/test_fr26_move.py` -- `assert_invariants` for both Windows in the two opposite-move races -- cross-Window "opposite Seat move" case without a duplicate test.
- [x] `README.md` -- Status: Epic 5 delivered (Story 5.5: model test and group-C races); «Ikke levert»: drop the Story 5.5 bullet, SC2 and SC4 (SC5–SC8 remain) and FR-29–FR-33 (list starts at FR-34); Tester: one line that SM-5 is covered for catalogue groups A–C as built (model test + `test_fr31_placement.py` + `test_fr32_races.py`), and update the test count.
- [x] `.docs/sensorveiledning-kravsporing.md` -- row 2: FR-32 and Story 5.5 delivered; row 3: current test count -- deferred entry from part 1.
- [x] `.docs/implementation-artifacts/deferred-work.md` -- mark the part-2 entry and the test-count entry resolved (replace the `nocheck` condition with `nolock+noverify`, per the decision).
- [x] `.docs/implementation-artifacts/sprint-status.yaml` -- Story 5.5 `done`, `last_updated` forward.

**Acceptance Criteria:**
- Given `uv run pytest tests/test_fr32_races.py`, when it runs, then every race passes 100 of 100 rounds, and the run time per test is recorded in Implementation Notes.
- Given the full API layer (`uv run pytest -q tests --ignore=tests/e2e`), then all tests pass, with the count recorded.
- Given `BP_TEST_MUTATE=nolock+noverify`, when `tests/test_fr32_races.py` runs, then at least C2 or C5 fails; the outcomes under `nolock+noverify`, `nolock` and `nocheck` are recorded in Implementation Notes.
- Given the README after the change, then «Ikke levert» names neither SC2, SC4 nor any of FR-29–FR-33, and the `thorough` line and the SM-5 note are present.

## Implementation Notes

**Run (2026-12-01, Lisa's laptop, `uv run pytest tests/test_fr32_races.py -q --durations=0`):** 5 passed in 145.65 s, each race 100 of 100 rounds. Per test (call): C2 12.00 s, C3 17.65 s, C4 22.53 s, C5 64.25 s, cross-Window 20.61 s (plus 7.4 s session setup for the backend).

**Full API layer (`uv run pytest -q tests --ignore=tests/e2e`):** 686 passed in 514.68 s. `uv run pytest -q tests/test_fr26_move.py -k opposite`: 2 passed (46.5 s) with `assert_invariants` in both Windows. Collected counts: 686 API + 224 e2e = 910 (README and grading guide row 3).

**Mutations:**
- `nolock+noverify`: C4 and C5 fail (stored `booked` drifts from the rows, e.g. `booked 30, real_booked 27`, caught by the counters check after round 0); C2, C3 and cross-Window pass. AC met through C5.
- `nolock`: C4 and C5 fail, with a `500 internal_error` response in round 0 (the verify trigger is still on and refuses the drift inside the request); C2, C3 and cross-Window pass.
- `nocheck`: all 5 pass, as the decision predicted (every service locks and re-checks before writing).

**Notes:** C2 does not fail under any of the three mutations: the loser was refused correctly in every round observed. The likely reason is that both writes still update the same `windows` row, which orders them, but this was not checked. C5 opens one `psycopg` connection per worker before the barrier and calls `assert_invariants` on it right after the worker's response. Cross-Window checks the allowed end states `[7,10,None,1]` / `[7,10,1,0]` in Window 2 (which implies "Kajo only if it went first", since 18 Seats do not fit the 17 ahead of Kajo) and `[0,0,0,0]` in Window 1. `epic-5` in `sprint-status.yaml` stays `in-progress`, like every earlier epic (the retrospective is optional).

**Follow-up (walkthrough, 2026-12-01):** C2 has two guards that each stop it alone: the Window lock (`lock_windows`), and, without it, the row lock on `windows` taken by the trigger's `recompute_window` `UPDATE`; the second request waits, then `whole_bookable` refuses Lumo (`sauna_unavailable`) or `booked_within_capacity` refuses the Seat (`no_seat_free`). `verify_window` never compares `booked` with `seat_capacity`. Added mutation `nolock+nocheck` in `tests/conftest.py` (`nolock` plus dropping `booked_within_capacity`). `BP_TEST_MUTATE=nolock+nocheck uv run pytest -q tests/test_fr32_races.py -k c2`: 1 failed, C2 in round 0, both requests 201 (`assert (201 == 409)` on Lumo's response). `BP_TEST_MUTATE=nolock+nocheck uv run pytest -q tests/test_fr32_races.py -k "c3 or seat_move_into"`: 2 passed. `uv run pytest -q tests/test_fr32_races.py -k c2` without the mutation: 1 passed. C3 and the cross-Window race check only allowed end states that no single guard removal can break (a give-up only frees Seats; a move that loses to Kajo still fits), so they prove the end state, not the guard.

## Spec Change Log

## Review Triage Log

| # | Layer | Finding | Verdict | Evidence | Route |
|---|---|---|---|---|---|
| 1 | verification-gap, edge-case, blind | C2, C3 and cross-Window never shown to fail under any mutation; Seat-vs-Whole guard unnamed | medium | Implementation Notes record them passing under `nolock+noverify`, `nolock`, `nocheck`; the intent accepts "at least C2 or C5", so the story criterion holds through C5, but the guard that orders C2 under `nolock` is not identified | defer |
| 2 | verification-gap (other), edge-case, blind | Grading guide row 2 says the whole race file fails under `nolock+noverify` | medium | Only C4 and C5 fail (docstring `tests/test_fr32_races.py:21-24`) | patch |
| 3 | blind | deferred-work keeps "likely unreachable" for `nocheck` though the run confirmed it | low | All 5 pass under `nocheck` (Implementation Notes) | patch |
| 4 | blind | Run times not recorded | false | Recorded in Implementation Notes (C2 12.0 s … C5 64.3 s); deferred-work status points there | reject |
| 5 | blind | README "10–15 minutter" may be stale after the new races | maybe-false | API layer alone took 514.7 s; e2e time not measured this run; would only be low | reject |
| 6 | blind | No assertion that both outcomes of each race occur across rounds | maybe-false | C5's numbers (start 19–34 booked; Kajo whole needs ≤17) make Kajo wins rare; outcome counts per branch were not measured; if one-sided, the race degrades to a serial proof (medium) | defer |
| 7 | blind | Losers not checked for no charge/no rows | low | Outside the intent's per-round list; C1 in `test_fr29_whole_booking.py` covers no-charge on `sauna_unavailable`; fix adds checks | reject |
| 8 | blind | README/guide "enhver rekkefølge og ethvert kappløp" overclaims (no cancel/move-whole races) | low | Wording is the story's own title; SM-5 line already scopes it "slik de er bygget" | reject |
| 9 | blind | sprint-status skips `review` | false | The spec task sets Story 5.5 `done` explicitly | reject |
| 10 | blind | Tuple-as-statement in `test_fr26_move.py` | low | `assert_invariants(pg, 1), assert_invariants(pg, 2)` — direct correction | patch |
| 11 | blind | Fixtures/helpers imported from other test modules | low | Existing convention (`test_fr26_move.py` imports from `test_fr25_manage_link`); fix is a refactor | reject |
| 12 | blind, edge-case | Clients/connections leak when a round raises before `close` | low | Only on a failing round, which already fails the test; fix adds try/finally per race | reject |
| 13 | blind | C5 worker assertion lacks round/operation, so a seed is not reproducible from the message | low | `checked` calls `assert_invariants(conn, 1)` bare; Design Notes promise reproducibility from the round | patch |
| 14 | blind | Grading guide header "Status per 2026-10-31" and row 3 "Gjenstår" FR-11 stale | low | Pre-existing lines, not touched by this change | defer |

## Design Notes

C5 asserts invariants from inside each worker after its own response, with a connection per worker (`psycopg.connect(database)`), so the check runs while other requests may still be in flight; `assert_invariants` takes one snapshot, so this is safe. Allowed end states are written with `seats_of` (None = booked whole). Round seeds make a failing C5 round reproducible from its round number.

## Verification

**Commands:**
- `uv run pytest tests/test_fr32_races.py -q` -- all pass; times recorded
- `uv run pytest -q tests/test_fr26_move.py -k opposite` -- passes
- `BP_TEST_MUTATE=nolock+noverify uv run pytest tests/test_fr32_races.py -q` -- fails (C2 or C5); also run `nolock` and `nocheck`, record outcomes
- `uv run pytest -q tests --ignore=tests/e2e` -- all pass
