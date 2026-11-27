---
title: 'Story 5.5 (part 1): Placement holds under any sequence — the Hypothesis model test'
type: 'feature'
created: '2026-11-27'
status: 'ready-for-dev'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/.docs/implementation-artifacts/epic-5-context.md'
  - '{project-root}/.docs/planning-artifacts/architecture/architecture-booking-platform-2026-11-03/ARCHITECTURE-SPINE.md'  # AD-26, AD-31 (search "### AD-26")
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** FR-31's guarantee (no Seat lost, counted twice or sold over a Private sauna) is proven only by fixed catalogue examples; no test runs the booking actions in arbitrary order against each other (AD-26).

**Approach:** One Hypothesis `RuleBasedStateMachine` in `tests/test_fr31_placement_model.py` that calls `services` in-process against the real PostgreSQL test database, with every Seat and Whole-sauna action plus a clock rule as `@rule`s, and INV-1..INV-5, Seats left and AD-31's ledger as `@invariant`s, reusing `tests/placement.py`.

**Decisions:** Split from Story 5.5 (Lisa, 2026-11-27): the group-C race tests and the story's closing README changes are part 2 (deferred-work.md). This part adds the `thorough` profile line to the README because it introduces the profile.

## Boundaries & Constraints

**Always:**
- Rules (each calls the real service, never SQL writes): Seat booking `booking.create`; Whole-sauna booking `whole.create`; Seat move all Seats and some Seats (split) `change.move`; Voucher for some and for all Seats `change.voucher`; Whole-sauna move `change.whole_move`; Whole-sauna cancel with `refund` and with `voucher` `change.whole_cancel`; clock rule. At least two Windows; targets drawn so every action meets every other.
- A rule may be refused: it catches `Refused` and asserts the code is one the action can legitimately give in the current state (e.g. `no_seat_free`, `sauna_unavailable`, `cutoff_passed`, `price_differs`); any other exception fails the test. Success updates a shadow model (active Bookings: kind, Window, Seats or Sauna, version, split flag).
- Invariants after every step, for every Window touched so far: `placement.assert_invariants(pg, wid)`; the store's active Seats per Window and Whole-sauna rows equal the shadow model's; ledger: for each Booking with no split (`db.changes.has_split` false), charges minus returns = `total_ore` while active and 0 once cancelled with a remedy.
- `@initialize`: truncate mutable tables `RESTART IDENTITY`, reseed Saunas/Windows/Settings as `world` does (shared helper, not a copy), open a session, set the clock so every Window lies far from each edge (start, deadline, 72-hour Cutoff, horizon, Release time). Only the clock rule moves the clock afterwards; it may cross the Cutoff (refusals then become `cutoff_passed`) but never a Window start or the booking deadline.
- Test switches read as off: in-process calls never set `config.in_request`, so `config.switches()` is not consulted; assert this once in the test.
- Profiles `default` (fits every `uv run pytest`, target < 60 s for this file) and `thorough` (chosen with `HYPOTHESIS_PROFILE`), both `deadline=None`; `hypothesis` added as a dev dependency; `.hypothesis/` git-ignored.

**Never:** no test-only endpoint or service; Seats cancelled only through `change.voucher`, Whole-sauna bookings only through `change.whole_cancel`; no HTTP and no threads in the machine (concurrency is part 2); no change to `src/` or `migrations/`; no Placement computed outside `tests/placement.py`.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected |
|---|---|---|
| Fill and whole | Seats booked into Rauha+Löyly, then Kajo whole | Kajo `whole` only if Seats fit ahead; else `sauna_unavailable` |
| Split then refund | Seat move of some Seats, later Whole cancel elsewhere | split Bookings skipped by the ledger check; no `SplitRefund` (only Whole cancel refunds) |
| Past Cutoff | clock rule crosses 72 h before a Window | every Change on it refused `cutoff_passed`; bookings still possible until the deadline |
| Same target | Whole move to its own Window and Sauna | `change_invalid` (`same_target`), store unchanged |

