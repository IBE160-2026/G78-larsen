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
