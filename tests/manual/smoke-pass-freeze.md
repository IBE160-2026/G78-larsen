# Manual smoke pass — the freeze (December 2026)

One pass by hand through every delivered flow on `main`, before Monday 14 December 12:00, so that a failure can still be fixed by a pull request with green CI. It repeats the smoke pass of 2026-12-01 (`.logs/lisa-larsen/937-2026-12-01-15-49-30-e2e-main.md`) and adds the flows that pass did not touch. The automated tests (`uv run pytest`, also in CI) already cover each flow. This pass checks that the parts work together in a real browser.

**Setup:** `docker compose up --build --wait` on a fresh `main`, then `https://localhost:8443`. Administrator: `admin@saunaloyly.example` / `badstue-admin-test-2026` at `/admin/sign-in`. The Manage links and Voucher codes are in the Outbox (`/admin/outbox`). The README sections «Outbox» and «Prøv å …» describe each step in detail.

**Commit tested:** `5538709` **Date:** `12.12.2026` **Browser:** laptop (Windows 11) and Chrome on a Samsung A57, both against the stack from `main` opened over the LAN (`https://192.168.0.3:8443`, a temporary override outside the repo; row 11 on `localhost`)

| # | Flow (FR) | Do | Expect | Date | Outcome |
|---|---|---|---|---|---|
| 1 | Landing (FR-1, FR-51) | Open `/`, then on a phone or at 320 px | Both booking choices under the logo; «Before you come»; Terms and Privacy notice open, and their Back link returns | 12.12.2026 | Passed on the laptop, the stacked layout included, and on the phone |
| 2 | Book seats and pay (FR-5–FR-8) | Book 2 seats, pay with the simulated card | Confirmation with the reference; the email in the Outbox has a Manage link | 12.12.2026 | Passed on the laptop and the phone: 2 seats, Confirmation with the reference, the email with the Manage link in the Outbox |
| 3 | Move seats (FR-26) | Manage link → «Move seats», move 1 of 2 seats | Original keeps 1 seat; the moved seat gets a new reference and email; booking list shows «Moved 1 seat …» | 12.12.2026 | Passed: new reference and email; booking list «Moved 1 seat on 12.12.2026 21:34 from 24.12.2026 20:30–22:00 to 28.12.2026 17:30–19:00 · new booking P3P4V5ED» |
| 4 | Give up a seat for a Voucher (FR-27) | Manage link → «Give up seats for a voucher», 1 seat | The Voucher code only in the email; booking list shows «Gave up 1 seat … for a voucher» | 12.12.2026 | Passed: the code only in the email; booking list «Gave up 1 seat on 12.12.2026 22:21 for a voucher of NOK 250» |
| 5 | Pay with the Voucher (FR-28) | Book a new seat and apply the code on Review | «Voucher −NOK …»; a wrong code gives «This voucher code cannot be used.» | 12.12.2026 | Passed: a code typed but not applied is applied at the first Book (after the Terms box), showing «Voucher −NOK 250» and «Book with voucher»; the second press books. A wrong code gives «This voucher code cannot be used. …» |
| 6 | Book a Private sauna (FR-29, FR-30) | «Book private sauna», pick a sauna and session, pay | «Sauna: …» on Confirmation; the sauna is now unavailable for that session, and Seats left drops | 12.12.2026 | Passed on the phone: Kajo on 04.01.2027 16:00; Kajo then unavailable for that session, Seats left 44 → 32 |
| 7 | Move a Private sauna (FR-33) | Manage link → «Move booking» to another session | «Price … (unchanged)»; Seats left moves between the two sessions | 12.12.2026 | Passed on the phone: only Kajo has sessions (the other Saunas show the other-price text); «Price NOK 3150 (unchanged)»; email «Booking changed»; Kajo and Seats left moved from 04.01.2027 16:00 to 20.12.2026 10:00 |
| 8 | Cancel a Private sauna (FR-33) | Manage link → «Cancel booking», choose «A refund» | «Refunded to card»; the sauna is available again | 12.12.2026 | Passed on the laptop: «Refunded to card: NOK 3150»; Kajo available again and 44 Seats left on 20.12.2026 10:00 |
| 9 | Administrator (FR-15–FR-17, FR-31) | Sign in, booking list for the dates above, then Outbox | Every booking and change from rows 2–8 is listed with its status and history; «Saunas» shows the Placement; each email is in the Outbox | 12.12.2026 | Passed: every booking and change listed with status and history. The moved and cancelled Private sauna (C8BDJHH4) is listed only on its last session, 20.12.2026 10:00, with «Moved on … from Kajo 04.01.2027 …» under it: a moved Private sauna stays one booking (EXPERIENCE.md). «Saunas» shows the Placement, e.g. «Löyly — Booked whole · 6N4GAG4W» with Seats left 34 of 34. From the booking list to the Outbox and back, the list opens on the same date as before |
| 10 | Sign out (FR-15) | Sign out, then press Back | Sign-in page; no guest data after Back | 12.12.2026 | Passed on the laptop (Back, Alt+Left) and the phone (Back, swipe): Back leaves the Administrator pages for the page before Sign-in; no guest data |
| 11 | HTTPS (FR-24) | Open `http://localhost:8000` | Redirect to `https://localhost:8443`, no certificate warning once `root.crt` is trusted | 12.12.2026 | Passed on the laptop: redirect to `https://localhost:8443/` |

Optional, from `.logs/lisa-larsen/issues.md`:

| # | Check | Expect | Date | Outcome |
|---|---|---|---|---|
| A | Screen reader (NVDA or Narrator) on the landing page at 320 px and at 200 % zoom | Each fact is read once | | |
| B | A phone narrower than the Samsung A57 | Nothing cut off, no sideways scrolling | | |

**A failure** is fixed by a pull request with green CI before Monday 14 December 12:00, or recorded in README «Kjente begrensninger». Note the PR or the README line in the Outcome column.
