---
title: 'F8: wait for the Sessions read, not for time or a transient list'
type: 'bugfix'
created: '2026-12-04'
status: 'done'
route: 'oneshot'
review_loop_iteration: 0
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Two e2e flows on Book seats are timing-sensitive (F8, epic 1–5 retro, action item 7): Tab after changing Seats (`test_fr02_book_seats.py`, `test_fr05_book_and_pay.py`) waits for `networkidle`, and `test_book_seats_error_summary_links_focus_fields_clear_of_the_bar` failed once under full load (log 925: "fieldset bottom 599 > bar top 522"). The cause, found 2026-12-04 by logging requests: after a date is entered, `BookSeats` renders `.session-rows` once *empty* before its effect sets `loading` and sends `/api/windows?date=…`; `wait_for_selector(".session-rows")` can match that render, so the test goes on while the Sessions load, "Choose a session" finds no radio and focuses the whole `#sessions` fieldset, which then grows under the bar when the rows arrive.

**Approach:** One shared e2e helper that wraps the action which makes Book seats read the Sessions: it waits for that `/api/windows` response (with `date=` and, when given, `seats=N`) and then for drawn rows with no loading text. Use it in every place that today waits for `.session-rows` or `networkidle` after a date or Seats change on Book seats. Test code only; the app is not changed.

</frozen-after-approval>

## Implementation Notes

- Branch `fix/f8-e2e-state-waits` from `origin/main`. Test code only; no app file changed.
- Cause found with a temporary request log (never committed): after Enter in `#date`, `.session-rows` appeared before the `/api/windows?date=…` response in 3 of 6 runs. `BookSeats` renders once with the date set and the old status before its effect sets `loading` (`frontend/components/BookSeats.js:100-133`); `SessionList` then draws an empty `.session-rows`.
- Proof (temporary test, deleted): with the date read delayed 800 ms in the page, the old wait sent "Choose a session" to `FIELDSET#sessions` in 2 of 3 runs (`focusRadio` falls back to the fieldset when no radio exists); with the helper the first Session radio had focus in 3 of 3. That fieldset then grows under the bar when the rows arrive: log 925's "fieldset bottom 599 > bar top 522".
- New `sessions_read(page, seats=None)` in `tests/e2e/guest.py`: a context manager around the action; waits for the `/api/windows?…date=…` response (with `seats=N` when given), then for a `#sessions .session-row` with no `#sessions .loading`. After a change of number the old rows are still drawn, so the response wait comes first.
- 13 uses, replacing every `.session-rows` or `networkidle` wait after a date, a number or a reload with a draft on Book seats: `test_fr02_book_seats.py` ×4 (`choose_by_typing`, the keyboard test ×2, the reload test), `test_fr05_book_and_pay.py` ×2 (keyboard test), `test_fr23_keyboard_and_zoom.py` ×4 (`choose` ×2, the tab-order reload, the Seats-left names test), `test_fr51_action_bar.py` ×3 (`choose_seats_and_session` ×2, the error-summary test). The two existing `expect_response(... "seats=2" ...)` blocks now use the helper too.
- Left as they are, because no Sessions read follows: the `networkidle` waits in `test_fr02_book_seats.py` (cookies after Book seats opens; a draft date that has left the horizon, whose read is refused) and `test_fr05_book_and_pay.py` (the empty draft written on open, the new draft after a paid Booking).
- `choose_by_typing` wraps only the Seats click: its read replaces the date-only read (the effect aborts the older one), so the date read need not be awaited.
- `uv run ruff check tests/e2e`, `ruff format --check` clean; the four files: 57 passed (2 min 42 s) before review.
- After the review patches: `uv run pytest tests/e2e -q` → 312 passed (15 min 43 s); the `booking_e2e` stack was taken down.

## Review Triage Log

Blind Hunter, one pass, 9 findings:

- **low, patched** — `seats` matched by substring (`seats=1` would match `seats=10`). Only 2 and 3 are passed today, so it never misfired; `is_read` now parses the query (`parse_qs`) and checks the path.
- **medium, patched** — `test_the_session_list_names_each_row_with_its_seats_left` (`test_fr23_keyboard_and_zoom.py`) still waited for `networkidle` after the Seats click; now `sessions_read(page, 2)`.
- **medium, patched** — the tab-order test's reload with a draft (`test_fr23_keyboard_and_zoom.py`) used `networkidle`; now `sessions_read(page, 2)` like the fr02 reload test.
- **low, patched** — the notes said "13 places" but listed 11 uses; corrected after the two patches above, with the waits deliberately left named.
- **low, patched** — a failed read only timed out in `wait_for_function`; the helper now asserts `response.ok` with the status and URL first. A date with no rows still waits for the default timeout; every caller uses a date with drawn rows.
- **medium, patched (in part)** — not shown under load: the full e2e suite was run once after the patches (see Implementation Notes). A committed test that slows the date read and guards the helper is deferred (`deferred-work.md`).
- **low, rejected** — `choose_by_typing` does not wrap the date Enter: the Seats read aborts and replaces the date read, so nothing waits on it; recorded in the notes.
- **false** — splitting `sessions_read` out of the `# noqa: F401` import in `test_fr05_book_and_pay.py`: ruff's import sorting (I001) merges the two lines again, so a separate line cannot stand without disabling a rule.
- **low, rejected** — spec status, a separate Verification section, the docstring on a draft without a date, the session log: the status is set at finalize, the session log is written at the end of the session, and no caller reloads with a draft without a date.
