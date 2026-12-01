# Epic 5 Context: A group books a whole sauna

<!-- Compiled from planning artifacts. Edit freely. Regenerate with compile-epic-context if planning docs change. -->

## Goal

Let a group book one whole Sauna for one session (called "Private sauna" in guest copy). A Guest picks a date, sees which Saunas can be booked whole with size, price and free sessions, then books and pays. Until 72 hours before the start, the Guest can cancel for a refund or a Voucher, or move the booking to another session. Seat bookings are counted around Private saunas so that no Seat is ever lost or sold twice, and the Administrator sees each session's Placement. The epic builds on Epic 4's Manage link, Change pattern and Voucher. Status: 5.1–5.4 are done; 5.5 (the Hypothesis model test and the group-C races that prove the capacity guarantee) is next and closes the epic. Schedule: Epic 5 by 4 Dec.

## Stories

- Story 5.1: A Guest sees which saunas can be booked whole (done)
- Story 5.2: Book and pay for a Private sauna (done)
- Story 5.3: Cancel or move a Private sauna (done)
- Story 5.4: The Administrator sees where Seats are counted (done)
- Story 5.5: Placement and Private saunas hold under any sequence and any race (next)

## Requirements & Constraints

- **Saunas and prices:** every Sauna can be booked whole unless marked otherwise (`bookable_whole = false` or no price). Fill order and prices: Rauha (7) NOK 1,850, Löyly (10) NOK 2,600, Kajo (12) NOK 3,150, Lumo (15) NOK 3,950. Seat capacity with nothing booked whole is 44.
- **When a Sauna can be booked whole in a Window:** it is bookable whole, has a price, is not Blocked and not already booked whole; the Seats booked plus held fit in the Saunas ahead of it in Fill order, unless the mark applies; and the Window has not started, or has no Seat booking, or the mark applies. The Sauna is not held while the Guest pays.
- **Guest choice:** the Guest only sees valid pairs and always picks the Sauna. No Seat-flow page, response or email, and no Seat-booking Manage response or Change email, names a Sauna or shows Placement. Placement appears only under `/api/admin/`.
- **Cutoff:** 72 hours before the start, stored per Booking as `cutoff`. After it, the Manage page still shows the Booking and every Change is refused with `409 cutoff_passed` carrying `cutoff_at`. The clock moves only through `clock.off`.
- **Move:** keeps reference, price and `entry_time`; keeps the Sauna unless another available one is picked. Refusals: `sauna_unavailable` (target fails the bookable-whole rule), `price_differs` (target Sauna's price differs from `total_ore`; nothing charged or refunded), `change_invalid`/`same_target`, `outside_horizon`, `deadline_passed`. Capacity follows at once in both Windows; exactly one email.
- **Cancel:** `refund` returns each part the way it was paid (one `refund`/`card` row; a new Voucher for any Voucher-paid part, valid until the earliest expiry of the Vouchers used and at least 30 days from now). `voucher` gives one Voucher for the full `total_ore`, valid one year.
- **Ledger:** for a Booking with no split, charges minus returns equal `total_ore` while active (also after a move) and 0 once cancelled with a remedy. A Voucher balance never becomes a card refund.
- **Invariants (checked after every example, step and race):** INV-1 no Sauna over Capacity; INV-2 Seats placed equal Seats booked; INV-3 a Sauna booked whole holds no Seats; INV-4 a Blocked Sauna holds none; INV-5 no earlier open Sauna has room while a later one holds Seats. Seats booked never exceed Seat capacity; Seats left is never negative.
- **5.5 model test:** one Hypothesis `RuleBasedStateMachine` in `tests/test_fr31_placement_model.py` with rules for Seat booking, Whole-sauna booking, Seat move of all and of some Seats (split), Voucher for some and all Seats, Whole-sauna move, Whole-sauna cancel with each remedy, and an explicit clock rule, over at least two Windows. Rules call `services` in-process against the real PostgreSQL test database; no test-only endpoint. Seats are cancelled only through the Voucher give-up and Whole-sauna bookings only through their cancel.
- **5.5 races (through the API, 100 repetitions each, INV-1..5 and Seats left asserted after each):**
  - C2: at `[7,10,12,0]`, 1 Seat vs Lumo whole: exactly one succeeds (`[7,10,12,1]` or Lumo whole).
  - C3: at `[7,10,2,0]` (19 booked), 2 Rauha-counted Seats given up for a Voucher vs Kajo whole: Kajo accepted only if the give-up went first (`[7,10,0,0]`); never booked whole over a Sauna holding Seats.
  - C4: at `[7,10,12,4]` (33 booked), two Bookings give up 3 Seats each: always ends `[7,10,10,0]`; each Voucher equals the price paid for its 3 Seats.
  - C5: mixed Seat bookings, give-ups and Whole-sauna bookings on one Window: invariants hold after each request and at the end.
  - Cross-Window: a Seat move X→Y in parallel with a Whole-sauna booking (or opposite Seat move) in Y: invariants hold in both Windows, no deadlock beyond `db.run`'s retries.
- **5.5 done when:** the model test and group-C tests pass within the `default` profile on Lisa's laptop, with run time recorded in the story file; the README names the `thorough` profile and how to run it, notes SM-5 covered for groups A to C, and its "Not delivered" section no longer lists SC2, SC4 or FR-29 to FR-33.
- **Accessibility and privacy (pages):** axe A/AA clean, keyboard-only usable, radio groups in `fieldset`/`legend`, focus to the `h1`, no horizontal scroll at 1024/1366/1920 px, every request on the stack's origin, Manage pages `X-Robots-Tag: noindex` and no referrer.

## Technical Decisions

- **One Booking table:** `kind` (`seats` | `whole`) cannot change; a Whole-sauna booking has `sauna_id` set and `seats` NULL. `whole_bookings` (`booking_id UNIQUE`) is the capacity row, present exactly while its Booking is active, with the same Window and Sauna; deferred triggers enforce this and raise `whole_pairing` (500). Write order: cancel sets status then deletes the capacity row; move updates `bookings` then `whole_bookings` (`window_id` and `sauna_id` together).
- **Bookable-whole predicate:** `whole_bookable(wid, sid, ignore_booking DEFAULT NULL)` is the only statement of the store rule; `trg_check_whole` runs it on INSERT and `UPDATE OF window_id, sauna_id` with `NEW.booking_id`. `db` maps `whole_bookable`, `booked_within_capacity` and the `(window_id, sauna_id)` key to `409 sauna_unavailable`.
- **Listing:** `GET /api/private-saunas?date=` takes no lock and writes nothing except `ensure_generated()`; the Manage move list is the same query with `ignore_booking`.
- **Booking-scoped Change order:** read `window_id` unlocked; `lock_windows` on current and target in id order; re-read the Booking `FOR NO KEY UPDATE` (retry if moved); re-check grant; read key; refuse `booking_cancelled`, `booking_changed`, `same_target`, `outside_horizon`, `deadline_passed`, `cutoff_passed`, then `sauna_unavailable`/`price_differs`. `version` increments in the same UPDATE; a repeated key returns the first outcome and stored emails. Isolation is READ COMMITTED.
- **Placement (built in 5.4):** SQL `placement(wid)` returns `(sauna_id, state, seats)` per Sauna in Fill order; `state` is `open`, `whole`, `blocked` or `marked` with precedence `whole` > `blocked` > `marked` > `open`; booked Seats only (no Holds), placed greedily over `open` Saunas, 0 otherwise. It is the only computation of Placement. It travels per Window in `GET /api/admin/bookings` (no separate placement route).
- **Test helpers from 5.4 for 5.5 to reuse:** `tests/placement.py` holds the pure-Python brute-force Placement and `assert_invariants(pg, wid)` (INV-1..5, `placement(wid)` equals brute force, Seats left). Marks and Blocks are raw rows; `raw_whole(pg, wid, sid)` inserts a paired Whole-sauna booking. Catalogue examples are tests named by ID (`test_fr31_placement.py::test_a1`).
- **Hypothesis setup (5.5):** `@initialize` truncates mutable tables with `RESTART IDENTITY`, reseeds and sets the clock; Windows lie far from every time edge; all test switches read as off whatever the local file says. Settings from a profile (`default` small enough for every `uv run pytest`, `thorough` via `HYPOTHESIS_PROFILE`), `deadline=None`; `.hypothesis/` is git-ignored. Concurrency stays in the parallel API tests, not the machine.

## UX & Interaction Patterns

- Guest-facing Private sauna pages, Manage cancel/move steps and their wording are done (5.1–5.3); the accepted texts live in EXPERIENCE.md. The Cutoff reason has no date: "This booking can no longer be changed. Changes are only possible until 72 hours before the session starts." The Private sauna Changes are named "Move booking" and "Cancel booking".
- **Booking list Placement (done in 5.4):** each Session group (also with no Bookings) shows a "Saunas" table after the figures line, columns "Sauna" and "Seats counted", cells "7 of 7", "Booked whole · {ref}", "Blocked" or "Private sauna only", in Fill order, tabular figures, never colour alone.
- 5.5 adds no UI.

## Cross-Story Dependencies

- 5.5 depends on everything before it: Whole-sauna booking (5.2), move and cancel with each remedy (5.3), and `placement()` plus the brute force and `assert_invariants` (5.4). It also drives Epic 4's Seat move (all/some), Voucher give-up and ledger as machine rules.
- `assert_invariants` reads `placement(wid)` and the raw rows in one REPEATABLE READ snapshot (a 5.4 review fix), so it is safe to call between and after parallel requests.
- Epic 4's race and model tests, and the guest-facing no-Sauna/no-Placement walk test, must keep passing.
