# Addendum: Saunalöyly Booking Platform PRD

This file holds supporting material that does not belong in `prd.md`. The decision history and audit trail live in `.memlog.md`, not here. The brief addendum (`.docs/planning-artifacts/briefs/brief-booking-platform-2026-09-20/addendum.md`) remains the home of the full rule tables and the security test tables. The capacity research report holds the 85-example catalogue. Unless a section says otherwise, the web findings were checked on 2026-10-29.

## A. Technical direction carried to the architecture

**Check and reserve capacity.**
- PostgreSQL (chosen, Lisa 2026-11-03, PRD §12 Q4; it replaces SQLite, chosen on 2026-11-01): a conditional update under Read Committed (`… SET booked = booked + n WHERE booked + n <= capacity`). When two such updates race, PostgreSQL re-checks the condition against the newer row, so one wins and the other updates 0 rows. This behaviour is documented and verified; applying it to capacity is an inference (medium confidence).
- Serializable isolation can act as a backstop. Retry SQLSTATE 40001 (serialization failure) and 40P01 (deadlock) a bounded number of times, and keep transactions short.
- Never hold a lock across a payment step (low–medium confidence). This does not arise: the Simulated payment is synchronous in every phase and is recorded inside the same transaction as the Booking (FR-6).
- SQLite (chosen 2026-11-01, replaced by PostgreSQL on 2026-11-03; kept for reference): use `BEGIN IMMEDIATE` around check-and-reserve. This comes from the capacity research (sqlite.org, high confidence for the mechanism). The busy-timeout values are unsourced.
  - A spike on 2026-11-01 (it applies to SQLite only; the same checks must be repeated on PostgreSQL) (SQLite 3.53.1, Python 3.12.14, Core case only) showed three things. A raw insert of 3 Seats into a 2-Seat Window was refused by a CHECK constraint, and nothing was written. 100 rounds of 8 parallel processes for the last Seat gave exactly one winner every time. Code that skipped `BEGIN IMMEDIATE` never oversold, because the CHECK still held, but 557 of 800 attempts failed with "database is locked" instead of a clean "no Seat". That is the "please try again" case of FR-14, so the code must use `BEGIN IMMEDIATE` and the retry of FR-14. The spike was a throwaway script and is not in the repository.
  - SQLite serializes writers, so its race test would have shown the invariant only under serialized writes. On PostgreSQL the race test meets row-level contention, and the README and the test report can say so.
- A request that touches several Windows, such as a Change between Windows or a Block across several Windows, locks them in one fixed order, for example by Window start time, to avoid deadlocks. (PostgreSQL docs: "high" in the report, unverified in the research memlog.)
- Voucher and Gift-card balances use the same atomic conditional-update pattern as Seat capacity, so two simultaneous uses never overspend (FR-28, FR-44).
- Every database claim is version-bound. Re-check them once an engine and version are chosen. The PostgreSQL claims here and in the research were checked against the current documentation (v18) on 2026-10-28; re-check them on the major version that the README pins. The SQLite spike ran on SQLite 3.53.1 (bundled with Python 3.12.14) and no longer applies.
- The engine is PostgreSQL in a Docker container (Lisa, 2026-11-03; PRD §12 Q4). The examiner installs Docker (NFR-1), as allowed on 2026-10-30.

**The data-store guarantee (FR-10), in every phase.**
- In the Core, Seat capacity per Window is fixed, so a seat counter with a CHECK constraint can refuse an over-capacity write at store level. A trigger on the Bookings table keeps the counter in step, so a raw insert is refused too. This worked on SQLite (spike 2026-11-01, Core case) and on PostgreSQL (below). The requirement itself comes from the brief.
  - A spike on 2026-11-03 (PostgreSQL 18.6 in Docker, Python 3.12 with psycopg 3, Core case only) ran 17 checks, all passing. Schema: `windows(seat_capacity, booked)` with `CHECK (booked >= 0 AND booked <= seat_capacity)`, `bookings(window_id, seats)`, and an `AFTER INSERT OR UPDATE OR DELETE … FOR EACH ROW` trigger that adds or subtracts the Seats on the Window row.
  - Raw writes around the application were refused with SQLSTATE 23514 and left nothing behind: an insert of 3 Seats into a 2-Seat Window; a multi-row insert of 2+2 into 3 Seats (as a whole); raising the Seats of a booking over capacity; moving a booking into a Window that cannot take it; lowering a Window's capacity below its Seats booked. An exact fit was accepted, a delete freed the capacity, and the full capacity could be booked again.
  - Under parallel writers at the default Read Committed level, with no explicit lock and no application check, 100 rounds of 8 raw inserts for the last Seat gave exactly one winner every time. 50 rounds of 12 parallel inserts of mixed sizes never went over capacity, and the counter always equalled the sum of the bookings. 50 rounds of a naive check-then-insert, where all 8 requests had first seen "1 left", also never oversold. The losers got a clean CHECK violation (23514), not a lock error.
  - A check run of the same script without the trigger failed 15 of the 17 checks, so the checks do bite.
  - Limits. A direct write that lowers `windows.booked` desyncs the counter, and a later over-capacity insert was then accepted. The store guards the counter against being too high, not against being edited downward. This first spike did not cover Whole-sauna bookings, Blocks or Holds (the second spike below covers the first two), the bypass test through the real application stack, or the retry codes of FR-14 (40001/40P01), because Read Committed with row locks raised none. The script was a throwaway and is not in the repository.
