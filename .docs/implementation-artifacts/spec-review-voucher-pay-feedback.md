---
title: 'Review: Pay never ignores the Voucher field silently'
type: 'bugfix'
created: '2026-12-03'
status: 'done'
baseline_commit: '1451315dc425f607eae40e97f32b3ca483d745fc'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/.docs/implementation-artifacts/spec-4-4-pay-with-a-voucher.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** In the phone test (Lisa, 2026-12-03), Review's Voucher field let Pay go wrong in two silent ways:
- While a Voucher quote is out, pressing Pay does nothing and says nothing (`Review.js:249`). A quote can hang without end, because `api()` has no timeout.
- A code typed but not applied is ignored at Pay, so the Guest pays the whole total by card. Booking `3TGYB3GR` was paid this way although the Voucher had NOK 750 left.

**Approach:** Pay never ignores the Voucher field without telling the Guest. It never charges an amount other than the one the Pay button showed when it was pressed. A quote that gets no answer ends as the existing "could not be checked" Field error.

**Decisions (Lisa, 2026-12-03):**
- **Pay while a quote is out:** Pay waits for the answer and shows it, either the Voucher rows with the new Pay label or the Field error. It does not pay; the Guest presses Pay again.
- **Pay with a typed but unapplied code:** Pay applies the code first. It quotes, shows the rows and the new Pay label, and stops; the Guest presses Pay again.
- Neither needs new copy.

## Boundaries & Constraints

**Always:**
- The Voucher rules of Story 4.4 stand:
  - The API is unchanged.
  - The code is never logged or stored outside the draft.
  - `voucher_invalid` is the one Field error and Error summary entry.
  - Editing the field removes the applied Voucher.
  - Pay sends the Voucher part only from an answered quote.
- Both flows behave the same: seats (`flow="seats"`) and Private sauna (`flow="whole"`).
- No new copy. Every message is existing copy.
- Focus goes where Review's error pattern already sends it: Error summary for errors, Field error otherwise.
- axe passes, and Review works with the keyboard alone.

**Never:**
- No backend change and no change to the quote or booking API.
- No new dependency.
- No change to Landing, Details or Confirmation.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Applied code | Code applied, rows shown | Pay pays as today | — |
| Empty field | No code | Pay pays the whole total by card, as today | — |
| Typed, not applied, valid | Code typed, Apply not pressed, Pay pressed | No payment. The code is applied: Voucher rows and the new Pay label show. A second Pay pays that amount | Focus stays on Pay |
| Typed, not applied, invalid | Mistyped code, Pay pressed | No payment; the `voucher_invalid` Field error and Error summary entry, input kept | Focus to Error summary |
| Quote out | Apply pressed, answer not back, Pay pressed | No payment. When the answer comes, its rows and Pay label (or the Field error) show. A second Pay pays the amount shown | Focus stays on Pay, or goes to the Error summary on `voucher_invalid` |
| Quote hangs | No answer within the time limit | "The voucher could not be checked, please try again."; no Voucher applied; Pay answers again | Field error |

</frozen-after-approval>

## Code Map

- `frontend/components/Review.js`
  - Voucher state at :122-129: `voucherInput`, `applied`, `voucherError`, `quoteSeq`, `quoting`.
  - `quoteVoucher` at :196-223. It drops a stale answer by `seq`, and maps a quote failure to `'invalid'` or `'failed'`.
  - `editVoucher` at :239.
  - `pay` at :248-310. The silent return is at :249, and only `applied` is sent at :267.
  - `payLabel` at :339.
  - The header comment at :26-33 describes the Voucher field. Update it.
