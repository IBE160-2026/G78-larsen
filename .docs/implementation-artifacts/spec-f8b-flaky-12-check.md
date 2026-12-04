---
title: 'F8b: keep the booking reference out of the "12" check'
type: 'bugfix'
created: '2026-12-04'
status: 'done'
route: 'oneshot'
review_loop_iteration: 0
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** `test_the_email_names_the_sauna_and_the_whole_sauna_terms` in `tests/test_fr29_whole_booking.py:174` asserts that no email line before "Manage your booking" contains "12" (Kajo's Seats must never show). The booking reference is in those lines and is 8 random Crockford base32 characters, so the test fails in about 0.68 % of runs (F8b, epic 1–5 retro).

**Approach:** Remove the booking reference from each line before looking for "12" (`line.replace(ref, "")`), so the check still catches the Sauna's Seats anywhere else in those lines.

</frozen-after-approval>

## Implementation Notes

- Changed only `tests/test_fr29_whole_booking.py:174-175`: each line has `ref` removed before the "12" search; a comment names F8b. Branch `fix/f8b-flaky-12-check` from `origin/main`.
- The other lines before "Manage your booking" (date, session, sauna, total, email) contain no "12", so the check stays meaningful.
- `uv run pytest tests/test_fr29_whole_booking.py -q` → 41 passed.
- Review patches: the comment now says "Capacity" as the retro and the line above do; `epic-1-5-retro-2026-12-04.md` marks F8b fixed (`:76`, `:128`). `sprint-status.yaml` has no F8b entry.
- A grep found no other test that searches an email or page for digits while the random reference is present.
- Why `replace` rather than skipping the reference line: the "Booking reference: " label is still searched, so only the random part is excluded.

## Review Triage Log

- Nothing forces a reference containing "12" — low, rejected: the API runs as a `serve` subprocess (`tests/conftest.py:202`), so `reference.candidate` cannot be monkeypatched from the test; a guard would need new test infrastructure for a one-expression fix whose failure mode is only the old 0.68 % flake.
- Spec unfinished (empty notes, status in-progress) — false: the reviewer read the spec mid-step; notes and status are filled in by this step.
- Spec cites line 174, the assert is now on 175 — low, rejected: the citation is the frozen problem statement and matches the retro's historical reference.
- F8b not marked fixed in the retro — low, patched (`epic-1-5-retro-2026-12-04.md:76`, `:128`).
- Comment says "Seats", retro and line above say "Capacity" — low, patched.
- Session log missing, work uncommitted — false: logged and committed at the end of this workflow, per CLAUDE.md.
- Spec does not say why `replace` was chosen or whether other tests share the pattern — low, patched in Implementation Notes.