- Once Whole-sauna bookings and Blocks change Seat capacity, the research found no store-level constraint. The requirement still holds in every phase (Lisa, 2026-10-30). One way to meet it: keep a Seat capacity per Window in the store, updated by the same transaction as every Whole-sauna booking, Block, mark and release, next to a CHECK on booked plus held Seats. The bypass test of FR-10 decides whether the store really refuses (inference). A second spike on 2026-11-03 tested exactly this on PostgreSQL 18.6 (below).
  - **Design tested.** Tables `saunas`, `windows(seat_capacity, booked)` with `CHECK (booked >= 0 AND booked <= seat_capacity)`, `bookings`, `whole_bookings` (unique per Window and Sauna) and `blocks(sauna_id, during tstzrange)`. Triggers on every source table re-derive the two numbers of each affected Window: Seat capacity is the sum of the Capacity of the Saunas that are neither Whole-sauna booked nor Blocked at any overlap, and Seats booked is the sum of the Seat bookings. Before that, a BEFORE trigger locks the affected Window rows (`SELECT … FOR UPDATE`) in id order, and the recompute is a separate statement, so it sees everything committed before the lock was granted. A deferred constraint trigger re-derives both numbers from the source rows at COMMIT and refuses a mismatch with 23514. That closes the "edited downward" limit above.
  - **Result: 52 of 52 checks passed.** Raw writes around the application were refused with 23514 and left nothing behind: a Whole-sauna booking when the Seats booked would no longer fit (30 Seats against 29), a Block in the same case, a second Whole-sauna booking that leaves too little (17 Seats of capacity against 20 booked; the same Sauna and Window twice gives 23505 instead), a Seat insert above the reduced capacity, a Sauna Capacity decrease below the Seats booked (F1), a Block over two Windows where either one is too full (all or nothing, neither Window half-changed), and any Seat booking when every Sauna is Blocked. Accepted and correct: 20 Seats with Sauna 4 booked whole (B1); a Block ending exactly when the next Window starts affects only the later Window (D5); lifting a Block or cancelling a Whole-sauna booking restores capacity (D7); a Sauna that is both Blocked and Whole-sauna booked is counted out once, not twice; and cancelling the latest Seat booking and applying the Block in one transaction (the D3 path).
  - **Tampering is now refused at COMMIT:** lowering `booked` by hand, raising `seat_capacity` by hand, and inserting a Window with a made-up capacity (the store derives its own).
  - **Races, raw writes, no application check, Read Committed.** A Seat booking against a Whole-sauna booking of the last room (C2) and a Seat booking against a Block (C6) each gave exactly one winner in 100 rounds, with the winner varying (40/60 and 34/66), so the contention was real. A four-way race (Seat, two Whole-sauna bookings, a Block) left a valid state in 50 of 50 rounds. Two Seat bookings that both fit were both accepted in 100 of 100 rounds. A stress run of 6 workers with 150 mixed raw writes each (Seat bookings, deletes, moves between Windows, Whole-sauna bookings and cancellations, Blocks over 1–3 Windows, lifts) ended equal to a brute-force reference written in Python, and a monitor reading in REPEATABLE READ snapshots never saw an inconsistent Window.
  - **Which layer does what.** Removing the Window row lock but keeping the deferred check still never oversold, because the check refused the loser at COMMIT. It did, however, wrongly refuse a booking that fitted in all 100 rounds of the both-fit test. Removing both layers oversold in all 100 rounds of each race and failed the stress run. Removing only the deferred check kept every race safe and lost only the tamper protection. So the lock gives correct acceptance, the CHECK with the trigger gives the refusal, and the deferred check is a backstop and the tamper guard.
  - **Lock order is a rule for the architecture.** A first run of the stress test hit 773 deadlocks (40P01). The cause was the foreign-key check, which takes a share lock on the new Window row before an AFTER trigger could lock the Windows in order. Locking in BEFORE triggers fixed it: the stress run then had 0 deadlock retries. For a unit of several statements (for example "cancel the latest booking, then Block"), the statement order decides: in 20 of 20 rounds two units in opposite order deadlocked, and in 0 of 20 when the unit first ran `SELECT lock_windows(ARRAY[…])` in id order. So every write unit locks all the Windows it will touch, in id order, before its first write, and FR-14's retry on 40P01 and 40001 still applies.
  - **Holds** were tested in a third spike and **marks and the Release time** in a fourth, both on 2026-11-03 (below). **Not covered by any spike:** the application rules named at the end of each spike. The real application stack was tested afterwards ("Real stack run" below). The scripts were throwaways and are not in the repository.
  - **Holds spike (2026-11-03, same PostgreSQL 18.6 setup, 108 of 108 checks, including the 52 above as a regression).** The problem is that a Hold expires with the clock, with no write and no cleanup job (FR-35, NFR-11), while a stored counter cannot shrink by itself. The design: `windows` gets `held` and `CHECK (booked + held <= seat_capacity)`. A `holds` table has `expires_at` and `CHECK (expires_at > created_at AND expires_at <= created_at + 10 minutes)`. Every write that touches a Window (Seat booking, Hold, Whole-sauna booking, Block, Capacity change) locks the Window row, then re-derives `held` as the sum of the Holds with `expires_at > the platform's clock`. The clock is read with `clock_timestamp()` after the lock is granted (not `now()`, which is the start of the transaction); the spike used the data store's clock plus a test offset, so tests move the clock without waiting.
  - **Raw writes:** a Hold, a resize, a Block, a Whole-sauna booking, a raw Seat booking and a Sauna Capacity decrease were each refused with 23514 when they would take `booked + held` over capacity, with nothing written (a refused resize leaves the old Hold as it was). Exact fits were accepted. A Hold of 11 minutes, or of no length, was refused by the CHECK. With the cleanup switched off, a Hold counted at +9 minutes and not at +11: another Guest could then book the Seats (CT-4), and a Whole-sauna booking was accepted. Editing `held` down by hand was refused at COMMIT, and raising it above capacity at once.
  - **Races (100 rounds each, raw writes, Read Committed):** two Holds for the last Seat gave exactly one (CT-1); a Hold against a Booking, a late payment of an expired Hold against a new Hold for the same last Seat (FR-36), and a Hold against a Block each gave exactly one winner, never two, never none; two Holds that both fitted were both accepted; and a Guest paying its own Hold in one statement always succeeded while exactly one of two other Guests got the one free Seat. The stress run now also holds, resizes, pays and lets a ticking clock expire Holds, with 6 workers of 150 writes: it ended equal to a Python reference, with 0 deadlock retries, and no REPEATABLE READ snapshot saw an inconsistent Window.
  - **Which layer does what.** Ignoring `held` in the CHECK let every Hold-related write and race through (25 failures). Counting expired Holds made every Hold-related Booking after expiry fail, and in the late-payment race nobody got the Seat in 100 of 100 rounds (4 failures), so the recompute must filter on expiry under the lock. Removing the Window lock lost only acceptance (two Holds or Bookings that both fitted were wrongly refused; 2 failures), never safety. Removing the deferred check lost only the tamper guard (4 failures). Removing both oversold in the races.
  - **Rules for the architecture.** (1) Show a Guest the Seats left from the rows (`capacity − booked − unexpired Holds`), never from the stored counter: between writes the counter can be too high after an expiry, which is safe, and the next write corrects it. The COMMIT check accepts a counter that is too high and refuses one that is too low. (2) A payment that uses its own Hold must release the Hold before it books, in one transaction, or in one statement (a CTE with `DELETE … RETURNING` feeding the `INSERT`). Booking first and releasing second is refused, because the Hold still counts. (3) A Block that leaves too little room ends Holds first, newest first, then Bookings, in the same transaction as the Block (FR-40). (4) The Booking deadline is not enforced by the store; the application sets `expires_at` to the earlier of 10 minutes and the deadline. At most one Hold per session and Window, and the limit per source address, are also application rules and were not tested.
  - **Marks and Release time spike (2026-11-03, same PostgreSQL 18.6 setup, 168 of 168 checks, including the 108 above as a regression).** Two things are new. A mark takes a Sauna out of Seat capacity, with a placement rule that is stricter than the capacity total. And a release raises capacity with the clock, with no write and no job (FR-41, NFR-11). Design: `marks(window_id, sauna_id)` (unique), a `settings` row with the Release time and on/off, and a `releases` table that records a release when it is due. A Sauna counts as open for Seats when it is not Whole-sauna booked, not Blocked, and not marked-and-unreleased. A mark is unreleased until its release is recorded or the Release time of the Window has passed. The Release time is a clock time on the date the Window starts, in Venue time (`Europe/Oslo`). Every write recomputes the Window under its lock and first records the releases that are due, unless the Sauna is Whole-sauna booked. The `releases` table is separate from `marks` on purpose: a recompute then never updates a mark row, so it never locks one that a statement deleting that mark already holds, in the opposite order. This is a design choice; the spike has no test that would have shown that deadlock.
  - **Raw writes:** a mark was refused with 23514 when 30 Seats were booked (29 would remain), with 20 booked and Sauna 3 (32 Seats of capacity would remain, but only 17 lie ahead of Sauna 3: the placement rule D8), with held Seats counted, and for a Sauna that is not bookable whole. The same Sauna and Window twice gave 23505. A whole-booking was refused by Room ahead (catalogue B2: Sauna 3 with 20 booked; B3: Sauna 1 with 1 booked), accepted for B1 (Sauna 4 with 20 booked), and refused in a Window that has started with Seat bookings unless the Sauna is marked and unreleased. A marked, unreleased Sauna can be booked whole with 5 Seats booked (the FR-41 example) and is counted out once (37, not 30). A mark on a Blocked Sauna was accepted and counted out once. Removing a mark restores capacity and deletes its release record.
  - **Release:** 5 minutes before the Release time a 30th Seat was refused. 5 minutes after, with no write yet, Seats left read from the rows was 15 while the stored capacity was still 29, and the first Seat booking was accepted and recorded the release. A later change of the Release time did not undo a release. With the platform off at the Release time and the setting changed afterwards, the release that was already due was kept, because the change first catches up under the old setting. A change made before the release was due applied to it, so it came later. With the Release time off nothing was ever released. A marked Sauna that is Whole-sauna booked is not released, and is released as soon as the booking is cancelled. A raw release row before the Release time, or for a Sauna that is not marked, was refused.
  - **Races (raw writes, Read Committed):** a Seat booking against a mark of the last room gave exactly one winner in 100 rounds. Two valid marks (Saunas 3 and 4 with 17 booked) were both accepted in 100 of 100 rounds. With a release due and no write yet, 20 parallel Seat bookings gave exactly 15 accepted, 5 refused, one release row, in 30 of 30 rounds. The stress run now seeds marks and moves the clock through the Release time: 8 marks were left, 8 releases were recorded, there were 0 deadlock retries, the final state equalled the Python reference (after a final catch-up), and no REPEATABLE READ snapshot saw an inconsistent Window.
  - **Which layer does what.** Without the placement checks, 5 checks failed (MK4, MK9, MK9b, MK9c, MK10). Without the release (neither the clock nor the catch-up), 10 failed: capacity never rose, and the 20-booking race accepted none. Without the catch-up when the Release time changes, only the already-due release was lost (RL4b, 1 failure). The other layers were run again on this larger design and behave as in the Holds spike. Without the Window lock, 3 checks failed, all wrongly refused bookings and none an oversell: two Seat bookings that both fit (100 of 100 rounds), the Hold-payment race, and the release race (2 of 20 accepted instead of 15). Without the deferred COMMIT check, 4 failed, all tampering by hand (the safe races stayed safe). Without either, the races oversold (Seat against Whole-sauna booking 100 of 100 rounds, Seat against mark 99 of 100, Hold against Booking 67, four-way race 20 of 50), the release race accepted 20 of 20, and 256 REPEATABLE READ snapshots saw an inconsistent Window; the stress run's final state still matched the reference only because its last step re-derives every Window. Without `held` in the CHECK, 22 failed. Counting expired Holds gave 4 failures, including nobody getting the Seat in the late-payment race.
  - **Rules for the architecture.** (1) The deferred COMMIT check now accepts a capacity that is too low (a release has happened since the last write) and a `held` that is too high, and refuses the opposite in both cases. (2) What a Guest is shown must also derive the capacity from the rows: my own first version read the stored capacity, which hid a due release. (3) A release is permanent. Record it under the Window lock, and bring due releases up to date before a change of the Release time takes effect. (4) Marks and whole-bookings need Room ahead, and a started Window needs the rule of FR-29; the store can enforce both (the spike did). (5) The store does not enforce that the Release time is not later than the Booking deadline (FR-39, FR-41), nor the Booking horizon. Those are application rules and were not tested.
  - **One unexplained failure.** In one run, the HR6 check (a Guest pays a Hold while two others race for the one free Seat) failed in 1 of 100 rounds. That run changed only the settings trigger, which has nothing to do with Holds, and it was one of the runs that the system stopped for low memory. HR6 passed in all 100 rounds when that same run was repeated in full, in each of the 10 other full runs where HR6 itself was not the thing removed, and in 400 of 400 rounds when run alone. I could not reproduce it or find the cause. Treat the Hold-payment race as needing a second look when it is built against the real application.
  - **Real stack run (2026-11-03).** The spike schema went into the repository as `src/booking_platform/schema.sql`, behind a thin FastAPI slice (`src/booking_platform/app.py`, psycopg 3 pool) that has Seats left, Holds, Bookings, Whole-sauna bookings, Blocks, marks and the Release time and Booking deadline Settings. No sign-in, payment, email, Booking horizon or Cutoffs. `uv run pytest` drops and recreates a test database, starts the API as a separate uvicorn process, and sends real HTTP from parallel threads; bypass tests write straight to PostgreSQL while that process runs. 28 tests pass, in three clean runs in a row (about 37 seconds each): 12 parallel requests for 60 Seats (accepted exactly 40, 20 rounds), the last-Seat race (exactly one winner, 100 rounds, FR-11), 42 of 44 plus a request for 3 (FR-12), the Hold race for the last Seat (50 rounds), a late payment against another Guest's Hold (50 rounds, exactly one gets the Seat), a mixed load of 800 random requests with a moving clock and a REPEATABLE READ monitor, and 10 bypass tests (over-capacity writes around the API for Core, Whole-sauna bookings, Blocks, Holds, marks and releases; tampering with the stored numbers; a direct write racing the API; twelve direct writers). Ten more tests cover the application rules: Booking deadline, Hold lifetime as the earlier of 10 minutes and the deadline, one Hold per session and Window with a resize that keeps the old Hold on failure, the Release time limit of FR-39 with the Windows named, and a release that stays when the Release time is moved later.
  - **Real stack, which layer does what.** The suite was run with one protection of the store switched off at a time (`BP_TEST_MUTATE`, test-only): without the CHECK, 18 tests failed; without the triggers, 17; without `held` in the CHECK, 6; without the expiry filter, 3; without the deferred COMMIT check, 1 (tampering only); without the Window lock, 4 (wrongly refused bookings, no oversell); without the lock and the COMMIT check, 8 (oversells in the last-Seat, 12-request and direct-writer races). These match the spikes.
  - **What the real stack run does not show.** There were 0 deadlocks in the test database (`pg_stat_database`), so the retry of FR-14 (`db.run`, 5 attempts, `TryAgain` to 503) was never exercised; it needs a test switch that forces a conflict (FR-14). The Block that would leave too little capacity is refused by the store (409), not accepted into the overbooking fallback of FR-42; that is a decision for the Core architecture. The per-source Hold limit (FR-35) and the Booking horizon are not built. The Administrator endpoints are open until FR-15 and FR-20 exist.
