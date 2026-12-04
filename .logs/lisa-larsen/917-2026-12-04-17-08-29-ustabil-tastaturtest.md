# Ustabil tastaturtest

## 2026-12-04 kl. 17:08 — Lisa Larsen

### Oppgave
Finn ut om e2e-testen `test_sign_in_and_out_with_the_keyboard_alone` er ustabil. Planen var flere fulle e2e-kjøringer. Den feilet én gang 2026-12-04 med «no element has focus after the key press», se [booking-list-today-lenke-spec](918-2026-12-04-10-27-50-booking-list-today-lenke-spec.md).

### Plan
- Fem fulle e2e-kjøringer på rad i bakgrunnen, med en JUnit-rapport fra hver.
- Mens de går: les testen og koden testen bruker, og finn en mulig årsak.
- Etter at kjøringene ble stoppet fordi maskinen gikk tom for minne valgte Lisa å bekrefte årsaken med et målrettet eksperiment i stedet.

### Resultat
- Fulle e2e-kjøringer:
  - Kjøring 1: 312 av 312 bestått, 17 min.
  - Kjøring 2: stoppet ved omtrent 300 av 312, uten feil fram dit. Tastaturtesten er test nr. 103 og besto.
  - Kjøring 3–5 ble aldri startet. Claude Code stoppet bakgrunnsjobben fordi maskinen var nesten tom for minne. `booking_e2e`-stakken ble tatt ned med `docker compose -p booking_e2e down -v`.
- Årsaken er et kappløp i testen, ikke i appen:
  - Testen trykker Enter på **Sign out** gjennom `a11y.press`, og den sjekker etterpå at et element har synlig fokus (`tests/e2e/a11y.py:87`).
  - `signOut` i `frontend/components/AdminBar.js:54` venter på `POST /api/admin/sign-out` og kaller så `window.location.replace('/admin/sign-in')`.
  - Ser fokussjekken knappen før navigeringen, består testen. Kommer svaret først, har det nye Sign-in-dokumentet ingen fokus (`body`). `_focus_state` venter da forgjeves i 3 s og feiler med akkurat denne meldingen.
- Eksperimentet ble kjørt med en midlertidig testfil som er slettet og aldri committet:
  - Ingen pause mellom Enter og fokussjekken: 3 av 3 bestått.
  - 300 ms pause: 3 av 3 feilet med «no element has focus after the key press».
- Ingen andre e2e-tester trykker Enter på Sign out gjennom `a11y.press`.
- Ingen kode er endret. Grenen `chore/logg-ustabil-tastaturtest` er laget fra `chore/logg-pr-49`, så den har også loggcommiten `eef97f5`.

### Åpne punkter
- Rett `test_sign_in_and_out_with_the_keyboard_alone` (`tests/e2e/test_fr15_sign_in.py:87`): trykk Enter på Sign out med `page.keyboard.press` i `page.expect_navigation()` (eller vent på `SIGN_IN`), og sjekk fokusringen på knappen før trykket. Oppdater også punktet i `deferred-work.md` med årsaken.

## 2026-12-04 kl. 17:15 — Lisa Larsen

### Oppgave
Rett kappløpet i `test_sign_in_and_out_with_the_keyboard_alone` på en `fix/`-gren.

### Plan
- Lag en hjelper i `tests/e2e/a11y.py` for et tastetrykk som laster en ny side. Den sjekker fokusringen før trykket og venter på navigeringen, slik at regelen om at hvert tastetrykk går gjennom `a11y` fortsatt holder.
- Bruk hjelperen på Enter på Sign out, og kjør testen gjentatte ganger med raskt og sakte svar.

### Resultat
- Gren `fix/sign-out-keyboard-race`, laget fra `chore/logg-ustabil-tastaturtest`, så loggcommitene `eef97f5` og `2744dfb` er også med. Commit `a815f3e`:
  - `tests/e2e/a11y.py`: ny `press_to_leave(page, key, url)`. Den kaller `assert_focus_visible` før trykket og trykker så inne i `page.expect_navigation(url=url)`.
  - `tests/e2e/test_fr15_sign_in.py:87`: `a11y.press_to_leave(page, "Enter", base_url + SIGN_IN)` erstatter `a11y.press` og `wait_for_url`.
  - `deferred-work.md`: punktet om testen har fått `status: resolved 2026-12-04` med årsaken.
- Verifisering:
  - Testen ble kjørt 13 ganger fra en midlertidig fil som er slettet. Alle 13 besto, også de 3 der `/api/admin/sign-out` var forsinket med 2 s.
  - Hele `test_fr15_sign_in.py`: 18 av 18 bestått.
  - `ruff check` og `ruff format --check` er rene.
  - Hele e2e-suiten én gang etter rettingen: 312 av 312 bestått på 17 min. Stakken ble tatt ned etterpå.
- Lukket i `issues.md`: rettingen av kappløpet.
- Pushet og PR opprettet: [#50](https://github.com/IBE160-2026/G78-larsen/pull/50). CI (ruff og API-tester) er grønn. Merget med merge-commit `c7f5837` etter Lisas beskjed.

### Åpne punkter
Ingen.
