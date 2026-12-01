---
title: 'Story 5.5 (part 1): Placement holds under any sequence — the Hypothesis model test'
type: 'feature'
created: '2026-11-27'
status: 'done'
baseline_commit: 'ccec420a2cb6c79085a16896bc988a638ab482f0'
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
- [x] `pyproject.toml`, `uv.lock` -- add `hypothesis` to the dev group (`uv add --dev hypothesis`).
- [x] `.gitignore` -- add `.hypothesis/`.
- [x] `tests/conftest.py` -- `reset_world` helper; register and load Hypothesis profiles (`HYPOTHESIS_PROFILE`, default `default`).
- [x] `tests/test_fr31_placement_model.py` (new) -- the machine, its shadow model and `test_placement_model` running it with the `pool`-style fixture.
- [x] `README.md` -- how to run the `thorough` profile (one line, in the test section).
- [x] `.docs/implementation-artifacts/deferred-work.md` -- drop `thorough` from the part-2 entry's summary.

**Acceptance Criteria:**
- Given `uv run pytest tests/test_fr31_placement_model.py`, when it runs with the `default` profile, then it passes and its run time is recorded in Implementation Notes.
- Given one store protection switched off (`BP_TEST_MUTATE`, e.g. `nocheck` or `notriggers`), when the machine runs, then it fails (it bites); the mutation tried and the outcome are recorded in Implementation Notes.
- Given the full API layer (`uv run pytest tests --ignore=tests/e2e`), then all tests pass, including those using `world`.

### Review Findings

Code review 2026-12-01 (Blind Hunter, Edge Case Hunter, Verification Gap, Acceptance Auditor) of the diff `ccec420`..working tree.

- [x] [Review][Patch] The `default` profile rarely reaches the Cutoffs (decided 2026-12-01, Lisa: draw the starting clock in `@initialize` from anchors before both Cutoffs / between them / past both, each far from every edge) [tests/test_fr31_placement_model.py:50]
- [x] [Review][Patch] FR-29's room-ahead rule is rebuilt in the test file (decided 2026-12-01, Lisa: move `bookable`, `seats_left` and the open-capacity sum into `tests/placement.py` as added functions; existing ones unchanged) [tests/test_fr31_placement_model.py:107]
- [x] [Review][Patch] `change_invalid` refusals pass without checking `reason` — the "Same target" row expects `same_target`, but `call()` asserts only the code, and `change.py:274` also raises `change_invalid` `seats_exceed` [tests/test_fr31_placement_model.py:150]
- [x] [Review][Patch] `self.cancelled` is collected but never read — dead state; remove it or check the cancelled Bookings with it [tests/test_fr31_placement_model.py:79]
- [x] [Review][Patch] `reset_world` does not reset `cutoff_seats`/`cutoff_whole` although the model hardcodes 12 h/72 h — a test that fails between changing and restoring them (`test_fr25_manage_link.py:363/370`) would leave false failures behind [tests/conftest.py:247]
- [x] [Review][Patch] The README's PowerShell example leaves `HYPOTHESIS_PROFILE=thorough` set, so every later `uv run pytest` in that shell runs the 25-minute profile [README.md:116]
- [x] [Review][Patch] `last_updated` in sprint status goes backwards (21:00 → 20:28) [.docs/implementation-artifacts/sprint-status.yaml:32]
- [x] [Review][Patch] The `nocheck` mutation, which does not bite here, is not a condition in the part-2 entry — add "the group-C races fail under `BP_TEST_MUTATE=nocheck`" so part 2 cannot close without it (AC-2) [.docs/implementation-artifacts/deferred-work.md:99]
- [x] [Review][Patch] Three blank lines before `@pytest.fixture` (PEP 8: two) [tests/test_fr31_placement_model.py:345]
- [x] [Review][Defer] Test count in the grading guide is stale (904 / 680 API; now 681 API) [.docs/sensorveiledning-kravsporing.md:11] — deferred: refresh with part 2's closing README changes, when the count changes again
- [x] [Review][Defer] ARCHITECTURE-SPINE's Stack table still lists hypothesis 6.170.15; `uv.lock` pins 6.170.22 [ARCHITECTURE-SPINE.md] — deferred: agent-context document; the spine lets the lock decide the version

**Rejected:**
- Clock drift past a :00 Cutoff (low): needs more than 10 min of real time inside one example; the clock is set afresh in each `@initialize`; a guard adds complexity for a case met only under a debugger.
- Unknown `HYPOTHESIS_PROFILE` aborts the suite (false): a loud failure on a misconfigured variable is correct behaviour.
- `--hypothesis-profile` conflicts (false): initial conftests register the profiles before the Hypothesis plugin's `pytest_configure` loads the CLI profile, so it works and wins.
- Profile named `default` overrides Hypothesis's built-in (rejected): the spec names it `default`; changing it edits the spec; nothing else uses Hypothesis.
- "Split then refund" coverage overstated (false): the matrix row itself says split Bookings are skipped; the ledger checks the non-split Whole-sauna refund, and a `SplitRefund` would fail as an unexpected exception.
- Split flag not checked for cancelled Bookings (low): negligible; a cancelled Booking's ledger is 0 either way.
- Database port issue untracked (false): tracked in `.logs/lisa-larsen/issues.md` (2026-11-26 and 2026-11-27).
- Module-level globals break with xdist (low): xdist is not a dependency; one machine per module.
- Index-based picks instead of `Bundle`s (low): design preference; the recorded shrunk example is readable.
- `settings=settings()` redundant (false): no defect; it carries the loaded profile.
- Ledger asserts `remedy is not None` for every cancel (false today): every cancel path in the machine sets a remedy; revisit with If-time 7.
- README does not state run times (low): cosmetic; times are in Implementation Notes.
- AC-2 bite comes from the counter check, not INV-1..INV-5 (false): AC-2 asks only that the machine fails; it does.