- The concurrency research assumed a capacity row per Sauna. With derived Placement, the Window is the natural lock unit for Seat bookings, Whole-sauna bookings and Blocks. The spike above used the Window row, locked in id order, and found it sufficient. The Core architecture confirms it (PRD §12 Q14).

**Derived Placement** (recommended; low–medium confidence; no practitioner source).
- Store the Seats booked per Window, plus Whole-sauna bookings and Blocks, and compute Placement when it is read.
- Put a Sauna reference on Blocks and Whole-sauna bookings, not on each Seat. Use one capacity function from v1.
- Add a nullable "placed in Sauna" column only if one-Sauna access is built (Vision, section L).
- Prove the approach with the model-based test against a brute-force reference (FR-31). The formula is the project's own inference; the research found no sauna or spa comparable.

**Formulas** (inference, to be proven by test).
- Seat capacity = Σ Capacity of the Saunas open for Seats.
- Seats left = Seat capacity − Seats booked − Seats held.
- A Whole-sauna booking of S is allowed only if all of these hold:
  - S is bookable whole, and the Window is inside the Booking horizon and before its Booking deadline;
  - S is not Blocked and not booked;
  - Seats booked (plus Seats held, once Holds exist) ≤ Room ahead(S);
  - the Window has not started, or it has no Seat booking, or S is not open for Seats (FR-29).
- An unreleased Whole-booking-only Sauna is left out of Seat capacity. It skips the Room-ahead test, because it holds no Seats by definition.
- The research formulas omitted held Seats and Whole-booking-only status; both are added here.

**Holds are data** (low confidence: one weak source plus reasoning).
- Store a row with `expires_at`, and filter on it whenever availability is read. A cleanup sweeper is optional; its 30-second interval is an example, not a measurement. On PostgreSQL the store-level refusal with Holds was tested on 2026-11-03 (section A, "Holds spike").
- The payment is synchronous (decided 2026-10-30), so there is no separate payment confirmation to deduplicate. A one-time key per review page stops repeats (FR-6). The research advice to deduplicate confirmations by event ID applies only if the payment model ever becomes asynchronous (Stripe docs: "high" in the report, unverified in the research memlog).
- The Booking step re-checks the Hold, the Booking deadline and Seats left inside one transaction. No source states this; it is the project's own inference.
- **WCAG 2.2.1 (adjustable time limits).** The Hold never discards entered data, because a payment after expiry still books if the Seats are free and the Booking deadline has not passed (FR-36). The 10 minutes therefore limit only the reservation, not the Guest's task.

**Manage-link hardening** (W3C TAG on capability URLs; OWASP).
- The token is at least 128 bits from a secure random generator, and only its hash is stored.
- Send `Referrer-Policy: no-referrer` and `noindex`, and load no third-party resources.
- GET only shows the Booking; any Change needs POST with a confirmation step.
- After the first load, swap the token for a short-lived session cookie and strip it from the URL with `replaceState`. A resend revokes the old link.
- This departs from OWASP ASVS 5.0 V14.2.1 (no sensitive data in URLs). It is accepted because the data is of low sensitivity.

**Passwords.** Use Argon2id. The `argon2-cffi` defaults exceed the OWASP minimum (19 MiB of memory, 2 iterations, parallelism 1). Store the hashes in PHC format and rehash at login when parameters change.

**Simulated lock.**
- It rejects a duplicate PIN on a door.
- It records per door whether codes are online (replaceable) or offline.
- It models the code states pending, set and failed. Follow Seam's `display_status` and `pending_mutations`; its `status` field is deprecated. (Seam docs: medium, unverified.)
- It deletes expired codes, and receives times explicitly in Venue time.
- Locks that work only in whole hours make every overlap longer.

