---
name: 'Saunalöyly Booking Platform'
type: architecture-spine
purpose: build-substrate
altitude: feature
paradigm: 'Layered (api → services → db) around a database-enforced invariant kernel'
scope: 'v1 as planned: the Core in full (PRD §4.1–4.6) plus If-time 1–3 in that order (PRD §10.1, 2026-11-19): HTTPS (§4.7), Change Seats or take a Voucher (§4.8) and Whole-sauna booking (§4.9). Later phases only where a choice made now would otherwise force a rewrite (PRD §10.3)'
status: final
created: '2026-11-03'
updated: '2026-12-09'
binds: [FR-1..FR-33, NFR-1..NFR-11, DR-1..DR-5; shape-only for FR-34..FR-42]
sources:
  - .docs/planning-artifacts/prds/prd-booking-platform-2026-10-29/prd.md
  - .docs/planning-artifacts/prds/prd-booking-platform-2026-10-29/addendum.md
  - src/booking_platform/ and tests/ (Core slice, 2026-11-03)
  - .logs/lisa-larsen/issues.md
  - .docs/planning-artifacts/architecture/technology.md (proxy and frontend rows, Lisa 2026-11-19)
companions: []
---

# Architecture Spine: Saunalöyly Booking Platform

## Design Paradigm

**Layered, around a database-enforced invariant kernel.** Three backend layers with one direction of dependency, and PostgreSQL as the final word on capacity. Caddy is the only public entry. Behind it, a Next.js frontend and the FastAPI backend run as separate services, and the frontend knows the platform only through the HTTP API (as in `technology.md`).

| Layer | Lives in | Owns |
| --- | --- | --- |
| proxy | `Caddyfile` | The only public entry: TLS, the HTTP redirect, response headers; `/api` and `/api/*` to the backend, everything else to the frontend (AD-27) |
| frontend | `frontend/` (Next.js) | Pages, page copy, UX checks (never authoritative) (AD-17) |
| api | `src/booking_platform/api/` | HTTP: routing, Pydantic shape validation, role check, the code → status table |
| services | `src/booking_platform/services/` | Application rules, one transaction per user action, email text, catch-up |
| db | `src/booking_platform/db/` + `migrations/` | All SQL, pool, `run()` with retry, `lock_windows()`, translating store refusals; the schema enforces capacity and Placement |
| config | `src/booking_platform/config.py` | Leaf module: deployment settings and test switches; importable by every layer |

```mermaid
flowchart LR
  B[Browser] -->|"Core: HTTP :8000; from FR-24: HTTPS :8443"| PX["proxy (Caddy)"]
  PX -->|"/api, /api/*"| API[api]
  PX -->|"everything else"| FE["frontend (Next.js)"]
  FE -.->|"public GETs only, API_INTERNAL_URL"| API
  API --> SVC[services]
  SVC --> DB[db]
  DB --> PG[("PostgreSQL: CHECK, triggers, deferred verify")]
  API -.-> CFG["config (leaf)"]
  SVC -.-> CFG
  DB -.-> CFG
```

## Invariants & Rules

### AD-1: Dependencies point one way, and so do refusals [ADOPTED]

- **Binds:** all backend code
- **Prevents:** rules scattered across routes, SQL in routes, and each story inventing its own error class and constraint mapping.
- **Rule:** `api` imports `services`, `services` imports `db`, and all three may import `config`. `db` imports nothing above it. SQL text appears only in `db/` and `migrations/`. `api` holds no business rule and never opens a connection. Every refusal is one exception type, `services.errors.Refused(code, **facts)`:
  - `services` raises it;
  - `db` translates store errors into it by constraint name. Every refusal a store trigger raises names itself (`RAISE … USING ERRCODE = '23514', CONSTRAINT = '<name>'`), and `db` maps by that name, at COMMIT too. An unnamed or unmapped store error is a 500, never a refusal, and its store text never reaches `message`;
  - `api/errors.py` maps codes to HTTP status (AD-16).

### AD-2: The store is the last word on capacity [ADOPTED]

- **Binds:** FR-10, FR-11, FR-12, FR-29, FR-31, FR-32, FR-35, FR-40, FR-41; every table that changes Seat capacity, Seats booked or Seats held
- **Prevents:** a capacity rule that holds only when the application is used correctly.
- **Rule:** capacity and Placement rules are enforced in PostgreSQL by:
  - the counters `windows.seat_capacity`, `booked` and `held`;
  - `CHECK booked_within_capacity`;
  - the recompute triggers;
  - the deferred `verify_window`.

  Any new table or column that changes these numbers gets the same parts: a BEFORE trigger that locks the Window, an AFTER trigger that recomputes, inclusion in `verify_window`, a bypass test that writes around the API, and an entry in the test harness's `MUTATIONS`. The story that adds a store rule also adds its `MUTATIONS` entry and the bypass test that turns red under it. Python may check the same rule first to give a better message, but never instead of the store. Rules that do not touch capacity (Booking horizon, Booking deadline, Cutoff, throttle, one-time keys) are decided and refused in `services`. The SQL helpers that compute them and the defensive CHECKs already in `0001` stay, and more may be added.

### AD-3: One user action = one transaction, Windows locked first [ADOPTED]

- **Binds:** every state-changing service action
- **Prevents:** partial writes (FR-14 "nothing written"), deadlocks from inconsistent lock order, and refusals that roll back the record they must keep.
- **Rule:** each action runs inside exactly one `db.run(work)`.
  - **Locking:** an action that reads before it writes, or writes more than one statement, calls `db.lock_windows(c, ids)` with every Window it can touch before its first write. Several Windows are locked in id order inside that function. A single-statement write may rely on the BEFORE lock triggers.
  - **Scope:** everything the action produces is written in that transaction: Booking, payment record, Outbox email, one-time-key outcome and session change.
  - **Refusals:** a refusal that must keep a record (a sign-in failure, for example) is returned from `work`, so the transaction commits, and is raised after `db.run` returns. Only refusals that write nothing are raised inside `work`.
  - **Booking-scoped actions:** an action that starts from an existing Booking (cancel, move) reads its `window_id` without a lock, calls `lock_windows` with that Window and any target, then re-reads the Booking (`FOR NO KEY UPDATE`). If `window_id` changed, it raises the retryable conflict and `db.run` starts it again. No row lock is taken before `lock_windows`, and time rules are judged only on the re-read.
  - **Waits:** no Window lock is held across a wait: network calls, sleeps, password hashing, or anything outside the process.
  - **Retry:** temporary conflicts (40001, 40P01) are retried only by `db.run`. The only retry inside services is the Booking-reference claim (AD-20).
  - **Isolation:** `db.run` runs every transaction at READ COMMITTED, set explicitly on the pool. The read-lock-re-read above, AD-9's key read and AD-30's conditional spend rely on each statement after the lock seeing every earlier commit. No story raises the level.

### AD-4: Time comes from the store; Venue rules live in `settings`; reads never write [ADOPTED]

- **Binds:** NFR-3, NFR-11, FR-13, FR-21, FR-39; Booking horizon, Booking deadline, Cutoff, Hold expiry, Release time, throttle, session expiry, retention, remedy limit
- **Prevents:** a rule judged on two clocks or with two different edges, a value hard-coded in three places, and GET requests that take Window locks.
- **Rule:**
  - **Clock:** every time rule reads `app_now()` inside the transaction, after the lock. Python never uses `datetime.now()` for a rule, and neither the browser clock nor the Next.js server clock decides one.
  - **Values:** every Venue rule value (Booking horizon, Booking deadline, Cutoffs, Release time, `venue_tz`) is a column of the `settings` row, with the PRD default. The Booking horizon is added in the Core.
  - **Predicates:** each time-rule predicate is one SQL function (`booking_deadline(wid)`, `within_horizon(wid)`, `venue_date(wid)` …). The listing and the action both call it. `window_started(wid)` (`app_now() >= lower(during)`) is the only started test; `already_started` and `whole_bookable` both call it.
  - **Cutoffs:** each Booking stores its own `cutoff` (an interval before the Window starts), copied from the `settings` Cutoff for its kind (`cutoff_seats` 12 h, `cutoff_whole` 72 h, each with `CHECK >= interval '2 hours'`) when it is created and kept on a move or split. `change_allowed(booking_id)` (`app_now() < lower(during) - cutoff`) is the one Cutoff predicate, so a changed setting applies only to new Bookings (FR-39). The §4.8 migration adds `settings.cutoff_seats` and `bookings.cutoff interval NOT NULL`, filled from `cutoff_seats` (every Booking is a Seat booking then); the §4.9 migration adds `settings.cutoff_whole`.
  - **Venue dates:** a cast of a `timestamptz` to `date` or `time` without `AT TIME ZONE settings.venue_tz` is forbidden. The pool sets `TimeZone = 'UTC'`.
  - **No jobs:** there are no background jobs or timers. A due effect is evaluated as a condition when it is read. For example, the booking list masks a Guest who is past retention.
  - **Catch-up:** effects are materialised only at startup or by a write that touches the row, through one function per effect in `services/catchup.py`.
  - **Reads never write:** GET endpoints never write, with two exceptions. `windows.ensure_generated()` runs before Window listings: it inserts only new Windows, after the stored high-water mark `settings.windows_generated_through`, and under an advisory lock. The sliding touch of a session's expiry (AD-8) and of a grant's `last_used_at` (AD-28) is one autocommit statement outside every action transaction; no action writes `sessions` or `manage_grants` before `lock_windows`.
  - **Test clock:** tests move the clock only by writing `clock.off` directly.

### AD-5: Seats left is read from the rows [ADOPTED]

- **Binds:** FR-3, FR-12, FR-16, FR-35
- **Prevents:** the Guest and Administrator lists showing different numbers, and a stale counter hiding a release or an expired Hold.
- **Rule:** every Seats left, Seats booked and Seat capacity shown anywhere comes from the SQL functions `seats_left()`, `window_booked_seats()` and `window_open_capacity()`. It never comes from the stored counters, and it is never computed in Python or in the frontend.

### AD-6: Placement is derived, never stored [ADOPTED]

- **Binds:** FR-4, FR-29, FR-30, FR-31, FR-40, FR-41
- **Prevents:** Seats tied to a Sauna, which would turn Whole-sauna bookings, Blocks and Fill-order changes into rewrites.
- **Rule:** a Sauna reference exists only on Whole-sauna bookings, Blocks and Whole-booking-only marks. A Seat booking carries a Window and a Seat count, never a Sauna (AD-23). Placement is computed when it is read. A nullable "placed in Sauna" column is added only if one-Sauna access (Vision) is built.

### AD-7: Bookings are never deleted [ADOPTED]