## Implementation Notes

- **Profiles** (`tests/conftest.py`): `default` = `max_examples=20, stateful_step_count=25`; `thorough` = `max_examples=300, stateful_step_count=60`; both `deadline=None`. `hypothesis` 6.170.22 in the dev group.
- **Machine:** Windows 1 and 2; each example's clock starts at one of 2026-11-27 08:50Z (24 h before the first 72-hour Cutoff), 2026-11-30 08:50Z (past both 72-hour Cutoffs, 12 h 10 min before the first 12-hour one) or 2026-12-01 00:50Z (past every Cutoff) — changed at review 2026-12-01; it was 2026-11-27 08:50Z only — and moves 1–12 h per clock rule, stopping at 2026-12-01 03:50Z (before the Windows' 06:00 Oslo Release time, every start and deadline). Cutoffs lie on :00/:30 and the clock on :50, so real seconds passing never decide a Cutoff. Each rule predicts its outcome exactly in the service's refusal order (success or one code); a Manage grant is re-issued before every Change (grants last 30 minutes, the clock moves in hours). Move targets: "other Window" 3 of 4 draws, own Window (`same_target`) 1 of 4; a Whole-sauna move targets its own Sauna half the time (every other Sauna is `price_differs`).
- **Store-equals-model invariant** also compares each Window's stored `booked` and `seat_capacity` counters with the model. Without this, no mutation in `MUTATIONS` that only removes a backstop is visible to a sequential machine, because every service checks Seats left before writing.
- **Default run time** (Lisa's laptop, 2026-11-27): the test call takes 34 s; `uv run pytest tests/test_fr31_placement_model.py -q` takes 36–48 s wall clock, including database creation and migration. One sample of 20 examples had 317 service calls, and every rule both succeeded and was refused at least once across runs (`cutoff_passed` was reached in some runs, not all).
- **Mutation check** (`BP_TEST_MUTATE`):
  - `notriggers`: **fails** at the first Seat booking (Window 1's `booked` counter stays 0 while the model has 1).
  - `no_whole_check`: **fails**; the shrunk example is `book_seats(1, w1)` then `book_whole(Rauha, w1)`, which succeeded where `sauna_unavailable` was predicted.
  - `nocheck`: passes (does not bite). `booked_within_capacity` is only a backstop behind the service's own Seats-left check, so only concurrency can reach it; that is part 2's group-C races.
- **Thorough run** (2026-11-27): `HYPOTHESIS_PROFILE=thorough uv run pytest tests/test_fr31_placement_model.py` passed; the test call took 1504 s (25 min 16 s wall clock).
- **Full API layer** (2026-11-27): `uv run pytest -x -q tests --ignore=tests/e2e` — 681 passed (the 680 before this story plus the model test) in 610 s.
- **Matrix coverage:** the "Fill and whole" and "Same target" rows are drawn in every `default` run. The "Past Cutoff" row needs the clock rule to move at least 24 h within one example, so `default` reaches it only in some runs; `thorough` reliably does. The "Split then refund" row is checked by the ledger invariant whenever a split and a Whole-sauna cancel occur in the same example.
- **Environment:** the default database port 55432 is inside a Windows excluded port range (55394–55493) on this machine, so `docker compose up -d --wait db` failed. The runs here used `DB_PORT=55700` with `BP_DATABASE_URL=postgresql://postgres:booking@127.0.0.1:55700/booking_dev`, which recreated the dev `db` container with that port.

## Spec Change Log

- 2026-12-01 (code review, Lisa's decisions): `tests/placement.py` gains `open_capacity` and `whole_bookable` (FR-29 room ahead) so the model's predictions no longer compute Fill-order capacity in the test file; the Code Map's "Reuse, do not change" still holds for every existing function. `@initialize` draws the starting clock from three anchors so `default` reaches `cutoff_passed` in every run. After the review patches: the default run passed in 21 s (27 s wall clock); `notriggers` and `no_whole_check` still fail it; the full API layer had 680 passed and 1 failed, `test_dr4_migrations.py::test_0013_…`, a date time bomb unrelated to this change (deferred-work.md).

## Review Triage Log

## Design Notes

Hypothesis state machines cannot take pytest fixtures, so the test function owns the pool and calls `run_state_machine_as_test(PlacementModel, settings=...)`; the machine reaches the database through `db.run` and a module-level raw connection opened in `@initialize`. Idempotency keys are fresh `uuid4()` per call; versions come from the shadow model, and a `booking_changed` refusal (stale version) is a failure, since the machine is sequential.

## Verification

**Commands:**
- `uv run pytest tests/test_fr31_placement_model.py -q` -- passes, < 60 s
- `HYPOTHESIS_PROFILE=thorough uv run pytest tests/test_fr31_placement_model.py -q` -- passes (run once, time recorded)
- `uv run pytest -x -q tests --ignore=tests/e2e` -- all pass