**Time and in-flight state** (project inference, from the reviewer round of 2026-10-30).
- Evaluate time rules (Release time, Booking deadline, Hold expiry, Cutoff, the 30-day remedy limit) on the data store's clock after the lock is taken (NFR-11). A stale application clock then cannot cause a capacity race.
- Serialise Capacity, Fill order and Window edits, Blocks and marks through the same lock unit as Bookings (FR-32). Count held Seats in the F1 and D8 checks, and end Holds that no longer fit before judging Bookings (FR-40).
- Give each review page and each confirming action a one-time key that returns the first outcome (FR-6, FR-25).

**Test approach.**
- Run catalogue group C as parallel tests, and use group H, without H19 to H23, as the acceptance cases for SC6.
- Use group G and H19 to H23 (one-Sauna access) and group I (heating) only in Vision.
- Catalogue examples that use one request above 10 Seats, such as B4 (38 Seats), must be rewritten as several Bookings under the 10-Seat cap.

**Tokens and sessions.** The PRD names several tokens. This table fixes what each one is for. The lifetimes marked as an assumption are the architecture's to set.

| Token | Issued when | Valid until | Revoked by | Opens |
|---|---|---|---|---|
| Manage link (FR-25) | In the confirmation email, from If time 2 (the Core confirmation has none) | The Window ends | A new Manage link for the same Booking (FR-34) | That Booking only |
| Split-off Manage link (FR-26) | When Seats are split into a new Booking | The new Booking's Window ends | A new link for that Booking | The new Booking only |
| Remedy link (FR-42) | In the apology email. A separate single-purpose token | 30 days, even after the Window has ended | The Guest's choice | The Remedy page only |
| Session after the first load of a Manage link | When the link is first opened: the token is swapped for a short-lived cookie and removed from the URL | The architecture sets the lifetime `[ASSUMPTION]`. When it ends, the Guest opens the link in the email again, and Changes already confirmed stay | Expiry, or a new link | The same Booking |
| One-time keys (FR-6, FR-25) | On each review page and each confirming action | Single use | Use | A repeat returns the first outcome |
| Account confirmation and reset links (FR-37) | By email | Single use; the architecture sets the lifetime | Use | Confirmation or reset only |
| Administrator session | At sign-in | The architecture sets the lifetime | Sign-out | Administrator pages. It is separate from a Manage-link session, and both can exist in one browser `[ASSUMPTION]` |

Only hashes of the Manage link and the Remedy link are stored.

## B. Decisions taken from research, with the alternative

| Topic | PRD position | Alternative not taken |
|---|---|---|
| Windows (E1, E3) | Venue-wide; no partial overlap; a deviation for one Sauna is a Block | Windows per Sauna, which breaks the pooled Seat count |
| Whole-sauna rule | Strict: Seats booked ≤ Room ahead | Lenient: the Seats only need to fit in the remaining Saunas. With 20 Seats booked, this would allow Sauna 2, push Seats into Sauna 4 and make it unbookable |
| D3, a Block leaves too little capacity | The latest Bookings lose and are cancelled in full; the Guest chooses a refund or a Voucher; the Administrator sees who is affected first | None named in the research |
| D7, a Block is lifted | Seats are counted back so INV-5 holds | Seats stay where they are, which breaks INV-5 and needs stored Placement |
| D8, Whole-booking-only marked over Seats | Refused | Treat the mark as a Block |
| F1, Capacity is lowered | Refused while a future Window would overflow. The research row says "needs a decision"; the brief addendum lists refusal first | Handle it like D3 and displace Guests |
| F2, the Fill order changes | Applies to Windows that have not started | Apply only to Windows without Bookings, or to all Windows |
| F3, a Window has started | No moves where Placement is visible to Guests, which is Vision only. In this PRD a Block in a started Window counts Seats again, and the Overbooking fallback applies only if Seats exceed the new capacity (FR-40; this reading confirmed by Lisa, 2026-10-30) | Moves at any time, which would send people out of the sauna they are sitting in |
| H10, the Send time changes | Applies only to Windows whose email is unsent | Resend to everyone |
| H12, a Whole-sauna booking after the Send time | Refused while Seat bookers hold the code | Accept it, and replace the code for the whole-sauna booker on online locks only |
| H13, a Block after the Send time | Correction email, the code replaced where the lock allows it, and a "replaceable" mark per door | Correction email only |
| H21, Placement under one-Sauna access (Vision) | Frozen at the Send time | Allow moves, with a new code email for each move |
| H23, turning on one-Sauna access (Vision) | Refused while any future Booking is split | Repack Bookings automatically |
| Overbooking remedy | The Guest chooses a refund or a Voucher | Refund only (brief addendum) |

## C. H6 explained: why two codes are valid on one door

The decided rules create the overlap:
- Each door has its own code for each Window, shared by everyone allowed through it.
- Codes are emailed at the Send time (20 minutes before the start by default) and are valid from then until the Window ends.

Take two back-to-back Windows, W1 15:00–16:30 and W2 16:30–18:00:

```
15:00 ─────────── W1 ─────────── 16:30 ─────────── W2 ─────────── 18:00
            code W1 valid ─────────────┤
                         16:10 ├─────────── code W2 valid ───────────┤
                               └ overlap 16:10–16:30: both codes open the door
```

**Why the overlap matters:**
1. **The lock must hold two different codes at once.** The vendors checked store many codes per door, but none of them documents whether two codes with overlapping validity times both work. This is untested.
2. **W2's Guests can open the door while W1 is still in use.** If W1 is a Private sauna, its group may get visitors 20 minutes early.
3. **The two codes must differ.** If they were the same, W1's Guests could walk back in during W2.
4. **Locks that work only in whole hours make the overlap longer.** A 16:10 start can become 16:00, so the overlap is 30 minutes, and sometimes up to 60.

**What "accept and inform" would mean:** the rule stays as it is, and the email tells W2's Guests that the code works from 16:10 but the sauna is in use until 16:30, so they should wait. In a Private sauna, W1's Guests are told that the next group may arrive early.

**Options for later:**
- (a) Accept the overlap and inform Guests, as above.
- (b) Make codes valid from the Window start. The email still arrives 20 minutes early with a code that does not yet work. On whole-hour locks, Windows starting at :30 still overlap.
- (c) Leave a changeover gap between Windows that is at least as long as the Send-time lead. Then no overlap is possible, but this affects the Window schedule (§12 Q3).

## D. Legal notes (research for the PRD, not legal advice)

**Withdrawal and pre-contract information** (angrerettloven).
- § 22 m: there is no right of withdrawal for leisure services tied to "en bestemt dato eller et bestemt tidsrom" (a specific date or period). This covers Seat bookings and Whole-sauna bookings.
- § 8 k: the trader must say so before the contract is made.
- § 8 e: the total price must include taxes.
- § 16: the pay button must say "bestilling med forpliktelse til å betale" (an order with an obligation to pay) or something equally clear. "Complete booking" is not enough (CJEU C-249/21).
- § 18: the confirmation must be given on a durable medium, such as email.
- § 8 third paragraph: when marketing to Norwegian consumers, this information must be given in Norwegian. This is a gap for any real launch.

**E-commerce** (ehandelsloven).
- §§ 8–9: show identity and contact details, organisation number, VAT status and the total cost.
- § 11: before the order, explain the technical steps, how to correct mistakes, and the language of the contract.
- § 12: confirm receipt without undue delay.

**Unfair terms.** Keeping the money when the trader cancels may be unfair (Directive 93/13/EEC annex 1(d), (f); avtaleloven § 36). The PRD therefore lets the Guest choose a refund or a Voucher when Saunalöyly cancels.

**Gift cards and Vouchers.**
- No Norwegian statute sets a validity period. Per ung.no (citing Forbrukerrådet), a gift card is valid for three years unless a period is stated.
- In 2023 the Minister of Justice placed gift cards under the three-year limitation period in foreldelsesloven, which cannot be shortened by contract. In the same year the Storting asked the government to consider stronger gift-card rules; no resulting law was found.
- One year is common: KOK Oslo uses it, and the Danish Consumer Ombudsman accepts it.
- Undated gift cards are not covered by § 22 m, so the 14-day right of withdrawal applies.

