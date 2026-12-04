---
title: 'Administrator pages on a phone: Booking list columns, emails, Cancelled, and the remembered day'
type: 'bugfix'
created: '2026-12-03'
status: 'draft'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/.docs/planning-artifacts/ux-designs/ux-booking-platform-2026-11-05/DESIGN.md'
  - '{project-root}/.docs/planning-artifacts/ux-designs/ux-booking-platform-2026-11-05/EXPERIENCE.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Lisa's phone check of the Administrator pages (2026-12-03, Samsung A57, Chrome) found: in the Booking list's Seats column numbers and Sauna names do not line up; long emails break inside the name as well as before "@"; a Cancelled Booking is hard to spot because Status is far right; the Outbox scrolls sideways because the "To {email}" line never wraps; and the bar's Booking list link always opens today, so after Outbox the day shown is lost (Back no longer helps, since the session keeps one history entry, AD-27).

**Approach:** Line up the Seats column; break emails before "@" in both pages; mark a Cancelled Booking so it is seen without scrolling, never by colour alone; and let the Booking list link return to the last day shown in this tab, forgotten at Sign out and at a new Sign-in.

## Boundaries & Constraints

**Always:** Keep AD-27: every Administrator navigation still replaces the history entry and `history.length` never grows. The remembered day lives only in this tab's `sessionStorage` (a date, never guest data). Cancelled stays said in words (WCAG 1.4.1); any tint keeps text at 4.5:1. Nothing scrolls the page sideways from 320 px; tables still scroll in their own box.

**Never:** No API or database change. No new dependency. Do not change the guest pages' email breaking (`breakable` keeps its behaviour). Do not remember the day across tabs or sign-ins (no `localStorage`, no cookie).

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Back to the day | Booking list on 16.12.2026 → Outbox → bar's Booking list | Booking list opens on 16.12.2026; `history.length` unchanged | N/A |
| Fresh sign-in | Remembered day exists, then Sign out (or session expires) and Sign in | Booking list opens on the API's today | N/A |
| No day yet | First open after Sign-in | Link goes to `/admin/bookings` (today) | N/A |
| Bad stored value | `sessionStorage` holds a non-date | Ignored; link goes to today | No crash |
| Storage blocked | `sessionStorage` throws | Link goes to today | Swallowed |
| Long email, Outbox | "To fredrikkelangtnavnkjempelangeposttestidag@testepost.no" at 384 px | Breaks before "@"; `main.admin-main` scrollWidth ≤ clientWidth | Part longer than the line may still break (fallback) |

</frozen-after-approval>

## Open Questions

1. **Long email in the Booking table** — the column is about 184 px on a phone, so a long name before "@" does not fit. Options: (A, recommended) never break inside the name or domain: each part stays whole, the Email column grows to fit, and the table scrolls further in its own box; (B) break before "@" first, and only when a part is wider than the column break inside it (today's look for very long names, shorter tables).
2. **Cancelled Booking** — options: (A) light red tint on the whole Booking (its row and its history lines), Status stays last; (B, recommended) tint as A, and Status moves to right after Reference so it shows without scrolling on a phone; (C) Status moves after Reference, no tint.

## Code Map

- `frontend/components/BookingList.js` -- Booking table (columns, `col-email` cell with `breakable`, whole-sauna Seats cell is a plain `<td>` while numbers are `td.num`); `shown` day; write remembered day here when a day loads.
- `frontend/components/AdminBar.js` -- `LINKS` with `<Link replace>`; `signOut` → clear remembered day before `window.location.replace`.
- `frontend/components/SignIn.js:67` -- successful sign-in `router.replace(BOOKING_LIST_PATH)` → clear remembered day first. Line 43 (already signed in) keeps it.
- `frontend/components/Outbox.js` -- `OUTBOX.to(recipient)` line passed to `EmailAsSent` `lines`.
- `frontend/components/EmailAsSent.js` -- renders `lines` as `p.reference-label`; Confirmation also uses it (no lines there).
- `frontend/components/BookingSummary.js:7` -- `breakable(text)` puts `<wbr>` before "@"; reuse, do not change.
- `frontend/lib/draft.js` -- pattern for guarded `sessionStorage` access (try/catch, effects only).
- `frontend/app/styles.css:1838-1895, 2038-2050, 2160-2180` -- `.booking-table` (fixed layout, `td { overflow-wrap: anywhere }`, `.num`, column widths, 960 px min below 1024 px).
- `tests/e2e/test_fr15_sign_in.py:119` -- AD-27 matrix test; Outbox → Booking list step to extend.
- `tests/e2e/test_fr16_booking_list.py:289` -- 320 px scroll-box and email-break test; `test_fr17_outbox.py` -- Outbox tests.
- `EXPERIENCE.md:521, 571` and `DESIGN.md:456` -- After Sign out row, narrow-screen row, Booking table component.

## Tasks & Acceptance

**Execution:**
- [ ] `frontend/lib/admin-day.js` -- new: `rememberDay(iso)`, `rememberedDay()` (ISO-validated or null), `forgetDay()`; one `sessionStorage` key, every call guarded -- one place for the rule.
- [ ] `frontend/components/BookingList.js` -- whole-sauna Seats cell aligned with the numbers (`num`); email cell per Open Question 1; Cancelled per Open Question 2 (row class, column order); `rememberDay` on each successful load -- findings 1-3, 5.
- [ ] `frontend/components/AdminBar.js` -- Booking list link `href` from `rememberedDay()` read in an effect (server render stays `/admin/bookings`), still `replace`; `forgetDay()` before both Sign-out redirects.
- [ ] `frontend/components/SignIn.js` -- `forgetDay()` before the post-sign-in redirect.
- [ ] `frontend/components/Outbox.js` -- recipient through `breakable`; `EmailAsSent` lines accept nodes.
- [ ] `frontend/app/styles.css` -- Seats/email/Cancelled rules; Outbox recipient line wraps (fallback `overflow-wrap: anywhere`).
- [ ] `tests/e2e/test_fr15_sign_in.py` -- matrix: after Outbox, Booking list returns to the last day with `history.length` unchanged; after Sign out and Sign in, today.
- [ ] `tests/e2e/test_fr16_booking_list.py` -- Seats cells share one alignment; a long-email row (raw insert) obeys Open Question 1; a Cancelled row is marked per Open Question 2 and passes axe.
- [ ] `tests/e2e/test_fr17_outbox.py` -- long recipient at 384 and 320 px: breaks before "@", no sideways page scroll.
- [ ] `EXPERIENCE.md`, `DESIGN.md` -- record the remembered day, the Cancelled mark and the email rule.

**Acceptance Criteria:**
- Given a Session with a seat Booking and a Private sauna, when the Booking list shows it, then the number and the Sauna name in Seats share the header's alignment edge.
- Given the full e2e suite, when it runs, then it passes, and axe reports no A or AA failure on the Booking list and Outbox.

## Spec Change Log

## Review Triage Log

## Verification

**Commands:**
- `cd frontend && npm run build` -- expected: builds without errors
- `uv run ruff check . && uv run pytest tests/e2e/test_fr15_sign_in.py tests/e2e/test_fr16_booking_list.py tests/e2e/test_fr17_outbox.py -q` -- expected: all pass
- `uv run pytest -q` -- expected: whole suite passes (e2e included, run locally)

**Manual checks:**
- Phone (Chrome): Seats aligned, emails break before "@", Cancelled visible, Outbox no sideways scroll, Outbox → Booking list keeps the day, Back swipe after Sign out shows no guest data.

## Implementation Notes