</frozen-after-approval>

## Code Map

- `tests/placement.py` -- `assert_invariants(pg, wid)` (rolls back the connection first; uses its own snapshot). Reuse, do not change.
- `tests/conftest.py:222` `world` -- extract its TRUNCATE + reseed into a plain function `reset_world(pg, clock=EARLY)`; `world` calls it. `set_clock` (209). `SAUNAS`, `WHOLE_PRICES`, `win_start`.
- `tests/test_fr33_whole_change.py:150` `pool` fixture -- pattern: `db.open_pool(database, max_size=2)` / `db.close_pool()`. The model test needs `database` only (no backend).
- `src/booking_platform/services/booking.py:155` `create(session_id, window_id, seats, name, email, key, ...)`; `services/whole.py:103` `create(session_id, window_id, sauna_id, name, email, key, ...)`; `services/change.py:296` `move`, `:340` `voucher`, `:374` `whole_cancel(…, remedy, version, key)`, `:428` `whole_move(…, window_id, sauna_id, version, key)`; all take `(session_id, booking_id, reference, …, version, key)`.
- `services/sessions.py:38` `open_session(None) -> (Session, token)`; grant per Booking: `db.run(lambda c: manage.issue(c, booking_id, grant_to=session_id))` (`services/manage.py:42`). A split-off Booking gets its own grant to the same session.
- `db/refusals.py:10` `Refused(code, **facts)`; `services/payment.py:49` `SplitRefund`; `db/changes.py:109` `has_split`; ledger SQL as `tests/test_fr27_voucher_for_seats.py:56`.
- `config.py:135,147` switches only read when `in_request` is True.
- Settings: horizon 28 days, booking deadline 5 min, Release 06:00 Oslo, `cutoff_whole` 72 h.

## Tasks & Acceptance

**Execution:**
- [ ] `pyproject.toml`, `uv.lock` -- add `hypothesis` to the dev group (`uv add --dev hypothesis`).
- [ ] `.gitignore` -- add `.hypothesis/`.
- [ ] `tests/conftest.py` -- `reset_world` helper; register and load Hypothesis profiles (`HYPOTHESIS_PROFILE`, default `default`).
- [ ] `tests/test_fr31_placement_model.py` (new) -- the machine, its shadow model and `test_placement_model` running it with the `pool`-style fixture.
- [ ] `README.md` -- how to run the `thorough` profile (one line, in the test section).
- [ ] `.docs/implementation-artifacts/deferred-work.md` -- drop `thorough` from the part-2 entry's summary.

**Acceptance Criteria:**
- Given `uv run pytest tests/test_fr31_placement_model.py`, when it runs with the `default` profile, then it passes and its run time is recorded in Implementation Notes.
- Given one store protection switched off (`BP_TEST_MUTATE`, e.g. `nocheck` or `notriggers`), when the machine runs, then it fails (it bites); the mutation tried and the outcome are recorded in Implementation Notes.
- Given the full API layer (`uv run pytest tests --ignore=tests/e2e`), then all tests pass, including those using `world`.

## Implementation Notes

## Spec Change Log

## Review Triage Log

## Design Notes

Hypothesis state machines cannot take pytest fixtures, so the test function owns the pool and calls `run_state_machine_as_test(PlacementModel, settings=...)`; the machine reaches the database through `db.run` and a module-level raw connection opened in `@initialize`. Idempotency keys are fresh `uuid4()` per call; versions come from the shadow model, and a `booking_changed` refusal (stale version) is a failure, since the machine is sequential.

## Verification

**Commands:**
- `uv run pytest tests/test_fr31_placement_model.py -q` -- passes, < 60 s
- `HYPOTHESIS_PROFILE=thorough uv run pytest tests/test_fr31_placement_model.py -q` -- passes (run once, time recorded)
- `uv run pytest -x -q tests --ignore=tests/e2e` -- all pass