**Accessibility.**
- Private websites must meet at least WCAG 2.0 A and AA, apart from criteria 1.2.3–1.2.5, which leaves 35 criteria (forskrift FOR-2013-06-21-732 § 4; Uutilsynet 2025).
- WCAG 2.2 is not yet part of Norwegian law. EN 301 549 V4.1.1, which builds on WCAG 2.2 AA, was published on 2026-09-02.
- The European Accessibility Act is not in force in Norway and is still under EEA scrutiny. Microenterprises are exempt from it.

**Privacy.**
- The legal basis is GDPR art. 6(1)(b), covering only data that is necessary for the contract. Data is minimised and kept for a limited time.
- An art. 13 notice is required, kept separate from the terms. Requests are answered within one month.
- Accounting records are kept 5 years (bokføringsloven § 13).
- Marketing email needs consent (markedsføringsloven § 15).
- Cookies other than strictly necessary ones need consent (ekomloven § 3-15).
- A German court found that loading Google Fonts from Google's servers without consent was unlawful (LG München I, 2022). Fonts are therefore self-hosted.

**Passwords.** NIST SP 800-63B-4 (final, 2025-07-31) sets the rules:
- at least 15 characters when the password is the only factor, and at least 64 allowed;
- a blocklist instead of composition rules;
- no forced rotation, and paste allowed;
- at most 100 consecutive failed attempts.

**Scarcity messaging.**
- Forskrift om urimelig handelspraksis § 1 nr. 7 bans falsely claiming limited availability in order to force a quick decision. Markedsføringsloven § 7 bans misleading claims about availability.
- Forbrukertilsynet has warned against countdown timers that restart.
- A truthful, live "X seats left" is acceptable in principle. No Norwegian ruling was found.

## E. Comparable services and UX evidence

**Norway**
- **Oslo Badstuforening** (booking software: Periode):
  - Shared sauna:
    - Sold per person; the calendar shows the open places.
    - Booking opens 21 days ahead.
    - A visit is 1.5 h including 15 min of changing time.
    - Prices: NOK 150 for members, 260 for non-members, 95 for children.
  - Terms:
    - Shared tickets are not refundable, but can be changed up to 24 h before. Cancelling ≥ 48 h before gives a Voucher valid for one year.
    - Private bookings cancelled ≥ 72 h before give a 50 % refund or a 100 % gift card.
  - Private use is 13.8 % of seat capacity but about 33 % of revenue (2026 budget). A members' proposal to cap private use went to the AGM on 26 May 2026; the outcome was not found.
- **KOK Oslo:** up to 8 single seats per session; 1.5 h including changing; from NOK 270 shared and NOK 1,360 private. Shared bookings cannot be cancelled or moved without paid insurance.
- **Badstuvogna:** NOK 250 drop-in and NOK 1,250 private, from classified-ad snippets only (low confidence).
- **Eggedal Badstue** (booking software: Gibbs, not Periode): NOK 179 drop-in and NOK 1,125 private for up to 8. A unique code arrives by SMS or email and works only for the booked period. Guests must be 18 to book.
- **Wild Sauna Norway** (Gibbs): no refunds without a paid "Flex" option. A fine of NOK 2,000 for unauthorised guests at Voss, Gudvangen and Lærdal. The terms cite § 22 m.

**Finland and the UK**
- **Löyly Helsinki** (booking software: Asio):
  - Public sauna: 2 h for €29.
  - Private sauna for up to 10: €500–600 per 2 h. Cancellation is free ≥ 3 days before, 50 % at 1–2 days and 100 % on the day.
- **Allas Sea Pool:** sells only part of its capacity online. Prebooked tickets cannot be exchanged.
- **Community Sauna Baths** (London): a full refund when cancelled ≥ 24 h before.

**Patterns.**
- Sessions are 90 minutes including changing in Oslo, and 2 h in Finland.
- Shared seats are non-refundable, or have a 24–48 h cutoff. Private hire has a 48–72 h cutoff.
- Venues actively ration private capacity.
- No vendor page confirms that drop-in and private bookings share capacity.

**Corrections to the earlier pass.**
- Eggedal runs on Gibbs, not Periode.
- The tiered cancellation attributed to Allas is no longer on its pages.
- Wild Sauna's NOK 2,000 is a fine for unauthorised guests.
- The "sticky call-to-action +4.2 %" figure was not found and must not be cited.

**UX evidence.**
- Baymard: shoppers abandon checkout because of extra costs (40 %), forced account creation (18 %) and a total they cannot see up front (12 %). Guest checkout should be the most prominent option.
- Baymard: users of time-slot interfaces overlook options that would suit them. Present slots in a clear hierarchy.
- NN/g and GOV.UK: allow typing a date, and do not rely on a JavaScript-only calendar. A short list of radio buttons beats a date picker when there are few options.
- GOV.UK: use a check-answers page. The confirmation page shows the reference and what happens next. Error messages sit next to the field and in a summary, keep what the user typed, and are not used for "sold out".
- WCAG 2.2 adds 2.4.11 Focus Not Obscured, 2.5.8 Target Size (24×24 px), 3.3.7 Redundant Entry and 3.3.8 Accessible Authentication.

## F. Aesthetic references

**Sites to study, not copy:**
- **Löyly Helsinki:** short copy, a booking bar that is always visible, and public, morning and private sauna kept separate.
- **Kulttuurisauna:** "We aim to keep the bath-peace", 90-minute slots, and a list of what to bring.
- **KOK Oslo:** plain rules.
- **Oslo Badstuforening:** a warm tone and clearly separated products.

**Images.**
- AI-generated or freely licensed only, and listed in the asset register.
- The Visit Finland image bank is licensed only for promoting Finland as a destination, so it is not used.
- The palette follows Lisa's direction of 2026-10-29: light wood instead of dark smoked timber, plus deep forest green. Sky blue was added on 2026-10-30.

**Typefaces** (licences checked in the google/fonts METADATA files):
- Finlandica (OFL): Finland's country-brand typeface, by Helsinki Type Studio.
- Finlandica Text (OFL-1.1).
- Source Sans 3 (OFL).
- Alternatives: Atkinson Hyperlegible Next, Inter and Hanken Grotesk (OFL).

**Finnish words, with glosses:**
- *löyly*: steam from water thrown on the stones; the spirit of the sauna.
- *kiuas*: stove; *kiuaskivet*: its stones.
- *kiulu*: bucket; *kauha*: ladle.
- *laude*, plural *lauteet*: the wooden bench.
- *vihta* or *vasta*: a whisk of birch twigs; the name depends on the region.
- *avanto*: a hole in the ice.
- *savusauna*: a smoke sauna.
- *saunarauha*: the peace of the sauna.

**For "Before you come":**
- Peace is the most important principle, and guests shower first. The PRD asks instead for two towels, one of them to sit on (Lisa, 2026-10-30).
- Use löyly with consideration for others.
- Rounds of 5–10 minutes, with plenty of water.
- No alcohol: about 80 % of Finland's 30–40 yearly sauna heat deaths involved intoxication (Statistics Finland, 2011).
- Swimwear rules vary between venues.
- Children must be supervised by an adult.
- Swim preferably with others, and never ice-bathe alone (Lisa, 2026-11-06). This replaces "Bathe with caution, and never alone" from 2026-10-30.
- Wording on the page (Lisa, 2026-10-31, changed 2026-11-03 and 2026-11-07): the first group is "What to bring" (2026-11-07, replaces "Etiquette") and lists "Swimwear to wear at the venue." (2026-11-07, replaces "follow the swimwear rule"), "Two towels. One to sit on and one to dry yourself with." and "A bottle for water.", as short items because the heading carries "bring"; safety says to ask the others before throwing water on the stones, to drink enough water to avoid dehydration, that alcohol is not allowed at the venue and that children must be supervised by an adult.

