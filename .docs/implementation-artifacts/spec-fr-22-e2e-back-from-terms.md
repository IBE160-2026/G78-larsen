---
title: 'FR-22 e2e: Back from Terms and the Privacy notice no longer races the focus move'
type: 'bugfix'
created: '2026-12-11'
status: 'done'
route: 'oneshot'
review_loop_iteration: 0
context: []
---

<frozen-after-approval reason="human-owned intent â€” do not modify unless human renegotiates">

## Intent

**Problem:** `tests/e2e/test_fr22_terms_privacy_a11y.py::test_back_from_terms_and_the_privacy_notice_returns_to_review_with_everything_kept` failed once in CI on PR #77 (`wait_for_url` on `/privacy` used its 30 s) and passed on a rerun. Suspected cause: after each client navigation the test starts pressing Tab as soon as the URL changes, while `FocusMover` moves focus to the new page's h1 in a passive effect that can run later. If it runs after `tab_to` has reached the link, Enter is pressed on the h1 and nothing navigates.

**Approach:** After each client navigation in this test, wait until the new page's h1 has focus (FocusMover has run, AD-17) before tabbing, as the other e2e flows already do. Show that the race is the cause with a temporary test that delays the h1 focus, then delete it. No app change.

</frozen-after-approval>

## Implementation Notes

- Each `wait_for_url` after a client navigation (Review â†’ Terms, Terms â†’ Privacy notice, Back â†’ Terms, Back â†’ Review) is followed by a wait for focus on the h1 with the expected text, as in `test_every_link_can_be_reached_and_followed_with_the_keyboard`.
- Cause confirmed: (1) the CI failure screenshot (artifact `e2e-test-results` of run 48869706335, attempt 1) shows Terms scrolled to the top with focus on the h1 "Booking terms", not on the "Privacy notice" link further down: the h1 took focus after `tab_to` had reached the link, so Enter landed on the h1. (2) A temporary trace of `focusin`/`keydown`/`pushState` showed `wait_for_url("/terms")` returning with focus still on `BODY` in 1 of 3 local runs, the h1 focus following 4 ms later. Temporary tests that delayed the h1 focus artificially (fixed delays 30â€“250 ms, and 1â€“10 ms after the link took focus) did not hit the ~6 ms window between `tab_to`'s focus check and Enter; they were deleted. Deviation from the Approach: the failure was not reproduced on demand; the cause rests on the CI screenshot and the trace, and the fix can only be confirmed by CI over time.
- Changed: `tests/e2e/test_fr22_terms_privacy_a11y.py` only â€” new `_wait_for_h1_focus(page, text)` (also reused by `test_every_link_can_be_reached_and_followed_with_the_keyboard`, same check as before), called after each of the four navigations; the final Review h1 check is now the last loop step. No app change.
- Verified: ruff ok; the module 33 passed; 10 consecutive runs of the 10 selected tests (`back_from_terms` + the 9 `every_link` cases), all passed. The old test never failed locally either, so this shows no regression, not the fix.

## Review Triage Log

| # | Finding | Verdict | Route | Evidence |
|---|---|---|---|---|
| 1 | Same race in `test_fr23_keyboard_and_zoom.py` (Book seats â†’ Details, `tab_to(#name)` then typing) | medium | defer | Real: client navigation, no wait for the h1 focus before typing. Pre-existing, not touched by this change. |
| 2 | Helper belongs in `a11y.py`; other modules' `tagName === 'H1'` checks can match the previous page's h1 | low | reject | The old page's h1 is unmounted on navigation, so focus falls to `BODY`, not to it; moving the helper only pays off with finding 1. |
| 3 | Frozen Approach (reproduce with a delay) not carried out, notes say "confirmed" | low | patch | Notes now state the deviation. |
| 4 | Verification cannot show the fix; "10 Ã— 10" unclear | low | patch | Notes reworded. |
| 5 | Status still `in-progress` | false | reject | Set to `done` when the spec is finalized (this step). |
| 6 | No session log | false | reject | Written at the end of the session, on this branch. |
| 7 | Docstring says focus "jumps back" and names only Enter | low | patch | Reworded. |
| 8 | Back (popstate) may not move focus to the h1 | false | reject | FocusMover runs on every pathname change; 100+ local passes of the Back steps. |
| 9 | Helper timeout gives a bare 30 s `TimeoutError` | low | reject | Rare; the failure screenshot already shows where focus is. |
