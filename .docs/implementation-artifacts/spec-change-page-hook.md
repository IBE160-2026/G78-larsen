---
title: 'One hook for the Change-page logic (retro F2)'
type: 'refactor'
created: '2026-12-09'
status: 'in-progress'
route: 'dispatch'
baseline_commit: 'eac27fef2efeae50f08eb683e4f2a82eaf2ef30c'
review_loop_iteration: 0
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The four Change pages (`MoveSeats`, `MovePrivateSauna`, `GiveUpSeats`, `CancelPrivateSauna`) each carry a copy of the same logic: read the Booking with abort and 404 → "not available", make/drop the idempotency key, focus the heading on a direct load and the result h1 on success, and the idempotent submit with its refusal handling and refusal-focus counter (epic 1–5 retro F2, action item 2). A fix in one must be made four times.

**Approach:** Extract that logic into one hook, `frontend/components/useChangeStep.js`, and make the four pages use it. Page-specific questions, listings, confirming rows and result screens stay in the pages. No change in behaviour, markup, copy or requests. New e2e tests prove the matrix rows the existing suite does not cover. Merged via PR with green CI.

## Boundaries & Constraints

**Always:** Every request, key slot (`draft:change:<reference>:<action>`), key lifetime rule, Notice, focus move and rendered element stays exactly as today. Each page keeps its own refusal mapping (`moveRefusal` / `wholeMoveRefusal`) and its own list re-reads. `MoveSeats` keeps *not* resetting on `booking_cancelled` (it shows "please try again" and keeps the choices); the other three keep resetting and re-reading the Booking on it.

**Never:** No change to `lib/copy.js`, `lib/draft.js`, `lib/api.js`, the shared components, the backend or the existing tests (new e2e tests for uncovered matrix rows are allowed). No new dependency. No change to `BookSeats`/`Review` or other pages. Do not merge the pages' render trees into a shared layout component.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Wrong kind | Booking `kind` ≠ page's kind | NotAvailable | — |
| Load fails | non-404 error | Notice `MANAGE.loadFailed`, previous booking kept | — |
| Submit OK | 2xx | key dropped, refusal cleared, result shown, focus on result h1 | — |
| No answer / 503 | status 0 or 503 | key kept, refusal Notice, focus to Notice | — |
| 404 on submit | 404 | key dropped, NotAvailable | — |
| Cutoff | `cutoff_passed` | key dropped, Cutoff Notice from `facts.cutoff_at` or `b.cutoff_at`, no refusal | — |
| Reload codes | kind `reload` (+ `booking_cancelled` on three pages) | page choices reset, Booking read again (new key), refusal Notice | — |
| Stay codes | other codes | choices kept, page's own re-read (MoveSeats `no_seat_free`; MovePrivateSauna list codes), refusal Notice | — |
| Double click | submit while sending | second call ignored | — |

</frozen-after-approval>

## Code Map