## G. Rejected or replaced alternatives
- Looking up a Booking by reference and email: replaced by resending the link only (2026-10-29).
- A simulated refund for Seats: replaced by a Change or a Voucher only (2026-10-29).
- Mobile first: replaced by laptop first; "desktop" was removed as a layout level (2026-10-29).
- A Hold in the Core: moved to If time (2026-10-27).
- Placement that "moves any time": replaced by invariants, and by Placement frozen at the Send time under one-Sauna access (2026-10-29).
- An informal usability test with three people: rejected by Lisa (2026-10-29).
- Dark smoked timber in the palette: replaced by light wood (Lisa, 2026-10-29).
- An open Outbox: replaced by an Administrator-only Outbox (2026-10-29).
- HTTPS in the Core: moved to first in the If-time list (2026-10-29).
- Administrator screens in the Core: replaced by seed data (2026-10-27).
- Window lengths per Sauna: replaced by Venue-wide Windows (2026-10-29).
- Child pricing, memberships, period cards, remote door control and heating: moved to Vision on the teacher's advice (2026-10-14).
- Placement stored per Seat: not recommended.
- One-Sauna access as an optional Step 2 mode: moved to Vision (Lisa, 2026-10-30). Its rules are kept in section L.
- "Shower first" in "Before you come": replaced by two towels, one of them to sit on (Lisa, 2026-10-30).

## H. Source inconsistencies noticed (for upkeep, not PRD decisions)
- **The 06:00 rule.** The brief addendum's rule text (L53) and settings row (L101) do not tie the rule to Whole-booking-only Saunas, but the brief memlog (L24, L30) does. Lisa confirmed the PRD reading on 2026-10-29; the brief addendum wording should be aligned. Lisa also decided on 2026-10-31 that the Release time can never be set later than a Window's Booking deadline (FR-39, FR-41); the brief addendum (L53, L101) now says so too.
- **Step 2 contents.** The Step 2 list in brief.md has no gradual opening or one-Sauna access, while the brief addendum puts them first in Step 2. The PRD treats Gradual opening as an optional mode within Door codes, and Lisa moved one-Sauna access to Vision on 2026-10-30. The brief and its addendum were aligned the same day.
- **"Cancel" and "change" for Seats.** The brief, its addendum and its memlog use these words differently. The PRD defines Change in its Glossary.
- **The overbooking remedy.** The brief addendum says refund only, while D3 says refund or Voucher. The PRD lets the Guest choose.
- **Payment after a Hold expires (CT-5).** The brief expects a simulated refund. The PRD's payment is synchronous, so nothing is charged (section M).
- **The research catalogue:**
  - D5 uses overlapping Windows, which contradicts E1.
  - H20 contradicts itself under H21.
  - The formulas omit held Seats and Whole-booking-only status.
  - B4 uses a single request above the 10-Seat cap.
- **Brief memlog.** Its front matter and its success-criterion numbers are out of date.
- **Concurrency research.** Its appendix labels some references "high" that its memlog lists as unverified.

## I. Build order and risk handling
The brainstorm of 2026-10-27 proposed this. Lisa has confirmed tests in every story (2026-10-30), and the freeze, the work windows and the planning depth (2026-11-01). The token budget was dropped (2026-11-06).
- **Planning** is lean (PRD §10.3): the architecture covers the Core and the hooks that would force a Core rewrite; Core stories come in two batches (before about 5 November and before 17 November); only HTTPS and If-time 2 get epics.
- **Build:**
  - Start with the database engine, the schema and the capacity invariant.
  - Then build a thin end-to-end booking, so that an interruption always leaves a running app.
  - Each story includes its tests. The Administrator login and list come next.
- **Freeze:** feature cutoff 11 December, freeze 12–15 December; 9–11 December is buffer (Lisa, 2026-11-01).
- **Work windows:** 27 October to about 8 November, 17 November to 4 December, then buffer and the freeze.
- **Risk handling:**
  - Keep stories small.
  - Run mechanical tasks at lower effort.
  - Test concurrency, capacity, validation and SC1 in depth; give the rest breadth only.

## J. Seed data (decided by Lisa on 2026-11-01; see PRD §12 Q3)
- **Saunas:** Rauha 7, Löyly 10, Kajo 12 and Lumo 15 Seats (44 in total), filled in that order. The test catalogue's examples use these Capacities.
- **Prices:** NOK 250 per Seat including VAT, the same in every Window. Illustrative, in line with Oslo drop-in prices of NOK 250–270.
- **Opening hours and Windows:** every day 10:00–22:00 in Venue time, the same each day. Eight back-to-back Windows of 1 h 30 min start at 10:00, 11:30, 13:00, 14:30, 16:00, 17:30, 19:00 and 20:30; the last ends at 22:00. There is no changeover gap, so 352 Seats a day. The seed creates them from the run date through the Booking horizon, about 230 Windows. None touches the daylight-saving change (NFR-3).
- **Settings:** the FR-39 defaults.
- **Administrator:** `admin@saunaloyly.example`. The password is a documented local test value, chosen in the first Administrator story and written in the README (DR-5).
- **Sample Bookings:** a few, given as offsets from the run date, including one Window with 42 of 44 Seats booked and one fully booked. The exact list goes in the story.
- **Private sauna prices:** not set. They wait until §4.9 is planned. Oslo comparables range from NOK 1,125 to 2,900 for 6–8 seats.

## K. Test map: brief test IDs to PRD requirements
The brief addendum's test tables are unnumbered, so these IDs follow row order. "Core (Administrator)" means the case runs on Administrator accounts until Guest accounts exist.

