# Booking list: Today-lenke (spec)

## 2026-12-04 kl. 10:27 — Lisa Larsen

### Oppgave
Etter `bmad-help` (alle stories i Epic 1–5 er `done`, ship-fasen) ba Lisa om en lenke til dagens dato i datolinjen i bookinglisten, med mobil som utgangspunkt. Bakgrunn: siden B2 går Administrator-linjas «Booking list» til siste viste dag, så det er tungvint å komme tilbake til i dag.

### Plan
- `bmad-build`, ny gren `feat/booking-list-today-link` fra `origin/main` (logg-commiten på `chore/logg-pr-48` ble liggende urørt).
- Undersøkt `BookingList.js`, `copy.js`, `styles.css` og `booking_list.day()`: API-et returnerer allerede `today`, så lenken trenger verken nettleserklokke (AD-4) eller nytt API-felt.
- Spec: [spec-booking-list-today-link.md](../../.docs/implementation-artifacts/spec-booking-list-today-link.md).

### Resultat
- Spec skrevet og godkjent av Lisa («Godkjenn og stopp»), status `ready-for-dev`, route `dispatch`.
- Avgjørelser (Lisa): alle bredder; alltid synlig når `today` er kjent, også på i dag; rekkefølge Previous day · Next day · Today, fordi Today i midten ville få Previous/Next til å se ut som i går/i morgen.
- Ingen kode endret ennå.

### Åpne punkter
- Implementer [spec-booking-list-today-link](../../.docs/implementation-artifacts/spec-booking-list-today-link.md) i en ny `bmad-build`-økt (gren `feat/booking-list-today-link`), deretter telefonsjekk på Samsung A57.

## 2026-12-04 kl. 11:10 — Lisa Larsen

### Oppgave
`/bmad-build feat/booking-list-today-link`: implementere den godkjente spec-en for «Today»-lenken.

### Plan
- Steg 3: implementering i en subagent fra spec-en, deretter kontroll av diff, oppgaver, akseptkriterier og matrise.
- Steg 4: tre uavhengige reviewere (blind, edge case, verifikasjonsgap) og triage.
- Spec: [spec-booking-list-today-link.md](../../.docs/implementation-artifacts/spec-booking-list-today-link.md).

### Resultat
- Første implementering: `copy.js`, `BookingList.js` (ref-en `lastToday`), to kommentarer i `styles.css`, nye e2e-tester i `test_fr16_booking_list.py` og et nytt steg i `history.length`-testen i `test_fr15_sign_in.py`.
  - Første kjøring: 45 bestått, 1 feilet. Ruff er ren.
  - Feilen kom i `test_sign_in_and_out_with_the_keyboard_alone`, som diffen ikke rører. Ved omkjøring besto den 3 av 3 alene og 18 av 18 i modulen, og den besto også på baseline.
- Review fant to intensjonsgap:
  1. Står siden åpen over midnatt, åpner Today fortsatt gårsdagen.
  2. På `?date=<i dag>` laster et klikk på Today ingenting på nytt, fordi `next/link` til samme URL ikke kjører effekten igjen. Spec-en sa «reloads today».
- Lisa valgte «alltid fersk»: hver aktivering av Today spør API-et på nytt.
  - Koden er tilbakestilt. Spec-en er endret i intensjonen (beslutning pluss matriseradene «On today» og «Past midnight»), i Code Map, i Tasks og i Spec Change Log, med en liste over hva som skal beholdes.
  - Fire små review-funn tas med i neste implementering. Triage-loggen med alle 13 funn står i spec-en.
  - Den forrige implementeringen ligger som referansepatch utenfor repoet, i scratchpad.
- To funn er utsatt i `deferred-work.md`: e2e kjøres ikke i CI, og innloggingstesten med tastatur kan være ustabil.
- Lisa valgte «Godkjenn og stopp». Spec-en står som `ready-for-dev`, review-runde 1.

### Åpne punkter
- Implementer den endrede spec-en (Today «alltid fersk») i en ny `bmad-build`-økt på `feat/booking-list-today-link`, deretter telefonsjekk på Samsung A57 (punktet står allerede i issues).
- Sjekk om `test_sign_in_and_out_with_the_keyboard_alone` er ustabil, med gjentatte fulle e2e-kjøringer.