- `frontend/lib/api.js:56`: `api()` accepts a `signal`. Use an `AbortController` with a time limit for the quote (planner's choice: 10 s), and map a timeout to `'failed'`.
- `frontend/lib/copy.js`: `VOUCHER_FIELD` and `REVIEW` hold all the copy needed. Do not add any.
- `.docs/planning-artifacts/ux-designs/ux-booking-platform-2026-11-05/EXPERIENCE.md:272-282`: the Review Voucher copy table and its rules. Record the Pay behaviour.
- `tests/e2e/test_fr28_voucher.py`
  - Existing flows to reuse: partial payment by keyboard (:92), invalid codes (:152), stored code requoted and failed check (:259).
  - Delay or hold the quote with Playwright `page.route` on `**/api/vouchers/quote`.
- `tests/e2e/test_fr30_private_sauna.py`: the whole flow. One check that the Private sauna flow behaves the same.

## Tasks & Acceptance

**Execution:**
- [x] `tests/e2e/test_fr28_voucher.py`: add one test per matrix row that changes (typed-not-applied valid and invalid, quote out, quote hangs), plus one Private sauna case. Watch them fail first.
- [x] `frontend/components/Review.js`: Pay handles an unapplied code and a quote that is out, per the decisions. A Pay press that applies or waits must not pay in the same press. Add the quote time limit. Update the header comment.
- [x] `frontend/lib/api.js`, only if the time limit needs it there. Keep the change local to the quote if possible. (Not needed: the quote passes its own `signal`; an abort is `unavailable`, mapped to `failed`.)
- [x] EXPERIENCE.md: the Pay rules (line 282), with no new copy.

**Acceptance Criteria:**
- Given any state of the Voucher field, when the Guest presses Pay, then the amount charged is the one the Pay button showed at that moment, or nothing is charged and the page says why.
- Given the full e2e suite, when it runs, then everything passes.

## Spec Change Log

## Review Triage Log

| # | Layer | Finding | Verdict | Evidence | Route |
|---|-------|---------|---------|----------|-------|
| 1 | blind, edge | `pay()` bumps `focusKey` twice on `invalid` (quote started with `moveFocus=true`, then `pay()` again) | low | Both bumps focus the Error summary, so the Guest sees no harm, but the focus moves twice and the code says it twice. Direct fix: `pay()` starts its own quote with `moveFocus=false`. | patch |
| 2 | blind | The `no_session` recovery `POST /api/session` shares the quote's timeout signal | low | It aborts only if the 10 s limit fires during recovery. The session is then not recreated, and the next quote hits `no_session` again and retries. Direct fix: drop the signal from the recovery call. | patch |
| 3 | blind | `trim()` for the check but the untrimmed code is quoted | false | Apply (`applyVoucher`) and the stored-code requote quote the untrimmed input the same way. A whitespace-only field trims to empty and pays by card, which is correct. The change adds no new mismatch. | reject |
| 4 | blind | Unticked terms: Pay returns on the terms error before applying a typed code | false | Nothing is charged and the page says why (the terms Field error and Error summary), which meets the AC. The next ticked press applies the code. | reject |
| 5 | blind | EXPERIENCE.md timeout bullet omits focus and is vague about "Pay answers again" | low | The test asserts that focus stays on Pay and that the next press quotes again, but the bullet says neither. A doc-only correction. | patch |
| 6 | blind | No-answer test uses `windows[5]` for both the Voucher and the Review | low | The suite passes (29/29), and the existing test at :210 also reviews `windows[5]`. No capacity failure was shown. Changing the index risks colliding with other tests. | reject |
| 7 | blind | The time-limit test waits a real 10 s | low | Real cost (~10 s per run). Fixing it means clock control or a test-only override, which is more than a direct correction. | reject |
| 8 | blind | `test_fr30` imports `_`-prefixed helpers from `test_fr28` | false | Cross-module helper imports between e2e files are the house pattern (e.g. `test_fr11_refusals.py:31`, `test_fr23_accessibility.py:26`). | reject |
| 9 | blind | The Private sauna test has no keyboard, focus or axe checks | false | The spec asks for "one check that the Private sauna flow behaves the same". The page code is shared, and the Book seats tests carry the keyboard, focus and axe checks. | reject |
| 10 | blind | `_bookings_sent` matches `endswith("/api/bookings")` | false | `Review.js:314` posts to exactly `/api/bookings`, with no query string and no trailing slash. | reject |
| 11 | blind | Spec frontmatter/checklist (loop iteration, "watch fail first" unrecorded) | — | Its fix edits this build's spec. | reject |
| 12 | blind | Focus on Pay relies on the button not being disabled while waiting | false | `PrimaryButton` gets `aria-busy`, not `disabled` (`Review.js:524`). The tests assert that focus stays on Pay. | reject |
| 13 | verification-gap | Pay's own `invalid` focus move (the stored-code requote with `moveFocus=false`) is untested | medium (pre-verified) | Only that path relies on the line in `pay()`, and no test presses Pay while a reopen requote of an invalid stored code is out. | patch |
| 14 | verification-gap | CI runs no e2e, so this fix is unguarded by the merge gate | medium (pre-verified) | `.github/workflows/ci.yml:39` uses `--ignore=tests/e2e`. A project-wide choice that predates this change. | defer |
| 15 | edge | Field edited while Pay waits: the awaited quote is `stale` and Pay returns with no message | low | Nothing is charged. The Guest's own edit cleared the Voucher, and the label shows the full amount again, so the page state is truthful. Re-awaiting would add a loop or branch, and typing during the short wait is rare. | reject |
| 16 | edge | The awaited quote promise rejects, so `busy` is stuck | false | `run()` catches every `api()` error, and the recovery call has `.catch`. Nothing else in `run()` throws, so the promise never rejects. | reject |
| 17 | edge | Pay waits on an older quote that a newer quote replaces | false | A newer quote can start only from Apply or Enter (`applyVoucher` returns while `busy.current`) or from the nearest-session requote. Editing only drops the quote; that case is row 15. | reject |
| 18 | edge | AC claim: a stale wait is a silent no-op | low | Same root cause as row 15. | reject |

## Verification

**Commands:**
- `uv run pytest tests/e2e/test_fr28_voucher.py tests/e2e/test_fr30_private_sauna.py tests/e2e/test_fr05_book_and_pay.py`: expected green.
- `uv run pytest`: expected everything green.
- `uv run ruff check .` and `uv run ruff format --check .`: expected clean.

**Manual checks:**
- On a phone: type a code without applying it and press Pay. Then apply a code and press Pay at once.
