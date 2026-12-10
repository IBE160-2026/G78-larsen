# Manual smoke pass — the freeze (December 2026)

One pass by hand through every delivered flow on `main`, before Monday 14 December 12:00, so that a failure can still be fixed by a pull request with green CI. It repeats the smoke pass of 2026-12-01 (`.logs/lisa-larsen/937-2026-12-01-15-49-30-e2e-main.md`) and adds the flows that pass did not touch. The automated tests (`uv run pytest`, also in CI) already cover each flow. This pass checks that the parts work together in a real browser.

**Setup:** `docker compose up --build --wait` on a fresh `main`, then `https://localhost:8443`. Administrator: `admin@saunaloyly.example` / `badstue-admin-test-2026` at `/admin/sign-in`. The Manage links and Voucher codes are in the Outbox (`/admin/outbox`). The README sections «Outbox» and «Prøv å …» describe each step in detail.

**Commit tested:** `________` **Date:** `__.12.2026` **Browser:** `________`

| # | Flow (FR) | Do | Expect | Date | Outcome |
|---|---|---|---|---|---|
| 1 | Landing (FR-1, FR-51) | Open `/`, then on a phone or at 320 px | Both booking choices under the logo; «Before you come»; Terms and Privacy notice open, and their Back link returns | | |
| 2 | Book seats and pay (FR-5–FR-8) | Book 2 seats, pay with the simulated card | Confirmation with the reference; the email in the Outbox has a Manage link | | |
| 3 | Move seats (FR-26) | Manage link → «Move seats», move 1 of 2 seats | Original keeps 1 seat; the moved seat gets a new reference and email; booking list shows «Moved 1 seat …» | | |
| 4 | Give up a seat for a Voucher (FR-27) | Manage link → «Give up seats for a voucher», 1 seat | The Voucher code only in the email; booking list shows «Gave up 1 seat … for a voucher» | | |
| 5 | Pay with the Voucher (FR-28) | Book a new seat and apply the code on Review | «Voucher −NOK …»; a wrong code gives «This voucher code cannot be used.» | | |
| 6 | Book a Private sauna (FR-29, FR-30) | «Book private sauna», pick a sauna and session, pay | «Sauna: …» on Confirmation; the sauna is now unavailable for that session, and Seats left drops | | |
| 7 | Move a Private sauna (FR-33) | Manage link → «Move booking» to another session | «Price … (unchanged)»; Seats left moves between the two sessions | | |
| 8 | Cancel a Private sauna (FR-33) | Manage link → «Cancel booking», choose «A refund» | «Refunded to card»; the sauna is available again | | |
| 9 | Administrator (FR-15–FR-17, FR-31) | Sign in, booking list for the dates above, then Outbox | Every booking and change from rows 2–8 is listed with its status and history; «Saunas» shows the Placement; each email is in the Outbox | | |
| 10 | Sign out (FR-15) | Sign out, then press Back | Sign-in page; no guest data after Back | | |
| 11 | HTTPS (FR-24) | Open `http://localhost:8000` | Redirect to `https://localhost:8443`, no certificate warning once `root.crt` is trusted | | |

Optional, from `.logs/lisa-larsen/issues.md`:

| # | Check | Expect | Date | Outcome |
|---|---|---|---|---|
| A | Screen reader (NVDA or Narrator) on the landing page at 320 px and at 200 % zoom | Each fact is read once | | |
| B | A phone narrower than the Samsung A57 | Nothing cut off, no sideways scrolling | | |

**A failure** is fixed by a pull request with green CI before Monday 14 December 12:00, or recorded in README «Kjente begrensninger». Note the PR or the README line in the Outcome column.