- **Binds:** FR-16, FR-26, FR-40, FR-42
- **Prevents:** a cancellation path that deletes rows, which loses history and breaks the Overbooking fallback.
- **Rule:** migration `0006` makes these changes (corrected 2026-11-20: `0002` to `0005` were taken by Stories 1.1 to 1.4, so Story 1.5 took the next free number):
  - it adds `bookings.status` (`active` | `cancelled`);
  - it adds `entry_time` (default `app_now()`; kept apart from `created_at`, the time of booking);
  - it makes `window_booked_seats()` count only active rows;
  - it restricts the `bookings` triggers to `INSERT`, `DELETE` and `UPDATE OF window_id, seats, status`.

  A cancellation sets the status in the same transaction as its cause, and records it as AD-29 says. A Change is a history row (from If-time 2, AD-29), never a third status. History rows are written only by `services`, in the Change's transaction, never by a trigger. A Whole-sauna move leaves `entry_time` unchanged; it is used only by the Overbooking fallback for Seat bookings. A Block that would leave too little capacity first makes room in its own transaction (FR-40 D3 order) and then inserts the Block. The store keeps refusing an over-capacity Block.

### AD-8: Sessions are server-side rows with hashed tokens [ADOPTED]

- **Binds:** FR-8, FR-15, FR-20, FR-24, FR-25, FR-35, FR-37; later remedy and account tokens (FR-37, FR-42)
- **Prevents:** a sign-out that does not revoke, client-chosen identities, lost-response double bookings, and each feature inventing its own token storage.
- **Rule:**
  - **Storage:** one `sessions` table holds anonymous and signed-in browsers, with a role per row. The cookie holds a 256-bit random token: HttpOnly, `SameSite=Strict`, `Path=/`, and `Secure` whenever `BP_HTTPS` is on (AD-27). The store keeps only the SHA-256 hash of the token.
  - **References:** everything references `sessions.id`. The foreign keys from `bookings` and `holds` are `ON DELETE SET NULL`, and the one from `idempotency_keys` is `CASCADE`. The slice's client-supplied `session_id` is replaced.
  - **Creation:** the frontend calls `POST /api/session` when a Guest opens Book seats or an Administrator opens Sign-in, and after a `401 no_session` during a booking; `POST /api/manage/open` (AD-28) also creates one. No other page load creates a session, so Landing, Terms and Privacy notice set no cookie (FR-21; the PRD's cookie sentence adds opening a Manage link). That call creates an anonymous session, or returns the existing one if it is still valid. A Guest write without a session gets `401 no_session`.
  - **Lifetimes:** anonymous sessions last 24 h, sliding on every request. An Administrator session lasts 2 minutes from the last Administrator request; other requests in the same browser never extend it (Lisa, 2026-12-30). The Administrator pages report pointer, key, scroll and touch input with `GET /api/admin/me`, and `POST /api/admin/leave` when they are closed or left, which cuts what is left to at most 30 seconds unless another Administrator tab answers. `GET /api/admin/time-left` and `leave` extend nothing. The server alone decides, on `app_now()`; the browser only reports and warns.
  - **Sign-in and sign-out:** sign-in rotates the token on the same row and sets its role, so the row id never changes. Sign-out deletes the row and, by cascade, its Manage grants. Expired rows are purged at startup.
  - **CSRF:** every state-changing request must carry a JSON body and be same-origin: its `Origin` equals the base URL's origin, or, without `Origin`, it carries `Sec-Fetch-Site: same-origin`. It is never compared with `Host` (AD-27). Anything else is `403 cross_origin`, and no switch turns the check off. There are no CSRF tokens.
  - **Manage access:** a Manage-link grant (AD-28) is a row tied to the session, never a second cookie. The Administrator role never implies a grant, and a grant never implies a role, so both can exist in one browser.
  - **Link tokens:** every token carried in a link (Manage now; remedy, account confirmation and reset later) has at least 128 random bits, lives in `access_tokens` as a SHA-256 hash only (AD-28), and an invalid token gets the same response as an unknown one. Codes that people type (Vouchers, later Gift cards) follow AD-30 instead.

### AD-9: Repeated submits return the first outcome [ADOPTED]

- **Binds:** FR-6, FR-7, FR-25, FR-26, FR-27, FR-28, FR-29, FR-33
- **Prevents:** a double click creating two Bookings, charges or Changes, a paying Guest seeing an error, a failed payment that can never be retried, and a repeat answered from a Booking that a later Change has altered.
- **Rule:** every confirming request carries an `Idempotency-Key` UUID made by the frontend.
  - **Booking keys:** made when the Guest reaches the review page and reused for every retry until the booking is paid. The key lives with the draft in `sessionStorage` (`draft:seats`, `draft:whole`), so a reload in the same tab keeps it. After `409 invalid_key` the frontend never makes a new booking key on its own.
  - **Change keys:** made when a confirming step on the Manage page opens, in the slot `draft:change:<reference>:<action>`. The slot is deleted on success, on any refusal other than `503 try_again`, and when the Guest leaves the step; a reload of the same step reuses it. After `409 invalid_key` or `409 booking_changed` the Manage page reloads the Booking and opens a fresh step with a new key.
  - **Table:** `idempotency_keys(key UNIQUE, session_id, endpoint, request_hash, booking_id, change_id)`, with exactly one of `booking_id` and `change_id` set. `request_hash` is SHA-256 of the canonical outcome-defining fields (kind, Window, Seats, Sauna, Voucher part, reference, action, target Window, target Sauna, remedy, `version`), never of name, email or Voucher code. Ids and hashes only, never personal data.
  - **Order:** the key is read as the first statement after `lock_windows` (for a Change, after the Booking re-read).
  - **Repeats:** a known key from the same session with the same `endpoint` and `request_hash` writes nothing and returns the first outcome: the emails that action sent, read by id (AD-12), plus the Booking as it is now in the AD-23 serializer. Any other known key is `409 invalid_key`. A repeat never compares the request with the current Booking or Change row.
  - **What is stored:** only a success is stored. A refusal or a failed payment stores nothing, so the retry runs again.

### AD-10: Administrator access is decided at the router [ADOPTED]

- **Binds:** FR-16, FR-17, FR-20, IV-7, RB-1 to RB-4
- **Prevents:** an Administrator endpoint that someone forgot to protect, and API typos that answer with a page.
- **Rule:** every Administrator endpoint is under `/api/admin/`, on one router whose dependency requires an Administrator session.
  - Anonymous callers get 401, and non-Administrators get 403. Neither changes anything.
  - Asking for something that is not the caller's answers exactly like something that does not exist (404).
  - Any unknown `/api` or `/api/*` path returns the JSON 404 envelope and never a page; Caddy sends both to the backend (AD-27). One exception handler on Starlette's `HTTPException` turns its 404 and 405 into `404 not_found` in the envelope.
  - The app and every router set `redirect_slashes=False`, and no path ends in a slash, so the backend never redirects; a slash variant is the JSON 404. The backend never builds an absolute URL from the request (links come from `BP_BASE_URL`, AD-12).
  - `/health` becomes `/api/health`.

### AD-11: Sign-in is throttled per email, serialised in the store [ADOPTED]

- **Binds:** FR-15, FR-19, FR-37, PW-1 to PW-6
- **Prevents:** a throttle that resets on restart, reveals whether an account exists, or lets parallel guesses slip through.
- **Rule:**
  - **Throttle table:** `sign_in_throttle(email_lower PRIMARY KEY, failures, locked_until)`, with no foreign key to accounts.
  - **Order:** each sign-in first upserts and locks its row (`FOR UPDATE`), then decides. Thresholds follow FR-15.
  - **Refusals:** a refusal is the same 401 and message as a wrong password, and it is recorded by returning it from `work` (AD-3).
  - **Passwords:** Argon2id, with the `argon2-cffi` defaults in PHC format, rehashed at sign-in when the parameters change.
  - **Password rules:** FR-19 is checked in one service function, used by the seed, `create-admin` and later sign-up. The common-password list is a data file in the package.

### AD-12: Email is written only through the Outbox service [ADOPTED]

- **Binds:** FR-1, FR-5, FR-8, FR-17, FR-21, every email in PRD §7
- **Prevents:** emails sent outside the action's transaction, a confirmation page that cannot find its email, and terms or links that drift between page and email.
- **Rule:**
  - **Sending:** `services.outbox.send(c, to, subject, body, *, booking_id=None, change_id=None)` is the only sender. It is called inside the action's transaction and returns the email id. Every email a Change sends carries its `change_id` (`outbox_emails.change_id`, FK `booking_changes`), so a repeat (AD-9) returns exactly those emails.
  - **Format:** bodies are plain English text, built in `services`.
  - **Links:** links are absolute, built from the configured base URL, which starts with `https://` whenever `BP_HTTPS` is on (FR-24, HT-4). Paths and anchors are constants in `config.links`. A Manage link is `<base>/manage#t=<token>` (AD-28); no token ever goes in a path or query string. Only an email that comes with a new token carries a Manage link (the confirmation and the split-off Booking's email).
  - **Shared text:** text that appears both on a page and in an email (the booking terms, "what happens next") lives once in `content/`, and both the frontend build and `services` read it from there (format and copy step in AD-17). Text that differs by kind has one file per kind (`terms-seats`, `terms-whole`), and both select it by the Booking's `kind`.
  - **UI word:** all text that people read, in `content/`, email bodies and the frontend, says "session" for a Window (PRD §3). Code, API fields and the store keep Window.
  - **Guest read:** a Guest sees an email only with the action that sent it. The confirmation read `GET /api/bookings/{reference}/confirmation` is checked against the paying session (404 otherwise) and returns the Booking facts plus the stored email; the frontend route is `/confirmation/[reference]`. Each Change returns its emails in its own response (AD-29 lists them); the Manage page read never returns an email (AD-28).
  - **Administrator read:** only the Administrator API lists the Outbox.
  - **Retention:** retention clears the recipient and body of emails linked to an anonymised Booking.

### AD-13: Payment is one synchronous function in the same transaction [ADOPTED]

- **Binds:** FR-6, FR-7, FR-28, FR-36, NFR-4
- **Prevents:** a charge without a Booking, a Booking without a charge, two different "total paid" figures, and floating-point money.
- **Rule:**
  - **Money:** amounts are an integer number of øre (NOK including VAT) everywhere.
  - **Booking value:** `bookings.total_ore` and `price_per_seat_ore` are the Booking's value. They are what every page and email shows, and they are never recomputed from current prices. The one recomputation: a Change that alters a Seat booking's Seats sets `total_ore = seats × price_per_seat_ore` of that same Booking (AD-29).
  - **Payments:** `payments(booking_id, direction, method, amount_ore, voucher_id)` rows record how the value was funded and returned. `direction` is `charge` or `refund`, `method` is `card` or `voucher`, `amount_ore > 0`, and `voucher_id` is set exactly when `method = 'voucher'`. Only refunds and the audit read them.
  - **Charging:** `services.payment.charge()` decides the card part's outcome before `lock_windows` and writes its row after the lock, in the same transaction. A Voucher part is spent after the lock by AD-30. When the Voucher covers the whole total, `charge()` is not called and no card row is written.
  - **Refunds:** AD-31.

### AD-14: Test switches are a startup file read at fixed seams [ADOPTED]

- **Binds:** FR-7, FR-14, FR-36, FR-49, NFR-1, the Test switch in the glossary
- **Prevents:** switches reachable through the API, test hooks scattered through the code, switches that block startup, and a fresh clone that cannot start because the switch file is missing.
- **Rule:** the switch file's path is `BP_TEST_SWITCHES` (default `<ROOT>/config/test-switches.toml`, AD-22; git-ignored); `config/test-switches.example.toml` (all switches off) is committed. A missing file, or a path that is not a regular file, means all switches off; a file that exists but cannot be read or parsed stops startup with one line naming it. The file is read once at startup into a frozen object in `config`. Switches are read only at named seams:
  - `payment.charge`: `payment = "ok" | "fail" | "hold"`. With `hold`, the charge raises before anything is written, and the action returns `409 payment_pending`. The test then moves the clock and resubmits with the same key.
  - `db.run`: `force_conflict` raises a real rollback after `work` has written. It applies only to runs made for an HTTP request, never to migrations, seeding or startup catch-up.
  - Later, the lock simulator.

  No endpoint reads or changes a switch. Compose mounts the **directory** `${SWITCHES_DIR:-./config}` read-only at `/app/config` (the folder always exists, because it holds the committed example), so a fresh clone starts with every switch off and no file or folder is created. The examiner uses a switch by copying the example to `config/test-switches.toml`, editing it and running `docker compose restart backend` (README). The API layer writes its own temporary file and points `BP_TEST_SWITCHES` at it. The e2e fixture sets `SWITCHES_DIR` to its own temporary directory (mode `0755`, file `0644`), and changes a switch by rewriting the file there and restarting `backend` through its compose helper, then waiting for health (AD-27 Tests). No test writes the working tree's file. The trigger-based FR-14 test that produces a real 40001 stays alongside.

### AD-15: The schema changes only through numbered SQL migrations [ADOPTED]

- **Binds:** `migrations/`, DR-4
- **Prevents:** conflicting schema edits, skipped migrations, migrations that hold reference data, and a database that cannot be reproduced.
- **Rule:**
  - **Files:** migrations are plain SQL files named `migrations/NNNN_short_name.sql`. They create structure and singleton rows only, never reference values (AD-18).
  - **Runner:** the runner applies them in order at startup and at the start of the test run. It records full file names in `schema_migrations` and refuses to start if two files share a number.
  - **Existing databases:** a database that has `windows` but no `schema_migrations` counts as having `0001` applied.
  - **Numbering:** a story takes its number when it merges, not when it starts.
  - **Changes:** a merged migration is never edited.
  - **0001:** `0001` is the slice's `schema.sql`, moved unchanged.

### AD-16: The server returns codes and facts; the frontend owns page copy [ADOPTED]

- **Binds:** FR-2, FR-3, FR-11, FR-12, FR-14, FR-18, FR-22, NFR-5, NFR-9
- **Prevents:** one refusal with two codes or two statuses, and the same refusal worded differently on different pages.
- **Rule:**
  - **Code table:** every refusal code is declared once in `api/errors.py`, with its status and facts, and the frontend mirrors that table. The table starts with the slice's codes. §4.9 adds `outside_horizon` (shared with the Core), `sauna_unavailable`, `price_differs` and `cutoff_passed` (shared with §4.8). A move to a Window without room is the same `no_seat_free`, with the target's `seats_left`. AD-8 adds `403 cross_origin`. §4.8 adds `booking_cancelled`, `booking_changed` (the Booking's `version` moved on; fact: the current Booking), `change_invalid` (fact `reason`: `seats_exceed` or `same_target`) and `voucher_invalid` (one code, without facts, for unknown, malformed, expired, used-up or raced Vouchers, FR-28). `cutoff_passed` carries `cutoff_at`. An unknown, expired or replaced Manage link, and a reference the session has no grant for, are the plain `404 not_found` (AD-10, AD-28).
  - **Refusals on Review:** `no_seat_free` carries `seats_left`. At 0 the frontend says "No seat free", and above 0 it states the true number. A Window past its Booking deadline is refused with `deadline_passed`.
  - **Time facts:** the frontend may not use the browser clock (AD-4), so listings send what the pages show. Each Window carries `already_started`, and each listing and the Venue facts carry `today` (the Venue date of `app_now()`), `horizon_end` (a Venue date) and `horizon_days`. They come from the AD-4 predicates and `settings`, and the frontend never computes them, in the browser or on the Next.js server.
  - **Status codes:** 422 is used only for shape errors from Pydantic. Every rule judged against the store or the clock (horizon, deadline, capacity, Cutoff) is a 409 from `services` after the lock.
  - **Envelope:** refusals use the envelope from the Conventions. Its `message` is optional, is meant for developers, and never contains store text.
  - **Success bodies:** successful responses are bare JSON objects.
  - **Copy:** page copy lives in the frontend, email copy in `services`, and copy used by both in `content/` (AD-12).
  - **Venue facts:** facts about the Venue that pages show (Saunas, prices including Whole-sauna prices, Window schedule, contact) come from the API, never hard-coded in the frontend.

### AD-17: The frontend is Next.js behind Caddy and reaches the backend only through `/api` [ADOPTED]

- **Binds:** all of `frontend/`; FR-1 to FR-23 pages, FR-21, FR-22, NFR-2
- **Prevents:** idempotency keys, errors or credentials handled differently from page to page, a second place that holds a rule, a Guest's cookie travelling from server to server, a Seats left reused from a cache, and a dev setup that answers paths the compose stack does not.
- **Rule:**
  - **Framework:** Next.js with the App Router, in JavaScript (PRD §8.2), built with `output: 'standalone'` and run as its own service behind Caddy (AD-27). Routes are folders in `frontend/app/`. There is no `app/api/`, no `route.js`, no Server Action, no `middleware.js` and no `proxy.js`: Next.js never answers `/api` and never writes, judges a rule or reads a cookie.
  - **Browser calls:** `frontend/lib/api.js` is the only module that calls `fetch` in the browser. It uses relative `/api/…` URLs and same-origin cookies, sets `Idempotency-Key` (AD-9) and turns the error envelope into one error type. Everything that needs a session (booking, Manage, Administrator) and every Window listing with Seats left go through it, from client components.
  - **Server calls:** `frontend/lib/server-api.js` is the only server-side caller. It calls `API_INTERNAL_URL` (compose `http://backend:8000`, dev `http://127.0.0.1:8001`) only for public GETs that need no session and hold no Seats left (Venue facts: Saunas, prices, schedule, contact), always with `cache: 'no-store'`, never with a cookie and never for a write. It never throws: a failed or slow call returns an "unavailable" result, and the page renders its Notice from it while Book seats still works. Its catch calls `unstable_rethrow(err)` first, so Next.js's own control-flow errors pass through. Every page that uses it awaits `connection()` before the call, so it is rendered per request and never prerendered at build time; the skeleton story checks that `next build` lists these routes as dynamic.
  - **One origin:** `NEXT_PUBLIC_API_URL` stays empty, so every browser call is same-origin. No page or server call talks to any other origin (FR-21). Fonts load through `@font-face` in the one stylesheet from `public/`, images are plain `<img>`, and `next/font` and `next/image` are not used (FR-22, DR-3). Builds and `next dev` set `NEXT_TELEMETRY_DISABLED=1`. The `predev`/`prebuild` content copy and the telemetry variable are done by a small Node script, never by shell syntax, so the npm scripts run the same in `cmd.exe`, PowerShell and the Linux image.
  - **Titles and focus:** each `page.js` is a Server Component that exports `metadata` with the page title and renders a client child. One client component in the root layout moves focus. On the first document load it moves focus only when the URL fragment names an existing element, and then to that element. After each client navigation it moves focus to that element if it exists, otherwise to the page's `h1`. Targets carry `tabindex="-1"`, so `/#before-you-come`, opened directly or through the Confirmation link, shows and focuses that section (FR-1.4, FR-8). The target is found with `document.getElementById(decodeURIComponent(location.hash.slice(1)))`, never with a selector. `/manage#t=…` names no element, so its first load leaves focus alone, and the navigation to `/manage/[reference]` focuses its `h1` (AD-28). The same component sets the "Error:" title prefix when a form shows errors. Next.js's built-in route announcer stays; the manual screen-reader pass checks for double announcements.
  - **Browser state:** `sessionStorage`, `location` and `history` are read only inside effects; until mounted, a page renders its heading and a neutral placeholder, so the server render and the first client render match.
  - **No script:** the root layout carries one `<noscript>` line, "This booking page needs JavaScript.", styled from the one stylesheet. Nothing else is built for pages without JavaScript.
  - **Error pages:** `app/not-found.js` renders "This page is not available." with a link to Landing, and is the same component a client page shows after an API `404`. `app/error.js` and `app/global-error.js` render the "please try again" Notice (EXPERIENCE.md); `global-error.js` imports `styles.css` itself, because it replaces the root layout. These components, and the shared not-available component, set the page title with React's `<title>` element from their heading, because `metadata` works only in server components. Next.js's default 404 and error pages are never shown.
  - **Scaffold assets:** the files `create-next-app` adds (`app/favicon.ico`, `app/icon.*`, `app/page.module.css`, `app/globals.css`, everything in `public/`) are deleted. There is no favicon. Every file in `frontend/public/` is listed in `ASSETS.md` (DR-3), and a test compares the two.
  - **Shared text:** `content/` holds JSON files (`{"paragraphs": [...]}`) at the repository root. A `predev`/`prebuild` script copies them into `frontend/content/` (git-ignored), and pages import them at build time; `services` reads the same files (AD-12).
  - **Image:** `frontend/Dockerfile` follows Next's `with-docker` layout on `node:24-alpine`, with the repository root as build context: it copies `content/`, `public/` and `.next/static`, sets `HOSTNAME=0.0.0.0` and `PORT=3000`, and runs `node server.js`. A root `.dockerignore` lists `**/node_modules`, `**/.next`, `.venv`, `.git`, `.logs`, `.docs`, `config/test-switches.toml` and `frontend/content`; each Dockerfile copies named paths, never the whole context.
  - **Dev:** `next dev -H 127.0.0.1` on port 3000, with `skipTrailingSlashRedirect: true` so a slash variant reaches the backend's 404 as in compose (AD-10). When `NODE_ENV === 'development'`, `rewrites()` sends `/api/:path*` to `http://127.0.0.1:8001/api/:path*` with the `/api` prefix kept; the production build has no rewrites.
  - **Not adopted from `technology.md`:** TypeScript, Tailwind CSS, shadcn/ui and other UI libraries (PRD §8.2 and FR-22: JavaScript, one stylesheet, no design system).

### AD-18: Reference data comes from `seeds/`, applied idempotently at every start [ADOPTED]

- **Binds:** FR-13, FR-15, NFR-1, NFR-10, DR-2, DR-5
- **Prevents:** a fresh clone with no bookable dates, duplicate Windows or sample Bookings on restart, reference values held in migrations, and a restart that undoes an Administrator change.
- **Rule:** after migrations, startup applies `seeds/` in every environment:
  - **Contents:** Saunas, Capacities, Fill order, Bookable-whole marks, Seat and Whole-sauna prices, Setting values, the Window schedule, the Administrator and the sample Bookings.
  - **Writes:** the seed writes a value only where the row is absent, or where a reference column the seed owns is NULL; it never overwrites a value. After the first start, the store owns the value. A new reference column gets the seed value as its default in the same change, and a per-row reference column (such as `saunas.whole_price_ore`) is added nullable and filled by the seed.
  - **Windows:** Windows are generated by `windows.ensure_generated()` (AD-4), counting from the Venue date of `app_now()`.
  - **Sample Bookings:** they are created through `services.booking.create`, under one fixed seed session and fixed idempotency keys, so a rerun is a no-op. The §4.8 story gives each sample Booking without a Manage token one, with its Outbox email; the README says these links work until their Windows end.
  - **Validation:** the seed goes through the same validation as Administrator input (IV-6).
  - **Administrator:** the seeded Administrator's credentials are documented in the README. Other Administrators are created, and passwords changed, only by the `create-admin` command, which creates an account or sets a new password for an existing one and applies FR-19. It prompts for the password and never takes it as an argument (AD-19). The README runs it, with the PowerShell form shown, as `docker compose exec backend booking-platform create-admin` (the examiner's database); dev runs `uv run booking-platform create-admin` against `booking_dev`.

### AD-19: Nothing secret is logged [ADOPTED]

- **Binds:** FR-19, FR-21
- **Prevents:** passwords, session tokens, Manage-link tokens or Door codes ending up in logs.
- **Rule:** request bodies, headers and cookies are never logged, in any container. Log lines name ids and error codes only. Tokens never appear in a URL path or query (AD-12, AD-28), so the uvicorn access log may stay on. Caddy's access log is off and `log_credentials` is never set; the Next.js server logs no request headers or bodies. Voucher codes travel only in request bodies and emails. The FR-21 and HT e2e runs search `docker compose -p booking_e2e logs` (through the fixture's compose helper, AD-27) for the test password and the issued Manage token.

### AD-20: One way to create a Booking reference [ADOPTED]

- **Binds:** FR-8, FR-16, FR-26, AD-18
- **Prevents:** reference retries that abort the transaction or swallow a capacity refusal.
- **Rule:** a reference is 8 characters of upper-case Crockford base32. `services.reference` inserts the Booking with `ON CONFLICT (reference) DO NOTHING RETURNING id` and tries a new candidate at most 5 times. It raises no exception and uses no savepoint. Every Booking creator uses it: the Seat flow, the Whole-sauna flow, the seed and a split.

### AD-21: The slice is reshaped, never loosened [ADOPTED]

- **Binds:** the first skeleton story; `tests/`
- **As built (2026-12-09):** `epics.md` splits the skeleton story in two. Story 1.1 moves the slice to the layered backend, the migration runner, the `/api` paths, server sessions and Seats 1–10; Story 1.2 adds the compose stack. The rule binds both, and the split is accepted: each story kept every slice test green with its assertions unchanged.
- **Prevents:** the FR-10 proof turning red and being "fixed" by weakening a rule.
- **Rule:** the first skeleton story moves the slice to this spine:
  - the `/api` paths;
  - the router-level Administrator access;
  - server sessions;
  - Seats 1–10;
  - the migration runner;
  - the compose stack (proxy, backend, frontend, db), with Caddy on plain HTTP until the FR-24 story (AD-27).

  The slice's tests are kept as regression proof. They sign in through a test fixture and fill Windows with several Bookings of at most 10 Seats each, or with raw inserts. No rule is loosened to keep a slice test green.

### AD-22: Deployment configuration comes from `BP_*` environment variables [ADOPTED]

- **Binds:** NFR-1, DR-5, FR-24
- **Prevents:** deployment values spread through the code, Venue rules split between Python and the store, and a base URL that is not the origin the browser actually uses.
- **Rule:** `config.py` is the only reader of the `BP_*` environment variables the application uses (`tests/` reads its own `BP_TEST_MUTATE`):
  - `BP_DATABASE_URL` (default `postgresql://postgres:booking@127.0.0.1:15432/booking_dev`; compose sets `…@db:5432/booking`). Every local command (`dev`, `serve`, `create-admin`) creates `booking_dev` through the server's `postgres` database when the URL is the default and the database is missing, as the test fixture does for `booking_test`. The test harness derives its admin URL from `BP_DATABASE_URL` by swapping the database for `postgres`, so the slice's `BP_TEST_ADMIN_URL` is dropped. Every default uses `127.0.0.1`, never `localhost`; a different `DB_PORT` needs a matching `BP_DATABASE_URL` (README);
  - `BP_BASE_URL`, which is always the origin the browser uses: dev `http://127.0.0.1:3000` (the default); the API test layer `http://127.0.0.1:<its port>`; compose `http://localhost:${HTTP_PORT}` before the FR-24 story and `https://localhost:${HTTPS_PORT}` from it on;
  - `BP_HTTPS` (default off), which makes the session cookie `Secure` (AD-8). The FR-24 story turns it on in compose in the same PR that changes `BP_BASE_URL` (AD-27 Modes). `config` refuses to start when `BP_HTTPS` is on and the base URL is not `https://`;
  - `BP_HOST` and `BP_PORT` (default `127.0.0.1` and `8001` for dev; the image sets `0.0.0.0` and `8000`);
  - `BP_ROOT`: `config.paths.ROOT` is the only base for `migrations/`, `seeds/`, `content/` and `config/`. It is `BP_ROOT` when set, otherwise the repository root found from the package location. The backend Dockerfile copies those four folders to `/app` and sets `BP_ROOT=/app`;
  - `BP_TEST_SWITCHES` (AD-14).

  Each variable has a working local default, so no file is needed. Venue rules never live there (AD-4). Caddy reads its own variables (AD-27) and the frontend reads `API_INTERNAL_URL` (AD-17); neither reads `BP_*`. The backend runs as one uvicorn process, without `--workers`, started from the image's virtual environment (no `uv run` at runtime). FastAPI's `/docs` and `/openapi.json` are off (`docs_url=None`, `openapi_url=None`), because Swagger UI loads from a CDN (FR-21).

### AD-23: A Whole-sauna booking is a Booking, paired with its capacity row

- **Binds:** FR-16, FR-29, FR-30, FR-33; `bookings`, `whole_bookings`, `saunas`
- **Prevents:** two owners of the Booking reference, payments and Outbox emails; a cancelled Whole-sauna booking that still takes capacity; a cancelled Booking that no longer knows its Sauna; two Booking shapes.
- **Rule:**
  - **One Booking table:** a Whole-sauna booking is a `bookings` row with `kind = 'whole'`, `sauna_id` set and `seats` NULL. A Seat booking has `kind = 'seats'`, `seats` 1–10 and `sauna_id` NULL. A CHECK ties the three columns, and a BEFORE UPDATE trigger refuses any change of `kind`. Reference (AD-20), status (AD-7), payments, Outbox emails, idempotency keys and Manage links attach to `bookings` only.
  - **Capacity row:** `whole_bookings` stays the row the capacity triggers read, with `booking_id UNIQUE NOT NULL REFERENCES bookings`. It exists exactly while its Booking is active, with the same `window_id` and `sauna_id`. One function, `check_whole_pair(booking_id)`, is called by two `DEFERRABLE INITIALLY DEFERRED` constraint triggers: one on `bookings` (INSERT, `UPDATE OF kind, status, window_id, sauna_id`) and one on `whole_bookings` (INSERT, UPDATE, DELETE, checking the old and new `booking_id`). It raises `CONSTRAINT = 'whole_pairing'`, which is a 500 (AD-1).
  - **Write order:** create writes the Booking first (AD-20), then `whole_bookings`. Cancel sets the status first, then deletes the capacity row. Move updates `bookings` first, then `whole_bookings`, with `window_id` and `sauna_id` together.
  - **Counting:** `window_booked_seats()` counts active `kind = 'seats'` rows only. No other code sums `bookings.seats`.
  - **Move:** a move may change the Window and, when the Guest picks another Sauna, the Sauna. It follows AD-3's Booking-scoped order. After the lock, `services` checks `within_horizon` and the Booking deadline of the target and `change_allowed` of the Booking (their own codes, AD-24), and the store judges `whole_bookable(target_wid, target_sid, booking_id)`. The reference is kept, the history row is written by `services` (AD-7), and `entry_time` is unchanged.
  - **Price:** `saunas.whole_price_ore` is one price per Sauna, nullable and filled by the seed (AD-18). A NULL price means the Sauna is not offered whole. The Booking stores `total_ore`, and `price_per_seat_ore` is NULL. A move to another Sauna whose `whole_price_ore` differs from the Booking's `total_ore` is refused with `price_differs`; a move that keeps the Sauna keeps the price paid.
  - **Cutoff:** the Whole-sauna Cutoff (72 hours) is a `settings` value, and each Booking keeps its own copy (AD-4).
  - **Shape:** one serializer in `services` produces every Booking JSON and every email fact block: `kind`, `seats` (int or null), `sauna` (`{id, name}` or null), `window`, `total_ore`, `status`. Pages show the Sauna name for a Whole-sauna booking and never its Capacity.
  - **Slice path:** the story that adds `kind` and `booking_id` removes the slice's whole-booking endpoint, so `services.whole` is the only writer of `whole_bookings`. Slice tests that wrote `whole_bookings` call a test helper `raw_whole(pg, wid, sid)`, which inserts a paired `kind = 'whole'` Booking and its capacity row in one transaction. This is a reshape under AD-21, and every assertion stays. The migration deletes `whole_bookings` rows that have no Booking; only dev and slice databases have them.

### AD-24: FR-29 is judged by one SQL predicate, on every write and every listing

- **Binds:** FR-29, FR-30, FR-33; `trg_check_whole`, the Private sauna listing
- **Prevents:** the Private sauna page offering a pair the booking then refuses, a move that slips past FR-29 (in `0001` the check fires on INSERT only), a row judged against itself, and one refusal with several codes.
- **Rule:**
  - **Predicate:** `whole_bookable(wid int, sid int, ignore_booking bigint DEFAULT NULL)` is the only SQL statement of the store-enforced part of FR-29. It judges as if the `whole_bookings` row of `ignore_booking` did not exist: the Sauna is bookable whole and has a `whole_price_ore`, is not Blocked, is not booked whole, and the Seats booked plus held fit within Room ahead unless `mark_closed(wid, sid)`. The started-Window clause is: not `window_started(wid)`, or no Seat booking, or `mark_closed(wid, sid)`. It never uses `sauna_open_for_seats` of the Sauna being booked.
  - **Store:** `trg_check_whole` fires AFTER INSERT and AFTER `UPDATE OF window_id, sauna_id` of `whole_bookings`, calls `whole_bookable(NEW.window_id, NEW.sauna_id, NEW.booking_id)`, and raises `CONSTRAINT = 'whole_bookable'`. Bypass tests cover INSERT and UPDATE, including a started Window with Seat bookings.
  - **Listing:** `GET /api/private-saunas?date=` returns `{saunas: [{id, name, capacity, whole_price_ore, windows: [{id, start, end, already_started}]}], horizon_end, horizon_days}`. It lists only the pairs where `within_horizon`, the Booking deadline predicate and `whole_bookable(wid, sid)` all hold. The frontend builds both views (by Window and by Sauna) from this response by regrouping only. The Manage page's Whole-sauna move list is the same query with `ignore_booking` = the Booking.
  - **Refusal order:** outside the Booking horizon is `outside_horizon`, past the Booking deadline is `deadline_passed`, past the Cutoff is `cutoff_passed`, each checked in `services` after the lock in that order. Everything else in FR-29 is `409 sauna_unavailable`. In a Whole-sauna action, `db` maps `whole_bookable`, `booked_within_capacity` and the `(window_id, sauna_id)` unique key to `sauna_unavailable`.

### AD-25: Placement has one implementation, shown only to Administrators

- **Binds:** FR-4, FR-31, FR-16 (the Administrator's Placement view)
- **Prevents:** a second Placement algorithm in Python or in the frontend that drifts from the store, and a Sauna leaking into the Seat flow.
- **Rule:**
  - **Function:** `placement(wid)` returns one row per Sauna in Fill order: `(sauna_id, state, seats)`. `state` is `open`, `whole`, `blocked` or `marked`, and `seats` is 0 unless the Sauna is `open`. It places booked Seats only (INV-2); held Seats are reported apart by `window_held_seats`. It is the only computation of Placement. A Python brute-force Placement exists only in `tests/`, as the reference for AD-26.
  - **Exposure:** `placement()` is read only under `/api/admin/`. No response outside `/api/admin/` names a Sauna for a Seat booking or shows a Window's Placement. A Sauna appears in Guest responses only for `kind = 'whole'` and in the Venue facts. A test walks the Seat flow's responses and emails, the `/api/manage/` responses for Seat bookings and their Change emails, and finds no Sauna name.

### AD-26: FR-31 is proven by one Hypothesis state machine through `services`

- **Binds:** FR-31, FR-32 (sequential part), SM-5; every later If-time action that changes Placement
- **Prevents:** one model test per feature, each with its own reference; actions that never meet in one sequence; examples that pollute each other; a test too slow for every `uv run pytest`.
- **Rule:**
  - **Machine:** `tests/test_fr31_placement_model.py` holds one Hypothesis `RuleBasedStateMachine`. Each action is one `@rule` that calls `services` in-process against the real PostgreSQL test database. An `@invariant` checks INV-1 to INV-5 and Seats left after every step, comparing `placement(wid)` with the brute-force reference. Each later If-time item (Blocks, marks, releases, Capacity and Fill order changes) adds its actions as rules to this machine.
  - **Reset:** an `@initialize` rule truncates the mutable tables (`RESTART IDENTITY`), reseeds, and sets the clock. Windows lie far from every time edge, and the clock moves only through an explicit clock rule. The machine reads all test switches as off, whatever the local file says.
  - **Settings:** `deadline=None`. `max_examples` and `stateful_step_count` come from a Hypothesis profile: `default`, small enough for every `uv run pytest`, and `thorough`, chosen with `HYPOTHESIS_PROFILE`. `.hypothesis/` is git-ignored.
  - **Changes:** §4.8 is built before §4.9, so the story that creates the machine includes as `@rule`s the Seat move (all and some Seats), the Voucher for some or all Seats, and the FR-33 move and cancel, over at least two Windows. Seats are cancelled only through FR-27 and Whole-sauna bookings only through FR-33; no test-only endpoint is added (AD-14). An `@invariant` also checks AD-31's ledger rule.
  - **Concurrency:** stays in the parallel API tests (catalogue group C, see Conventions).

### AD-27: Caddy is the only public entry and terminates HTTPS

- **Binds:** FR-24, HT-1 to HT-4, FR-25 (no referrer), NFR-1, SC9; `Caddyfile`, `docker-compose.yml`, the e2e fixture
- **Prevents:** a second public entry, an HTTP path that reaches the backend or the frontend, a redirect to a port where nothing listens, headers that differ between responses, a second origin with its own cookie jar, two stacks fighting over one port, and a cookie or email link that drifts back to `http://`.
- **Rule:**
  - **Entry:** Caddy (`caddy:2.11`) is the only service with a published web port, bound to `127.0.0.1`. One `handle @api`, with the named matcher `@api path /api /api/*`, sends requests, with the path unchanged, to `{$BACKEND_UPSTREAM:backend:8000}`. Everything else goes to `{$FRONTEND_UPSTREAM:frontend:3000}`. The backend and the frontend are reachable only on the compose network. The database port is always published on `127.0.0.1:${DB_PORT}` (dev and the API test layer use it; the examiner does not need it). `/docs` and `/openapi.json` are not exposed (AD-22). The global options set `servers { protocols h1 h2 }`, so no HTTP/3 is advertised on an unpublished UDP port.
  - **Modes:** one Caddyfile; the site address is `{$SITE_ADDRESS}`, with no default, so Caddy refuses to start without it (compose and Railway always set it). The mode lives in `docker-compose.yml`, written with compose interpolation (never Caddy placeholders): before FR-24 the proxy gets `SITE_ADDRESS: http://localhost:${HTTP_PORT:-8000}` and the backend `BP_HTTPS: "off"` and `BP_BASE_URL: http://localhost:${HTTP_PORT:-8000}`; the FR-24 story changes those three lines together to `localhost:${HTTPS_PORT:-8443}`, `"on"` and `https://localhost:${HTTPS_PORT:-8443}`. With a `localhost` site address Caddy issues the certificate from its internal CA (no `tls` line is written), and its automatic HTTPS redirects every request on the global `http_port {$HTTP_PORT}` to `https://localhost:<HTTPS_PORT>` with the same path and query. `https_port` is not set. Apart from the mode, the proxy's `environment:` always passes `HTTP_PORT: ${HTTP_PORT:-8000}` (and `HSTS_MAX_AGE` when set), because Caddy's placeholders read the container's environment, not the env file; these lines do not change with the mode. An env file (e2e) therefore sets only ports and `SWITCHES_DIR`. Railway sets `SITE_ADDRESS` to a literal `http://:<port>` (no nested placeholder) and the two upstream variables; Railway terminates TLS; this mode is untested in v1 (Deferred). The global options set `skip_install_trust`.
  - **Ports:** each Caddy port is published as the same host port, because the redirect and the base URL name it. `HTTP_PORT` (8000), `HTTPS_PORT` (8443) and `DB_PORT` (15432) come from the environment with those defaults, in both the Caddyfile and compose. Every default lies below 49152, outside the dynamic port range where Windows (Hyper-V, WinNAT) reserves ranges that move between restarts; 55432 was reserved there in Story 5.3 and 5.5; another stack (e2e) sets other values. The site answers only for `localhost`; `127.0.0.1` gets no site (README).
  - **Volumes:** the database uses a named volume, and Caddy's `/data` the named volume `caddy_data`, so the internal root survives `down` and changes only after `down -v`.
  - **Startup:** every service has a healthcheck: db `pg_isready -h 127.0.0.1 -U postgres -d booking` (over TCP, so the image's init phase does not count as ready); backend `python -c` with `urllib.request` on `/api/health`; frontend busybox `wget -q --spider http://127.0.0.1:3000/privacy` (a route that calls no API; the e2e layer asserts it renders with the backend stopped); proxy `wget -q -O /dev/null http://127.0.0.1:2019/config/` (Caddy's admin endpoint, reachable only inside the container; the Caddyfile never sets `admin off`), which does not depend on the mode, so FR-24 does not touch it. Each service starts with `depends_on: condition: service_healthy`, so the backend migrates only after PostgreSQL is ready and `up --wait` really waits. Healthcheck routes never write, run no catch-up and touch no session (AD-4).
  - **Headers:** `header` directives without `defer` add to every response the site serves, including Caddy's own errors (there is no `handle_errors`): `Strict-Transport-Security: max-age={$HSTS_MAX_AGE:3600}` (no `includeSubDomains`, no `preload`) once HTTPS is on, `Referrer-Policy: no-referrer`, `Cache-Control: no-store` on `@api` and on the Administrator pages (`path /admin /admin/*`, which asks the browser to keep no copy of them for Back after Sign out; `AdminGuard`'s `pageshow` re-check stays the backstop), and `X-Robots-Tag: noindex` on `/manage*` and `path /api/manage /api/manage/*`. Sign out, and every 401 on an Administrator page, load Sign-in as a new document (`window.location.replace`, never a client-side route change), so the signed-in document ends. Every in-app navigation inside the Administrator pages (sign-in, the day changes, the Administrator bar's links) replaces the history entry instead of adding one, so the session holds one entry and the Back swipe has no stored screenshot of a page with guest data to show after Sign out. Caddy's automatic HTTP→HTTPS redirect is served apart from the site and carries `Location` and none of the site's headers; HSTS is never sent over HTTP. The backend and the frontend set none of these themselves. Caddy's access log stays off (AD-19). A `Content-Security-Policy` is added only if time allows (Deferred).
  - **Backend side:** the backend's cookie and links follow `BP_HTTPS` and `BP_BASE_URL` (AD-22). No v1 rule reads an `X-Forwarded-*` header, and the backend never redirects (AD-10).
  - **Build order:** the Core skeleton runs proxy, backend, frontend and db in compose, with Caddy on `http://localhost:8000`, `BP_HTTPS` off and `BP_BASE_URL=http://localhost:8000`. The FR-24 story switches the three compose lines (Modes) together, adds the headers' HSTS line, the fixture's TLS part and HT-1 to HT-4, in one PR.
  - **Tests (e2e layer):** the fixture starts the stack as compose project `booking_e2e` with an env file that sets its own `HTTP_PORT`, `HTTPS_PORT`, `DB_PORT` and `SWITCHES_DIR` (AD-14), runs `up --build --wait`, and ends with `down -v`. Every compose call in the e2e layer (`up`, `restart`, `stop`, `start`, `cp`, `logs`) goes through one helper, `docker compose -p booking_e2e --env-file <its file> …`; waiting after a restart is `up --wait` through the same helper. The project has its own db container and volume, so its database is `booking` too, at `127.0.0.1:<DB_PORT>/booking`. The fixture never deletes seed-owned rows; it adds its own Windows and rows beside the seed's. A test that needs switches sets them, and any restart happens, before it seeds its own rows and before it moves the clock, because a restart runs the seed and the startup purges again. It exposes one `base_url`, and every e2e test takes its URL from it, never a literal. Before FR-24 the stack runs over HTTP: `base_url` is `http://localhost:<HTTP_PORT>`, with no root copy and no TLS context. The FR-24 story adds the HTTPS part: `base_url` becomes `https://localhost:<HTTPS_PORT>`, the fixture copies Caddy's root out of the proxy (`/data/caddy/pki/authorities/local/root.crt`, retried until the file exists; Caddy sends the intermediate) and verifies with an `ssl.SSLContext` loaded from it; Playwright uses `ignore_https_errors`. It moves the clock and seeds rows through `DB_PORT`. `tests/e2e/test_fr24_https.py` holds:
    - HT-1, with a client that keeps no HSTS state: `http://localhost:<HTTP_PORT>/x?y` answers with `Location: https://localhost:<HTTPS_PORT>/x?y`, carries no `Strict-Transport-Security`, and nothing changes;
    - HT-2, the headers on a Next.js page, an API 404 envelope, a static asset and a Caddy-generated 502 (the fixture stops `frontend`); `Alt-Svc` is ignored;
    - HT-3, every `Set-Cookie` has `Secure`, `HttpOnly`, `SameSite=Strict` and `Path=/`, and an HTTP request that carries the session cookie is answered by Caddy's redirect and leaves the session row unchanged;
    - HT-4, every Outbox link starts with the stack's base URL.
  - **Known limits:** browsers treat `localhost` as secure and still send `Secure` cookies to `http://localhost`, where Caddy only redirects. Chrome (since M132) and Firefox ignore HSTS from `localhost`. Caddy's internal root has no name constraints, so importing it is optional.
  - **README:** `docker compose up --build --wait`, then `https://localhost:8443` (use `localhost`, not `127.0.0.1`); the browser warns once; how to copy Caddy's root (`docker compose cp proxy:/data/caddy/pki/authorities/local/root.crt .`) and that importing it is optional and should be undone after grading; after `down -v` the root is new and must be copied again; `curl -i http://localhost:8000/` shows HT-1; the Known limits above (browsers send `Secure` cookies to `http://localhost`, where Caddy only redirects; Chrome and Firefox ignore HSTS from `localhost`), as FR-24 requires; a short security section: HTTPS ends at Caddy, the backend and frontend are reachable only on the internal compose network, and no request goes to a third party (FR-21); a production deployment would use a public certificate and one year of HSTS.

### AD-28: A Manage link is a fragment token exchanged for a grant on the session

- **Binds:** FR-17, FR-20 (RB-4, RB-5), FR-21, FR-25 to FR-27, FR-33, FR-34 (later); `access_tokens`, `manage_grants`, `/api/manage/`
- **Prevents:** a token in access logs, referrers or browser history, a second token store per feature, a Change that silently kills the Guest's link, a revoked link that still works through an open page, a grant that outlives a moved Window, a Change route that reaches the wrong kind of Booking, and a Manage page that answers differently for unknown and expired links.
- **Rule:**
  - **Storage:** `access_tokens(id, purpose, booking_id, token_hash bytea UNIQUE, created_at, revoked_at)`. `purpose` is `manage` now; later items extend its CHECK and add their own nullable columns, and validity is decided per purpose in `services.manage`. The index `access_tokens_one_manage ON access_tokens (booking_id) WHERE purpose = 'manage' AND revoked_at IS NULL` is unique. Only `services.manage` writes the table.
  - **Issue:** `services.manage.issue(c, booking_id)` locks the Booking row `FOR NO KEY UPDATE` (after `lock_windows` when the action has one), revokes any unrevoked `manage` token of the Booking, then stores the SHA-256 hash of a new 256-bit token (`secrets.token_urlsafe(32)`). It returns the raw token only to build the email link. Only Booking creators call it: the Seat flow, the Whole-sauna flow, a split, the seed, and later FR-34. No Change revokes or issues a token, so the original Booking keeps its link (FR-26). No token is issued afterwards for Bookings made before §4.8, except the seed's (AD-18).
  - **Validity:** a token opens its Booking while it is unrevoked and `app_now()` is before the end of the Booking's current Window. Validity is judged by join and never stored, so a move changes it at once.
  - **Open:** the frontend route `/manage` (a client component) reads `#t=`, removes the fragment with `history.replaceState`, and sends `POST /api/manage/open {token}`. That call creates or reuses the session (AD-8), checks the token, upserts `manage_grants(session_id, token_id, last_used_at)` (UNIQUE `(session_id, token_id)`) and returns `{reference}`. The frontend then goes to `/manage/[reference]`. The fragment is read once, guarded against React Strict Mode's double effect. An unknown, revoked or expired token is `404 not_found`.
  - **Grant:** `manage_grant_valid(session_id, booking_id)` is the one predicate: `app_now() < last_used_at + interval '30 minutes'`, the token is valid as above, and it is unrevoked. Grants cascade with their session, so sign-out ends them. One session may hold grants for several Bookings. A split inserts a grant for the new Booking after the lock. Startup purges grants of expired sessions and of tokens whose Window has ended.
  - **Access:** every Guest route reached through a grant is under `/api/manage/{reference}/`, on one router. Its dependency checks the grant before the action and answers `404 not_found` otherwise, with or without a session (AD-8's `401 no_session` belongs to the booking flow only). It then touches `last_used_at` (AD-4). The action re-checks the grant by join after the Booking re-read.
  - **Routes per kind:** `POST …/seats/move {window_id, seats, version}` and `…/seats/voucher {seats, version}` for `kind = 'seats'`; `…/whole/move {window_id, sauna_id, version}` and `…/whole/cancel {remedy, version}` for `kind = 'whole'`. A route of the other kind answers `404 not_found`. Each is a confirming `POST` with a key (AD-9).
  - **Read:** `GET /api/manage/{reference}` changes nothing (apart from the touch). It returns the AD-23 serializer plus `version`, `change_allowed`, `cutoff_at` and the history entries (action, time, Seats, Windows, Saunas for a Whole-sauna booking, Voucher value). It never returns an Outbox body, a Voucher code or a Manage link; those appear only in the response of the action that made them (FR-17).

### AD-29: A Change is one versioned step with one history row; a cancellation records when, why and the remedy

- **Binds:** FR-16, FR-26, FR-27, FR-33, FR-40 and FR-42 (fields only); `bookings`, `booking_changes`
- **Prevents:** a stale tab turning a partial move into a full one, Changes recorded in different shapes, a third status, a split that loses the original's price or Cutoff, two paths to the same cancellation, a cancellation the Administrator cannot explain, and a Seat booking refunded in money at the Guest's request.
- **Rule:**
  - **Version:** `bookings.version int NOT NULL DEFAULT 0` is incremented by every Change and cancellation, in the same UPDATE. It is not in AD-7's trigger column list. Every Booking JSON carries `version`, and every Change request carries the `version` the Guest saw.
  - **Order of checks:** after the lock, the Booking re-read, the grant re-check and the key read (AD-9): `booking_cancelled`; `booking_changed` when the version differs; `change_invalid` (`seats_exceed` when Seats are outside 1 to the Booking's Seats, `same_target` when the target equals the current Window and Sauna); then AD-24's order (`outside_horizon` and `deadline_passed` for a target Window, `cutoff_passed` for the Booking); then capacity in the store.
  - **Seat move (FR-26):** Seats equal to the Booking's Seats → `UPDATE window_id`, reference kept, `entry_time = app_now()`. Fewer Seats → a split. The original keeps its reference and link and loses the Seats. A new `kind = 'seats'` Booking gets them through `services.reference` (AD-20), with the original's name, email, `price_per_seat_ore` and `cutoff`, `session_id` = the acting session, `created_at = entry_time = app_now()`, `status = 'active'`, its own Manage token (AD-28) and no `payments` rows.
  - **Voucher instead of Seats (FR-27):** fewer Seats → the Booking loses them. All Seats → the Booking is cancelled with `guest` and `voucher`; this is the only way to cancel a Seat booking. Either way a Voucher worth `seats × price_per_seat_ore` is issued (AD-30).
  - **Whole-sauna move and cancel:** AD-23 and AD-31.
  - **Value:** after any Seat change, `total_ore = seats × price_per_seat_ore` of the same Booking (AD-13).
  - **History:** `services.history.record(c, booking_id, action, **cols)` is the only writer of `booking_changes(id, booking_id, action, at, seats, from_window_id, to_window_id, from_sauna_id, to_sauna_id, new_booking_id, voucher_id)`. `action` is the request's action, `at` is `app_now()`, and `seats` always means the Seats moved or given up. CHECK constraints fix each shape:

    | `action` | Set | NULL |
    | --- | --- | --- |
    | `move` | both Window ids; `seats` (Seat booking) or both Sauna ids (Whole-sauna booking); `new_booking_id` for a split | `voucher_id` |
    | `voucher` | `seats`, `voucher_id` | Window and Sauna ids, `new_booking_id` |
    | `cancel` | `voucher_id` when the remedy is a Voucher | `seats`, Window and Sauna ids, `new_booking_id` |

  - **Cancellation columns:** `bookings.cancelled_at`, `cancel_cause` (`guest`, `block`, `overbooking`) and `cancel_remedy` (`refund`, `voucher`, or NULL while the Guest has not yet chosen, FR-42). CHECKs: all three NULL while `active`; `cancelled_at` and `cancel_cause` set when `cancelled`; `cancel_cause = 'guest'` requires `cancel_remedy`; `seat_guest_refund_forbidden` forbids `kind = 'seats'` with `guest` and `refund`. A BEFORE UPDATE trigger refuses `cancelled` → `active` and any change of `window_id`, `seats` or `sauna_id` on a cancelled row (a named constraint, a 500 under AD-1).
  - **Response:** one serializer in `services` shapes every Change response: `{booking, new_booking?, voucher?: {value_ore, last_valid_date}, refund?: {card_ore}, emails: [{id, subject, body}]}`. A Voucher code reaches the Guest only inside an email.
  - **Emails:** one per Change, plus the split-off Booking's own, each sent with the Change's `change_id` (AD-12). None carries the original Booking's Manage link; each says the link in the confirmation email still works (PRD §7 is amended to match). Seat Change emails never name a Sauna (AD-25).

    | Change | Email |
    | --- | --- |
    | Seat move, all Seats | Change confirmation: reference, new Window, Seats |
    | Seat move, some Seats | Change confirmation on the original (Seats left, Seats moved, the new reference), and the split-off Booking's confirmation with its own Manage link |
    | Voucher, some or all Seats | Change confirmation with the Seats left and a Voucher block (code, value, last valid date); no money is refunded |
    | Whole-sauna move | Change confirmation: Sauna, new Window, price |
    | Whole-sauna cancel | Cancellation: Sauna, Window, and the refund (card amount with the payment note, and any returned Voucher block) or the Voucher block |

### AD-30: A Voucher is a hashed code with a balance spent by one conditional update

- **Binds:** FR-21 (retention), FR-27, FR-28, FR-33; `vouchers`, `payments`; later Gift cards (FR-43, FR-44) reuse the pattern
- **Prevents:** two simultaneous uses overspending, a readable code in the database, codes that reveal whether they exist, a card charge that differs from the Pay label, an expiry that ends mid-day, and Voucher writes that deadlock with Window locks.
- **Rule:**
  - **Table:** `vouchers(id, code_hash bytea UNIQUE, value_ore, balance_ore, issued_at, expires_at, booking_id)`, with `CHECK (value_ore > 0 AND 0 <= balance_ore AND balance_ore <= value_ore)`. `booking_id` is the Booking it came from. Only `services.voucher` writes the table.
  - **Code:** 16 characters of upper-case Crockford base32 from `secrets` (80 bits), shown as `XXXX-XXXX-XXXX-XXXX`. Input is a string of at most 32 characters, normalised (upper case, hyphens and spaces removed, `I` and `L` → `1`, `O` → `0`) before hashing. Input that does not normalise to 16 Crockford characters is `voucher_invalid`, never 422. Only the unkeyed SHA-256 hash is stored and no part of the code; that leaves 80 bits to an attacker holding the table, which is accepted for v1. Typed codes are exempt from AD-8's 128-bit rule for link tokens.
  - **Expiry:** a Voucher is valid through a Venue date. `expires_at` is 00:00 `venue_tz` on the day after its last valid date, and emails print the last valid date. A new Voucher's last valid date is the Venue date of `app_now()` plus one year; a returned one follows AD-31.
  - **Issue:** `services.voucher.issue(c, booking_id, value_ore, *, last_valid_date=None)` returns the Voucher id and the code for the email. The Change's history row points to it. It runs inside the action's transaction, after the lock.
  - **Quote:** `POST /api/vouchers/quote {code, kind, window_id, seats | sauna_id}` needs a session (`401 no_session`), takes no lock and writes nothing. It returns `{voucher_part_ore, card_part_ore}`, or `409 voucher_invalid` with no facts. No response ever states a Voucher's balance or expiry; only the Voucher's email does.
  - **Spend (FR-28):** a Booking takes at most one Voucher in v1. The booking request carries `voucher_code` and the quoted `voucher_part_ore` (1 to the total). `charge()` decides the card part, total minus the Voucher part, before the lock (AD-13). After the lock the order is `outside_horizon`, `deadline_passed`, the Booking insert (capacity), then one statement: `UPDATE vouchers SET balance_ore = balance_ore - :part WHERE code_hash = :h AND balance_ore >= :part AND expires_at > app_now() RETURNING id`. No row → `409 voucher_invalid`, and nothing is written. Then a `payments` row (`charge`, `voucher`) is written. Nothing before the lock refuses.
  - **Lock order:** a Voucher row is only ever written after `lock_windows` in the same transaction, so Window locks always come first.
  - **Retention:** `retention_due(booking_id)` is the one FR-21 predicate: `app_now()` is past both 12 months after the Booking's Window and the latest `expires_at` of the Vouchers from that Booking.
  - **Never money:** no code path turns a Voucher balance into a card refund.

### AD-31: Every return is a `payments` row; refunds go back the way they were paid

- **Binds:** FR-27, FR-28, FR-33, FR-40 and FR-42 (later callers); `payments`, `vouchers`
- **Prevents:** a refund path per flow, a Voucher-funded part refunded in money, a returned Voucher the Guest never sees or that is born expired, a ledger that no longer adds up, and the FR-33 choice stored in different places.
- **Rule:**
  - **Ledger:** `payments` holds every charge and every return. FR-27 writes `refund`/`voucher` of the Voucher's value; the FR-33 Voucher remedy writes `refund`/`voucher` of `total_ore`; `refund()` writes its own rows. A split writes none, and the split-off Booking has no `payments` rows. For a Booking with no split in its history, the charges minus the returns equal `total_ore` while it is active, and 0 once it is cancelled with a remedy. The AD-26 machine checks this after every step.
  - **Function:** `services.payment.refund(c, booking_id)` is the only refund, and returns `{card_ore, voucher: {id, code, value_ore, last_valid_date} | None}`. It applies only to a Booking with no split in its history; otherwise it raises an internal error (500) until If-time 7 decides how a split shares its funding (Deferred). It returns `total_ore`: the card charges as one `refund`/`card` row (simulated; it cannot fail and reads no test switch), and the Voucher charges as one new Voucher of their sum, recorded as a `refund`/`voucher` row. That Voucher's last valid date is the earliest of the Vouchers used, but never less than 30 days after `app_now()` (Lisa 2026-11-19). It runs inside the cancellation's transaction, after the lock.
  - **FR-33 cancel:** `POST /api/manage/{reference}/whole/cancel {remedy, version}`. `refund` calls `refund()`. `voucher` issues one Voucher of `total_ore` with one year's validity (AD-30), also when part of the Booking was paid with a Voucher (Lisa 2026-11-19). Either way, one transaction in AD-23's write order: `status = 'cancelled'`, `cancelled_at`, `cancel_cause = 'guest'`, `cancel_remedy`, the capacity row deleted, the history row, the `payments` rows, and the email naming the card refund and any Voucher code.
  - **Later causes:** a Block or the Overbooking fallback (If-time 7) cancels with its own cause and `cancel_remedy` NULL; the Remedy page later calls the same `refund()` or `voucher.issue()`.

## Consistency Conventions

| Concern | Convention |
| --- | --- |
| Naming | PRD glossary terms in English. `whole_bookings` is the slice's name for the Whole-sauna capacity row, kept because `0001` is frozen; text people read never says "whole booking". Tables are plural snake_case; columns, JSON fields and Python names are snake_case. API paths are lower-case plural nouns under `/api/`. Routes are folders in `frontend/app/`; React components use PascalCase files in `frontend/components/`. |
| Ids | Internal ids are integers and are never shown to Guests. The Booking reference is the only Guest-facing id (AD-20). |
| Time | Columns are `timestamptz`. The API sends ISO 8601 with an offset; a Venue date is `YYYY-MM-DD`. `venue_tz` is fixed to `Europe/Oslo` in v1, and the frontend formats with `Intl.DateTimeFormat` in that zone. |
| Money | Integer øre in every field ending in `_ore`. The frontend formats it as "NOK 500". |
| Error envelope | `{"detail": {"error": "<code>", "message"?: "<dev text>", …facts}}`, ratified from the slice. 401 not signed in, sign-in refused or no session; 403 not allowed; 404 unknown or not yours; 409 rule refused; 422 shape (`invalid_input` with `fields`); 503 `try_again`. |
| Input | Pydantic models use `extra="forbid"` and the limits of FR-2 and FR-5. The frontend repeats them for UX only. |
| Styling | One stylesheet, `frontend/app/styles.css` imported once in the root layout (and in `global-error.js`, AD-17), with CSS custom properties for the PRD §6 palette. No UI library or CSS framework, no CSS Modules, no `styled-jsx`, no `style` props and no other CSS import, and no fixed widths that would block FR-51. Fonts and images are self-hosted in `frontend/public/` and listed in `ASSETS.md`. |
| Accessibility | Every route sets its page title through Next.js `metadata` (`EXPERIENCE.md`, Accessibility Floor), then focus moves as AD-17 says: on the first load only to a fragment's existing target; after a client navigation to that target, otherwise to the page heading. |
| Tests | Files are named `tests/test_fr<NN>_<topic>.py`. Concurrency tests run against real PostgreSQL through the real API process. The FR-31 model test calls `services` in-process (AD-26). Each group-C test (C1–C5, and a cross-Window Change against a Whole-sauna booking) asserts INV-1 to INV-5 on `placement(wid)` and Seats left after the run, with FR-11's 100 repetitions. Catalogue examples cited in an FR are example tests named by ID (`test_fr29_whole_sauna.py::test_b2`). Marks and Blocks needed before §4.13 are inserted as raw rows. Two layers, both started by `uv run pytest` alone. The session fixture first runs `docker compose up -d --wait db` (the default project's db, a no-op when it already runs). The API layer (`tests/`) starts the backend itself with uv over HTTP, with `BP_BASE_URL=http://127.0.0.1:<port>`, its own `BP_TEST_SWITCHES` file and the `booking_test` database on that db; every request goes through `tests/client.py::api_client`, which sends `Origin`, and `test_fr18_csrf.py` asserts `403 cross_origin`. It proves every rule, race and access check: FR-5 to FR-21, FR-25 to FR-33, RB-1 to RB-5, groups A to C. The e2e layer (`tests/e2e/`) runs against the compose stack behind Caddy (AD-27) and proves what only the full stack shows: pages, keyboard and axe (FR-1 to FR-8, FR-15 to FR-17, FR-22, FR-23, the Manage and Private sauna pages), the routing of `/api` and `/api/x`, the error pages and the `<noscript>` line (AD-17), and HT-1 to HT-4. `tests/e2e/test_fr21_privacy.py` records every request on each Core page (and the Manage page from §4.8) and asserts it goes to the stack's `base_url` origin; asserts no cookie after Landing, Terms, Privacy notice and "Before you come", and exactly one session cookie after Book seats; and that an anonymous visit to an Administrator address is sent to Sign-in. Each page loads exactly one stylesheet of ours and no `<style>` element of ours. `/#before-you-come`, opened directly and through the Confirmation link, shows and focuses the section. `tests/test_fr28_voucher.py` spends one Voucher from parallel bookings with FR-11's 100 repetitions and asserts `balance_ore >= 0` and that the Voucher charges never exceed `value_ore`. RB-4 and RB-5 run against `/api/manage/` (AD-28). The e2e fixture builds the images through its own `up --build` (AD-27). axe-core comes from `frontend/node_modules` and is injected with `page.add_script_tag`. |
| Dev proxy | `next dev` rewrites `/api/:path*` to `http://127.0.0.1:8001/api/:path*`, not `localhost`, in development only (AD-17). |
| Traceability | One branch and one PR per story, with FR numbers in commits. Session logs go in `.logs/<user>/` (DR-1, DR-4). |

## Stack

| Name | Version |
| --- | --- |
| Python (uv-managed) | 3.12 |
| uv / uv_build | 0.12.x (`uv_build` ≥0.12.6,<0.13); lockfiles are authoritative once updated |
| PostgreSQL (Docker image `postgres:18`, volume `/var/lib/postgresql`) | 18 (spikes on 18.6) |
| FastAPI | 0.162.0 |
| Starlette | 1.10.0 |
| Pydantic | 2.14.2 |
| psycopg + psycopg-pool | 3.3.7 / 3.3.3 |
| uvicorn | 0.54.0 |
| argon2-cffi | 25.1.0 |
| pytest | 9.2.0 |
| hypothesis | 6.170.22 (6.170.15 was latest on 2026-11-19; `uv.lock` pinned 6.170.22 when it was added, checked 2026-12-09) |
| pytest-playwright / playwright | 0.10.0 / 1.65.2 (taken when the lockfile was updated; checked against `uv.lock` 2026-12-09) |
| Backend image | `python:3.12-slim`, with uv copied from `ghcr.io/astral-sh/uv:0.12.24` (0.13.9 out on 2026-11-19; move together with `uv_build` when the lockfile is next updated) |
| Caddy (Docker image `caddy:2.11`) | 2.11.9 |
| Node.js (frontend image `node:24-alpine`) | 24 LTS or 26 LTS (Next.js needs ≥ 20.9) |
| Next.js | 16.4.6 |
| React / React DOM | 19.3.1 |
| axe-core | 4.14.1 (latest at lock time) |

## Structural Seed

```mermaid
flowchart TB
  subgraph Laptop["Examiner / developer laptop"]
    B[Browser]
    subgraph Dk["docker compose"]
      PX["proxy: Caddy on 127.0.0.1; Core: HTTP :8000; from FR-24: HTTPS :8443, HTTP :8000 redirects"]
      BE["backend: booking-platform from the image's venv, :8000 (internal)"]
      FE["frontend: Next.js standalone :3000 (internal)"]
      PG[("db: postgres:18, 127.0.0.1:15432")]
    end
    DEV["dev only: next dev 127.0.0.1:3000 + backend 127.0.0.1:8001"]
  end
  B --> PX
  PX -->|"/api, /api/*"| BE
  PX -->|"everything else"| FE
  FE -.->|"public GETs"| BE
  BE --> PG
  B -.->|dev| DEV
  DEV -.-> PG
```

| Environment | Database | Backend | Frontend | Entry |
| --- | --- | --- | --- | --- |
| dev | `booking_dev` in the compose db | `uv run booking-platform dev` (127.0.0.1:8001, `--reload`) | `npm --prefix frontend run dev` (127.0.0.1:3000, rewrites `/api`) | `http://127.0.0.1:3000` |
| test, API layer | `booking_test` in the compose db (started by the session fixture), recreated per run | uvicorn subprocess on a free port, HTTP | none | direct, with `Origin` |
| test, e2e layer | project `booking_e2e`, its own db container | compose `backend` | compose `frontend` | Caddy on the e2e ports; HTTP in the Core, HTTPS from FR-24 |
| examiner | `booking` in compose | compose `backend` | compose `frontend` | Caddy; Core `http://localhost:8000`, from FR-24 `https://localhost:8443` |

**Commands (README):**
- `docker compose up --build --wait` starts the platform at `http://localhost:8000` (Core) or `https://localhost:8443` (from FR-24).
- `npm --prefix frontend ci` and `uv run playwright install chromium` prepare the tests, once.
- `uv run pytest` runs every test; it starts the compose db, its own backend and its own compose stack.
- `docker compose exec backend booking-platform create-admin` creates an Administrator or sets a new password (AD-18).
- Local operations: `docker compose logs backend proxy` shows the logs; `docker compose down` keeps the data and Caddy's root; `docker compose down -v` resets both (the seed runs again at the next start).


```mermaid
erDiagram
  saunas ||--o{ whole_bookings : "booked whole in"
  bookings ||--o| whole_bookings : "active capacity row (AD-23)"
  saunas |o--o{ bookings : "booked whole (kind = whole)"
  saunas ||--o{ blocks : "blocked by"
  saunas ||--o{ marks : "marked in"
  windows ||--o{ bookings : has
  windows ||--o{ holds : has
  windows ||--o{ whole_bookings : has
  windows ||--o{ marks : has
  marks ||--o| releases : "released as"
  bookings ||--o{ payments : "funded and returned by (AD-31)"
  vouchers |o--o{ payments : "spent or issued in"
  bookings ||--o{ vouchers : "issued from"
  bookings ||--o{ booking_changes : "history (AD-29)"
  booking_changes |o--o| vouchers : "issued"
  booking_changes |o--o| bookings : "split into"
  booking_changes ||--o{ outbox_emails : "sent"
  idempotency_keys }o--o| booking_changes : "first outcome"
  bookings ||--o{ access_tokens : "Manage link (hash)"
  access_tokens ||--o{ manage_grants : "opened as"
  sessions ||--o{ manage_grants : holds
  bookings ||--o{ outbox_emails : about
  sessions |o--o{ bookings : "paid in (FR-8)"
  sessions ||--o{ idempotency_keys : owns
  sessions }o--o| accounts : "signed in as"
  settings
  clock
  sign_in_throttle
  schema_migrations
```

```text
src/booking_platform/
  __init__.py        # main(): serve; dev (--reload); create-admin
  app.py             # FastAPI app, lifespan (migrate, seed, catch-up), routers
  config.py          # BP_* settings, links, frozen test switches (leaf)
  api/               # public.py, admin.py, manage.py, schemas.py, errors.py (code → status table)
  services/          # booking, whole, windows, auth, outbox, payment, reference, manage, history, voucher, catchup, seed, errors
  db/                # __init__ (pool, run, lock_windows), migrate.py, one SQL module per area
  data/              # common-passwords.txt (FR-19)
migrations/          # 0001_core.sql (the slice's schema.sql), 0002_…
seeds/               # Saunas, prices, Settings, schedule, Administrator, sample Bookings
content/             # text shared by pages and emails (terms, what happens next)
config/              # test-switches.example.toml (the real file is git-ignored)
frontend/            # Next.js: app/ (routes, styles.css), components/, lib/api.js, lib/server-api.js, public/, Dockerfile
tests/               # test_fr<NN>_*.py; tests/e2e/ for browser and axe
Caddyfile            # the proxy (AD-27)
docker-compose.yml   # proxy, backend, frontend, db, with healthchecks; volumes db data and caddy_data
.dockerignore        # **/node_modules, **/.next, .venv, .git, .logs, .docs, test switches, frontend/content
Dockerfile           # backend image: copies pyproject.toml, uv.lock, README.md, .python-version, src/, migrations/, seeds/, content/, config/ to /app; uv sync --locked; ENV PATH=/app/.venv/bin:$PATH, UV_PYTHON_DOWNLOADS=never, BP_ROOT=/app
ASSETS.md            # asset register (DR-3)
.logs/<user>/        # session logs and issues.md (DR-1)
```

## Capability → Architecture Map

| Capability / Area | Lives in | Governed by |
| --- | --- | --- |
| FR-1 to FR-4 Find a Window | `frontend/app`, `api/public.py`, `services/windows.py` | AD-4, AD-5, AD-16, AD-17 |
| FR-5 to FR-9 Book and pay | `frontend/app` (Details, Review, Confirmation), `services/booking.py`, `payment.py`, `outbox.py`, `reference.py` | AD-3, AD-8, AD-9, AD-12, AD-13, AD-17, AD-20 |
| FR-10 to FR-14 Capacity under concurrency | `migrations/`, `db/` | AD-2, AD-3, AD-14, AD-21 |
| FR-15 to FR-17 Admin sign-in, list, Outbox | `frontend/app` (Sign-in, Booking list, Outbox), `api/admin.py`, `services/auth.py` | AD-8, AD-10, AD-11, AD-12, AD-17, AD-18 |
| FR-18 to FR-21 Security and personal data | `api/schemas.py`, `services/auth.py`, `services/catchup.py`, `Caddyfile`, `tests/e2e/test_fr21_privacy.py` | AD-4, AD-8, AD-10, AD-11, AD-17, AD-19, AD-22, AD-27 |
| FR-22, FR-23 Look and accessibility | `frontend/` | AD-17; Conventions: Styling, Accessibility, Tests |
| NFR-1, DR-2, DR-5 Run and seed | `docker-compose.yml`, `Caddyfile`, `Dockerfile`, `.dockerignore`, `app.py`, `seeds/`, `config/`, README | AD-14, AD-15, AD-18, AD-22, AD-27 |
| FR-24 HTTPS (If time 1) | `Caddyfile`, `docker-compose.yml`, `config.py`, `tests/e2e/test_fr24_https.py` | AD-8, AD-12, AD-22, AD-27 |
| FR-25 to FR-28 Changes and Vouchers (If time 2) | `api/manage.py`, `services/manage.py`, `services/booking.py`, `services/history.py`, `services/voucher.py`, `services/payment.py`, `api/public.py` (Voucher quote), `migrations/`, `frontend/app` (Manage booking, Voucher field) | AD-3, AD-4, AD-7, AD-8, AD-9, AD-12, AD-13, AD-16, AD-17, AD-19, AD-20, AD-26, AD-27, AD-28, AD-29, AD-30, AD-31 |
| FR-29 to FR-33 Whole-sauna booking (If time 3) | `frontend/app` (Private sauna, Manage Whole-sauna steps), `services/whole.py`, `api/public.py`, `api/admin.py` (Placement per Window, Whole-sauna bookings in the list), `migrations/`, `seeds/`, `tests/test_fr31_placement_model.py` | AD-2, AD-3, AD-6, AD-7, AD-9, AD-12, AD-13, AD-16, AD-17, AD-20, AD-23, AD-24, AD-25, AD-26, AD-28, AD-29, AD-31 |
| FR-34 to FR-42 (If time 4 to 7) | the store already holds Blocks, marks and Holds | AD-2, AD-6, AD-7 |

## Deferred

- **Refund of a split Seat booking** (FR-40, FR-42): how the funding parts of a Seat booking are shared when it splits is decided with If-time 7, the first flow that refunds a Seat booking. In the planned v1 only Whole-sauna bookings are refunded, and they never split; AD-31's `refund()` keeps its signature.
- **More than one Voucher per Booking** (FR-28 "Vouchers used"): v1 takes one. `payments` already allows several Voucher rows, so a later change touches only `services` and the Review page.
- **New Manage link on request** (FR-34, If-time 4): calls `services.manage.issue`, which already revokes the previous token (AD-28).
- **Keyed Voucher hashing:** an HMAC with a server key would protect codes in a stolen table; v1 accepts the unkeyed hash (AD-30). Revisit with Gift cards (Step 2), which hold paid value.
- **Whole-sauna prices and Bookable-whole marks:** Lisa chooses the values in the first §4.9 story, and they go into `seeds/` (AD-18).
- **Fill order for started Windows** (FR-38, F2): If-time 7 adds a per-Window Fill-order snapshot that `placement(wid)` reads. Its signature stays.
- **Content-Security-Policy** (FR-21, Lisa 2026-11-19): Caddy adds one only if time allows, after If-time 1 to 3. Until then `test_fr21_privacy.py` enforces "no third-party request". Revisit when If-time 3 is merged; the policy then lives in AD-27's headers and needs `'unsafe-inline'` scripts for Next.js without a nonce.
- **Railway deployment and production TLS:** the Caddyfile already has the plain-HTTP mode for Railway (AD-27); the mode is untested in v1, and no story tests it. The deployment, a production database, secrets, a public certificate, one year of HSTS and backups are out of scope for v1 (NFR-1, PRD §9).
- **The D3/D6 make-room flow and the remedy page** (FR-40, FR-42): If-time 7. AD-7 fixes what the Core must already hold.
- **Holds per source address** (FR-35) **and a per-IP sign-in throttle**: neither can be tested meaningfully on localhost. Revisit with If-time 5, or before any real deployment. Behind Caddy, the client address then comes only from Caddy's `X-Forwarded-For`, trusted through uvicorn's `forwarded_allow_ips` for the proxy alone.
- **Door-code lock simulator** (FR-45 to FR-50): Step 2. AD-14 reserves its seam.
- **Performance targets:** none (NFR-7).
- **Dependency audit** (NFR-8): `uv run --with pip-audit pip-audit` and `npm audit` at the freeze. The base images (`caddy:2.11`, `node:24-alpine`, `postgres:18`, `python:3.12-slim`) are scanned at the freeze too; the tool is chosen then.
- **Production deployment, hosting, backups and monitoring:** out of scope. v1 runs only locally (NFR-1, §9).