| ID | Case (short) | FR | Phase |
|---|---|---|---|
| CT-1 | Two Guests hold the last Seat at once: exactly one Hold | FR-35 | If time 5 |
| CT-2 | Two Guests confirm the last Seat: exactly one Booking; the other is not charged and gets no email | FR-11 | Core |
| CT-3 | Seats left afterwards is 0, never negative; the Administrator sees one Booking | FR-11 | Core |
| CT-4 | The first Hold expires; the second Guest books | FR-35 | If time 5 |
| CT-5 | Payment after expiry with the Seat taken: no Booking, not charged (the brief says simulated refund; see section M) | FR-36 | If time 5 |
| IV-1 | Seat number zero, negative, fractional, not a number or above Seats left | FR-18 | Core |
| IV-2 | Date or Window malformed, unknown, outside the horizon or past the deadline | FR-18 | Core |
| IV-3 | Required field missing or unknown field sent | FR-18 | Core |
| IV-4 | Name or email empty, too long or malformed (the brief's "notes" field does not exist in the PRD) | FR-18 | Core |
| IV-5 | SQL, script or HTML never run or shown as markup | FR-18, FR-16 | Core |
| IV-6 | Invalid Administrator input: negative price or Capacity, Window ending before it starts | FR-18, FR-38 | Core (seed), If time 7 |
| IV-7 | A Guest sends an Administrator request: refused | FR-20 | Core |
| PW-1 | Account created or password changed: only a salted slow hash is stored | FR-19, FR-15 | Core |
| PW-2 | Weak password refused | FR-19, FR-37 | Core (Administrator), If time 6 |
| PW-3 | Strong password accepted and hashed | FR-19, FR-37 | Core (Administrator), If time 6 |
| PW-4 | No password readable; the same password gives different hashes | FR-19 | Core |
| PW-5 | A wrong password gives an error that does not reveal whether the email exists | FR-15, FR-37 | Core |
| PW-6 | After 5 failed sign-ins in a row for one email, further attempts are refused for 15 minutes, also with the correct password; a success resets the count; the refusal looks the same for unknown emails (added by the PRD) | FR-15, FR-37 | Core (Administrator), If time 6 |
| RB-1 | Administrator function without sign-in: refused, nothing changes | FR-20 | Core |
| RB-2 | Administrator function by a signed-in Guest: refused | FR-20, FR-37 | If time 6 |
| RB-3 | Administrator function by a signed-in Administrator: allowed | FR-20 | Core |
| RB-4 | Another Guest's Booking by account or by guessed reference or link: refused, existence not revealed | FR-20, FR-25 | Core (reference), If time 2 (link), If time 6 (account) |
| RB-5 | An account-less Guest uses their own link: allowed for that Booking only | FR-25 | If time 2 |
| RB-6 | A Guest account tries to change its own role: refused | FR-20, FR-37 | If time 6 |
| HT-1 | Plain HTTP is redirected; nothing is returned or changed over HTTP | FR-24 | If time 1 |
| HT-2 | Every HTTPS response carries Strict-Transport-Security | FR-24 | If time 1 |
| HT-3 | Session cookies are Secure and HttpOnly | FR-24 | If time 1 |
| HT-4 | Links in emails start with https:// | FR-24 | If time 1 |

## L. One-Sauna access (Vision)
Lisa moved one-Sauna access from Step 2 to Vision on 2026-10-30. These are the rules the PRD had worked out for it while it was an optional Step 2 mode (FR-50), kept for when it is picked up. Catalogue group G and H19 to H23 hold the cases, section B rows H21 and H23 the decisions, and PRD §12 Q15 the open questions.
- The Administrator turns the mode on; it is off by default.
- A Seat booking is placed whole in the first Sauna open for Seats, in the Fill order, that has room for all its Seats. If no Sauna has room, the request is refused for lack of room.
- Before the Send time, compaction moves whole Bookings only. INV-5 does not apply (FR-31), and a Whole-sauna booking (FR-29) requires that the Sauna holds no Booking. This needs stored Placement (section A).
- Guests may not move between Saunas, so they are told their Sauna, as an exception to FR-4. The Door-code email names the Booking's Sauna and gives only its codes (H19). For a Sauna without a self-service lock, it names the Sauna without codes (H22).
- Placement is frozen at the Send time, and F3's "no moves after the start" applies (FR-40). A Booking that would have to move after the Send time is cancelled with the remedy of FR-42, even when Seat capacity is not exceeded, and other Bookings are untouched. This follows the research recommendation; Lisa has not confirmed it.
- The mode cannot be turned on while any future Window has a Booking split across Saunas. Turning it off applies only to Windows whose Door-code email has not been sent (H23).

## M. Decision log
Decisions with their dates and who took them, kept here so that the PRD's requirements read without them.

### M.1 The reviewer round (Lisa, 2026-10-30)
Three reviewers read the draft on 2026-10-30 (`review-rubric.md`, `review-downstream.md`, `review-adversarial-rules.md` in the PRD folder). Lisa decided these points, with the alternative not taken. The review files hold the other findings.

| Topic | PRD position | Alternative not taken |
|---|---|---|
| WCAG in the Core | WCAG 2.2 AA, with one stated exception: 1.4.10 Reflow waits for the mobile layout (FR-23, FR-51). The legal minimum, WCAG 2.0 AA, is met once the 200 % test in FR-23 passes (changed 2026-11-06) | A simple one-column layout in the Core; or aim for 2.0 AA in the Core and 2.2 AA with FR-51 |
| Payment model | Synchronous in every phase. A late payment books or charges nothing, so CT-5 becomes "not charged" (FR-6, FR-36) | Charge before the check, with an immediate refund; or an asynchronous model like a real card flow, with refunds and out-of-order confirmations |
| Emails a Guest sees | A Guest sees an email on the page of the action that sent it. The resend and remedy emails are visible only in the Outbox, because showing them would give access to a Booking (FR-17) | The Manage page also lists every email about the Booking; or no change, with only the Outbox |
| Store-level refusal (FR-10) | The data store refuses over-capacity writes in every phase | Core only, with serialised requests as the guarantee afterwards |
| "Latest" (D3, Overbooking fallback) | By Entry time, and only Seat bookings lose. A Whole-sauna booking is cancelled only when its own Sauna is Blocked (D4) | The most recently created Booking of any kind |
| What the examiner installs | Python with uv, Node.js and Docker, with PostgreSQL in a container (NFR-1, Q4; changed by Lisa on 2026-11-03); since 2026-11-19 Docker Compose runs the whole platform (NFR-1) | Python with uv and Node.js only, with SQLite as a file (the position of 2026-11-01) |
| Gradual opening and Seat capacity (Step 2) | Seat capacity counts every Sauna that may open, up to the maximum. Opening decides only the Door codes. Turning the mode on, or lowering the maximum, is refused if a future Window would exceed the new capacity (FR-50) | Keep the glossary as it was, which made a second Sauna impossible to open; or move Gradual opening to Vision |
| Door codes after the Send time | One rule: when a Sauna becomes open for Seats, every Seat booker gets an extra email with its codes. When it stops being open, they get the correction email. The Send time lies between the Cutoff and the Window start (FR-47, FR-48) | Keep the narrow rules (lifted Block and Gradual opening only) and list the gaps as known limits |
| Time arithmetic | Offsets are elapsed time. The Release time is a clock time on the Window's start date. A Window belongs to its start date. No Window starts or ends in a skipped or repeated hour (NFR-3) | Leave it to the architecture |
| Hold limits and Whole-sauna bookings | One Hold per browser session per Window, resized in one step. A failed payment keeps the Hold. A Whole-sauna booking has no Hold and the review page says so (FR-35, FR-29) | A Whole-sauna Hold of 10 minutes that counts in Seat capacity |
| What the Guest is told about a Hold | Nothing. No page or email mentions it or shows a time limit. Other Guests see held Seats as taken (FR-35) | A fixed clock time ("We're holding 2 seats for you until 15:42") with no timer. It is more honest to the Guest, but it is a time-limit cue next to NFR-9 |
| Simulation visible to the Guest | The pay step and every payment email say "Simulated payment: no money moves". The "test switch" is a start-up setting from a git-ignored file, off by default, never reachable through the API (§3, FR-6) | No notice on the website |
| Move to a Sauna with another price | Refused with the reason. The Guest cancels and books again (FR-33) | Charge or refund the difference |
| Emails | Plain text. One table of emails in §7. Every Change sends a confirmation | Simple HTML in the §6 look |
| UX scope for this round | Every Core page in full, the places where If-time features plug in, and the flows of §4.8 to §4.12 (§7) | Core only |
| Creating Windows (If time 7) | One at a time. The seed supplies the standard programme. A daily pattern over a period of dates goes to Vision (FR-38) | The Administrator creates Windows from a daily pattern over a period |
| Guest accounts (If time 6) | Sign-up and password reset go by emailed links (Outbox). A signed-in Guest books with the account's email (FR-37) | As chosen, but password reset by a command only, as for Administrators |

### M.2 Decided questions from PRD §12
Moved from PRD §12 on 2026-11-19, with their original numbers and full text. PRD §12.2 gives the one-line answers.

- **Q2.** **How is "intuitive" verified, now that the informal three-person test is dropped?** Decided 2026-11-05 (Lisa): it has no separate measure. FR-22 and FR-23 are the only checks.
- **Q3.** **Seed data.** Decided 2026-11-01 (Lisa); the values are in addendum J.
   - The Saunas are Rauha 7, Löyly 10, Kajo 12 and Lumo 15 Seats, 44 in total, filled in that order.
   - The price is NOK 250 per Seat including VAT, the same in every Window (FR-26). It is illustrative (§9).
   - The Venue is open every day 10:00–22:00, with eight back-to-back Windows of 1 h 30 min starting at 10:00, 11:30, 13:00, 14:30, 16:00, 17:30, 19:00 and 20:30, and no changeover gap. Q1 therefore applies to Door codes in Step 2.
   - Private sauna prices are not set; they wait until §4.9 is planned.
- **Q4.** **Database engine.** Decided 2026-11-03 (Lisa): PostgreSQL, run by Docker as a container started from the README (Docker running PostgreSQL confirmed by Lisa, 2026-11-03). This replaces the decision of 2026-11-01 (SQLite in WAL mode with `BEGIN IMMEDIATE`), which was based on a spike of the Core case only. The reason for the change is not recorded. Consequences:
   - The race test of FR-11 and the parallel tests of FR-32 now meet real multi-writer contention, against the same kind of data store the platform uses (NFR-6).
   - The examiner installs Docker (NFR-1). The README starts the compose stack, which pins the PostgreSQL major version (`postgres:18`).
   - The mechanism is a conditional update under Read Committed, with the Windows locked in start-time order (Q14) and a bounded retry on 40001/40P01 (FR-14, addendum A).
   - The SQLite spike no longer applies. The store-level refusal of FR-10 (CHECK constraint and trigger) is re-proven on PostgreSQL, for the Core first and later for Whole-sauna bookings and Blocks (addendum A).
   - The architecture keeps the SQL plain and the data access in one layer.
   - The analysis of 2026-11-02 (the cost of switching later) is superseded by this decision: PostgreSQL is chosen from the Core, so no later switch is planned. Its warning still holds: every write unit locks the Windows it touches in a fixed order, in one function of the data layer, because code written for a database-wide lock can race under Read Committed.
- **Q5.** **Stored or derived Placement.** Decided in the architecture (AD-6): Placement is derived, never stored, as the research recommends. The model-based test proves it (FR-31).
- **Q6.** **Order of If-time items 3 to 6.** Decided 2026-11-01 (Lisa), after backcasting from 15 December (`backcasting-2026-11-01.md`): the likely v1 is the Core plus HTTPS, because the Administrator sign-in, booking list and Outbox are in the Core. Items 3 to 6 are probably out of reach, so their order is decided when If-time 2 is merged. Whatever is not reached is reported as not delivered (DR-2). Updated 2026-11-19 (Lisa): item 3 (§4.9) is planned and stays third (§10.1). The order of items 4 to 6 is decided when If-time 3 is merged.
- **Q7.** **Administrator cancellation of a single Booking.** Decided 2026-11-05 (Lisa): not in the Core, so the Booking list stays read-only. It is the only way some late-cancellation cases in the catalogue can arise, so those cases do not occur in the Core.
- **Q10.** **Trademark.** Decided 2026-10-31 (Lisa): keep "Saunalöyly". A check of "Löyly" found filed or registered marks in Australia, Canada, Denmark, the EU, Finland, the UK and the US (counts only; owners, classes and the Norwegian register were not checked), but the Venue is fictional and not used in trade. If the platform is ever used commercially, check the owners and classes (43 and 44) and rename if needed.
- **Q14.** **Lock unit.** Decided in the architecture (AD-3): the Window is the lock unit, and several Windows are locked in id (start-time) order. A spike on 2026-11-03 found this sufficient for Seat bookings, Whole-sauna bookings and Blocks (addendum A). The parallel tests of FR-11 prove it. The tests of FR-32 run when Whole-sauna booking is built.
- **Q17.** **Coach proposals from the brainstorm.** Decided 2026-11-06 (Lisa): the token budget per story is dropped. Lisa confirmed tests in every story (NFR-6) on 2026-10-30, and the freeze (§8.2) and the planning depth (§10.3) on 2026-11-01.

### M.3 Decisions dated in the requirement text
On 2026-11-19 these dates and names were taken out of the FR text (PRD §4 and `appendix-fr-34-51.md`). The requirement stands in the FR; this table records who decided it and when.

| Where | Requirement | By | Date |
|---|---|---|---|
| FR-3 | The total is shown once, not per Window, for the chosen number and visible for the chosen Window | Lisa | 2026-11-05 |
| FR-5 | Details and Review are two separate pages | Lisa | 2026-11-05 |
| FR-5 | the Guest's name and email | Lisa | 2026-11-06 |
| FR-5 | Until §4.8 is built, the terms state that a Booking cannot be changed or refunded, with no other route offered | Lisa | 2026-11-05 |
| FR-6 | The pay step, and every email that mentions a payment, carry the plain note "Simulated payment: no money moves" | Lisa | 2026-10-30 |
| FR-6 | The Simulated payment is synchronous in every phase | — | 2026-10-30 |
| FR-6 | Going back from the confirmation page never reaches a page that can pay again: the Guest sees the confirmation | Lisa | 2026-11-06 |
| FR-8 | the Venue's identity and contact details | Lisa | 2026-11-06 |
| FR-8 | "Keep your booking reference and give it at reception when you arrive." | Lisa | 2026-11-05 |
| §4.3 | In every phase, the data store itself refuses a write that would exceed it, as the brief requires (confirmed for every phase on 2026-10-30) | — | 2026-10-27 |
| FR-22 | Every Core page also works without horizontal scrolling at window widths from 1024 px, which covers a laptop with display scaling | Lisa | 2026-11-06 |
| FR-23 | Every Core page meets WCAG 2.2 level AA, with one stated exception: success criterion 1.4.10 Reflow (content at 320 CSS pixels wide without two-way scrolling) is met only once the mobile layout exists (FR-51), which comes last in Step 2 | Lisa | 2026-10-30 |
| FR-23 | The Core meets it once the 200 % test below passes, because 1.4.4 Resize text is part of it | Lisa | 2026-11-06 |
| FR-26 | A move costs nothing extra, because the price per Seat is the same in every Window in v1 | Lisa | 2026-10-30 |
| §4.1 | Landing offers Book seats and, once §4.9 is built, Book private sauna directly under it as two equal choices of the same look; this replaces "one main action", written for the Core, and follows the brief ("The guest first chooses Individual seats or Private sauna") | Lisa | 2026-11-25 |
| FR-1.5 | The Private sauna page shows each Sauna with the same image and a longer description of one or two sentences; the one line stays on Landing | Lisa | 2026-11-25 |
| FR-29 | Once a Window has started, Seat bookers may already be sitting in any Sauna open for Seats; this is the v1 counterpart of H12 | Lisa | 2026-10-30 |
| FR-21 | The session cookie is also set when a Guest opens a Manage link (architecture AD-28) | Lisa | 2026-11-19 |
| FR-24 | On `localhost`, browsers send Secure cookies over plain HTTP anyway, so the local test checks the cookie attributes (architecture AD-27) | Lisa | 2026-11-19 |
| FR-27 | The Voucher is part of the Change's confirmation email, so the Change sends one email | Lisa | 2026-11-19 |
| FR-28 | A returned Voucher keeps the earliest expiry of the Vouchers used, but never less than 30 days after the cancellation (replaces the assumption) | Lisa | 2026-11-19 |
| FR-33 | A move to a Sauna with a different price is refused with the reason, and the Guest can cancel and book again | Lisa | 2026-10-30 |
| FR-33 | The Voucher choice covers the full price paid and is valid for one year, also when part was paid with a Voucher | Lisa | 2026-11-19 |
| FR-3 | If no Window on the date has room, the nearest Windows with room come from the same day first, then the following days, at most three (replaces the assumption) | Lisa | 2026-12-11 |
| FR-5 | The name is 1–100 characters, and the email at most 254 characters (replaces the assumption) | Lisa | 2026-12-11 |
| FR-15 | Sign-in is refused for 15 minutes after 5 failed attempts; these are the final values, not starting values (replaces the assumption) | Lisa | 2026-12-11 |
| FR-22 | "Laptop screen" means 1366×768 and 1920×1080 (replaces the assumption) | Lisa | 2026-12-11 |
| FR-27 | A Voucher is worth the price paid for the Seats given up (replaces the assumption) | Lisa | 2026-12-11 |
| FR-28 | A Voucher can be used in part and combined with Simulated payment (replaces the assumption) | Lisa | 2026-12-11 |
| FR-33 | A move keeps the same Sauna unless the Guest picks another one (replaces the assumption) | Lisa | 2026-12-11 |
| NFR-3 | A Window keeps its local clock times when daylight saving time starts or ends (replaces the assumption) | Lisa | 2026-12-11 |
| NFR-8 | Dependencies are checked for vulnerabilities at the code freeze (replaces the assumption) | Lisa | 2026-12-11 |
| NFR-1 | Docker runs the whole platform (data store, backend, frontend, Caddy proxy) with one command, and one more command runs all tests (replaces the assumption; architecture AD-17, AD-27, following `technology.md`) | Lisa | 2026-11-19 |
| §4.7 | HTTPS ends at the Caddy proxy; behind it, traffic stays on the machine's internal network (architecture AD-27). FR-24's local test checks that a plain-HTTP request carrying the cookie is only redirected | Lisa | 2026-11-19 |
| NFR-1 | Run-time services only: the first build downloads public images and packages; Playwright's Chromium comes through uv; two one-time preparation commands come before the test command | Lisa | 2026-11-19 |
| §7 | A Change email carries no Manage link; it says the link in the confirmation email still works. Only the confirmation and a split-off Booking's email carry a Manage link (architecture AD-28) | Lisa | 2026-11-19 |
| FR-35 (appendix) | Other Guests see held Seats as taken, with no comment | Lisa | 2026-10-30 |
| FR-38 (appendix) | The seed supplies the standard programme (FR-13), and v1 has no recurring schedule | Lisa | 2026-10-30 |
| FR-39 (appendix) | A change that sets the Booking horizon to more than 1 month is refused | Lisa | 2026-11-03 |
| FR-40 (appendix) | A Whole-sauna booking never loses its place this way | — | 2026-10-30 |
| FR-40 (appendix) | In this PRD that happens only in Vision, under one-Sauna access and for heating (this reading of F3 confirmed) | Lisa | 2026-10-30 |
| FR-41 (appendix) | Release is therefore never skipped for that reason | Lisa | 2026-10-31 |