- `frontend/components/MoveSeats.js` -- duplicated blocks: state `load/reloadKey/busy/refusal/cutoffAt/result` + refs (43-61), `open` (64), Booking read (67-90), key drop on leave (92-93), focus effects (95-103), `confirm` (169-213). `reloadKey` is also a dependency of the windows effect (122).
- `frontend/components/MovePrivateSauna.js` -- same blocks (124-184, 293-338); its move-list effect sets `not_available` on 404 (223-225); `reloadKey` used by the facts effect (201).
- `frontend/components/GiveUpSeats.js` -- same blocks (44-95, 99-137).
- `frontend/components/CancelPrivateSauna.js` -- same blocks (79-128, 132-170).
- `frontend/lib/draft.js` -- `changeKey(reference, action)`, `dropChangeKey(reference, action)`: reuse, do not change.
- `frontend/lib/api.js` -- `api`, `ApiError` (`status`, `code`, `facts`): reuse.
- `tests/e2e/test_fr26_move.py`, `test_fr27_voucher.py`, `test_fr33_whole_move.py`, `test_fr33_whole_cancel.py`, `test_fr25_manage.py` -- behaviour net; must pass unchanged.
- `tests/e2e/test_fr25_manage.py` (`UNAVAILABLE`, `test_a_failed_read_shows_the_heading_and_a_notice_not_not_available`) -- pattern for faking an answer with `page.route(...).fulfill(...)`; `tests/e2e/guest.py` and the four Change-page test files show how a test makes a Booking and opens a Change page.
- No e2e test today covers these matrix rows on a Change page: Load fails, 404 on submit, No answer / 503 on submit, `booking_cancelled` (Reload codes vs MoveSeats' Stay), Double click.

## Tasks & Acceptance

**Execution:**
- [x] `frontend/components/useChangeStep.js` -- new hook `useChangeStep({ reference, kind, action, refusalOf, reloadCodes = [], onLoaded, onReset, onStay })` returning `{ load, b, open, reloadKey, busy, refusal, setRefusal, cutoffAt, result, heading, resultHeading, notAvailable, submit }`; `submit(path, body)` does the idempotent POST with `version: b.version` added -- one copy of the shared logic.
- [x] `frontend/components/MoveSeats.js` -- use the hook; `onLoaded` sets Seats to 1 for a one-Seat Booking; `onReset` clears date/text/month/window/seats; `onStay` bumps `windowsKey` on `no_seat_free`; no `reloadCodes`.
- [x] `frontend/components/MovePrivateSauna.js` -- use the hook with `reloadCodes: ['booking_cancelled']`; `onStay` bumps `listKey` on the four list codes; move-list 404 calls `notAvailable()`.
- [x] `frontend/components/GiveUpSeats.js` -- use the hook with `reloadCodes: ['booking_cancelled']`; `onLoaded` as MoveSeats; `onReset` clears Seats.
- [x] `frontend/components/CancelPrivateSauna.js` -- use the hook with `reloadCodes: ['booking_cancelled']`; `onReset` clears the remedy.
- [x] Update each page's header comment to point at the hook for the shared rules instead of repeating them.
- [x] `tests/e2e/test_f2_change_step.py` -- new e2e tests, one or more per uncovered row, faking the API answer with `page.route` as `test_fr25_manage.py` does: (a) Load fails: a non-404 answer to the Booking read on a Change page shows Notice `MANAGE.loadFailed` and the page heading, not NotAvailable; (b) 404 on submit: NotAvailable is shown; (c) 503 on submit: refusal Notice gets focus, and a second submit sends the same `Idempotency-Key` as the first (key kept); (d) `booking_cancelled` on submit: on MoveSeats the choices stay and the Booking is not read again; on one of the three other pages the choices reset and the Booking is read again; (e) Double click: two fast clicks on the confirm button send one POST. Cover each row on at least one page; parametrize (b) and (c) over all four pages where cheap. Tests must pass on this branch and, for (d) and (e), are written from the matrix, never adjusted to the code.
- [x] `.docs/implementation-artifacts/sprint-status.yaml` (`epic-5-retro-item-2-…`) -- the item gets `status: done` with a note naming the PR. `.docs/sensorveiledning-kravsporing.md` is the delivered guide and is not changed.

**Acceptance Criteria:**
- Given the four pages, when searching them for `changeKey(`, `dropChangeKey(`, `new AbortController` around `/api/manage/{reference}` and the refusal counter `prev?.n`, then each appears only in `useChangeStep.js`.
- Given the change, when the e2e tests for FR-25, FR-26, FR-27, FR-28 and FR-33 run, then they pass unchanged.
- Given `tests/e2e/test_f2_change_step.py`, when it runs, then every test passes and each of the five uncovered matrix rows has at least one passing test.
- Given the change, when `npm --prefix frontend run build` runs, then it succeeds with no new warnings.

## Implementation Notes

- 2026-12-09: deferred past delivery (Lisa). The hook was built and the six e2e files passed, but no e2e test covers five matrix rows (load fails, 404 on submit, no answer/503 on submit, `booking_cancelled`, double click) and the spec forbids changing tests, so the change is not merged before the feature stop. The code is parked on the local branch `feat/change-page-hook` (`bc988d9`); resume there with tests for those rows.
- `submit(path, body)` takes the path after `/api/manage/{reference}` (e.g. `/seats/move`); the hook adds `version: b.version` last, so the POST body keeps its old key order. The page's `confirm` keeps the `ready` guard; the hook keeps the `sending` guard.
- The remaining `new AbortController` in MoveSeats (`/api/windows`) and MovePrivateSauna (`/api/windows`, `/whole/move-list`) are page listings, not the Booking read.
- `sprint-status.yaml` names the PR number; check the next free number when the PR is opened (#91 or later as of 2026-12-30).

## Spec Change Log

- 2026-12-30 (Lisa, renegotiated frozen intent): new e2e tests for the five uncovered matrix rows are allowed (existing tests unchanged); the 11 December deadline is dropped; the docs task is cut to `sprint-status.yaml` only, since the sensor guide is the delivered document. The branch was rebased onto `main` (`eac27fe`), so `baseline_commit` moved from `ff335c8` to `eac27fe`; the refactor commit is now the branch's only commit on top of it.

## Review Triage Log

## Design Notes

Callbacks are read through a ref inside the hook, so pages may pass inline functions without re-running the Booking read; the read depends only on `reference` and the internal `reloadKey`, as today. `submit` keeps the `sending` ref guard and sets `busy` around the request. Order inside the catch stays: drop key unless status 0/503 → 404 → cutoff → (reset + reload) or `onStay(code)` → refusal counter.

## Verification

**Commands:**
- `npm --prefix frontend run build` -- expected: build succeeds
- `uv run pytest tests/e2e/test_fr25_manage.py tests/e2e/test_fr26_move.py tests/e2e/test_fr27_voucher.py tests/e2e/test_fr28_voucher.py tests/e2e/test_fr33_whole_move.py tests/e2e/test_fr33_whole_cancel.py tests/e2e/test_f2_change_step.py -q` -- expected: all pass
- `uv run pytest --ignore=tests/e2e -q` -- expected: all pass (no backend change)
