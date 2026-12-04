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

## 2026-12-04 kl. 11:57 — Lisa Larsen

### Oppgave
`/bmad-build feat/booking-list-today-link`: implementere den endrede spec-en for «Today»-lenken, der Today alltid spør API-et på nytt.

### Plan
- Steg 3: en subagent implementerer fra spec-en, deretter kontroll av diff, oppgaver og matrise, og egen kjøring av verifiseringen.
- Steg 4: tre uavhengige reviewere (blind, edge case, verifikasjonsgap), triage, og patcher via den samme subagenten.
- Spec: [spec-booking-list-today-link.md](../../.docs/implementation-artifacts/spec-booking-list-today-link.md). Den står nå som `done`.

### Resultat
- **Kode:**
  - `BookingList.js`: all lesing går gjennom én `read(day, then)` med et løpenummer (`reads`), slik at bare det siste svaret vises.
  - `goToday` leser uten `?date` og bytter adresse bare når svaret gir en annen dag. Effekten hopper over den andre lesingen (`answered`).
  - Med en modifikatortast beholder klikket nettleserens vanlige oppførsel.
  - `copy.js` har fått `BOOKING_LIST.today`. I `styles.css` er bare to kommentarer endret.
- **Tester:**
  - I `test_fr16_booking_list.py`: annen dag med tastatur (ingen ny lesing av samme dag), i dag, over midnatt, første lasting og feilet lesing, sent Today-svar etter dagbytte, bar `/admin/bookings`, og layout ved 320 px og 200 % zoom.
  - I `test_fr15_sign_in.py`: et nytt steg i `history.length`-testen.
- **Review:** funnene er ført som rad 14–26 i specens triage-logg.
  - Seks er rettet: oppryddingen i effektens hopp-over-gren, og fem tester.
  - Ett er utsatt i `deferred-work.md`: modifikatorklikk på Today er ikke testet, og en ny fane kan åpne en gammel `today`.
  - Fem er avvist, og raden for CI-dekning er overført fra rad 12.
- **Verifisering:** 50 bestått i `test_fr16_booking_list.py` og `test_fr15_sign_in.py`, og ruff er ren. Dette er to fulle kjøringer på rad uten feil i `test_sign_in_and_out_with_the_keyboard_alone`.
- **Commit:** `11e304778d4d5eec652114fdd685b9aaa75edee2` på `feat/booking-list-today-link`. Ikke pushet, ingen PR ennå.
- **Telefonsjekk klargjort:** stakken er bygget fra `feat/booking-list-today-link` med det samme midlertidige LAN-oppsettet som før. Det ligger i scratchpad: `compose.lan.yml` og `Caddyfile.lan` med `default_sni 192.168.0.3`, `SITE_ADDRESS` er `localhost:8443, 192.168.0.3:8443`, og `BP_BASE_URL` er `https://192.168.0.3:8443`. Alle fire containere er healthy, og `https://192.168.0.3:8443` svarer 200.

### Åpne punkter
- Telefonsjekk på Samsung A57: datolinjen med Today får plass eller brytes pent, og Today virker fra en annen dag og på i dag.
- Modifikatorklikk på Today er ikke testet, og en ny fane åpner sist kjente `today` (står i `deferred-work.md`).
- Sjekk om `test_sign_in_and_out_with_the_keyboard_alone` er ustabil. Punktet står allerede, og to nye fulle kjøringer har bestått.
- Sett stakken tilbake til localhost med `docker compose up -d` etter telefonsjekken.

## 2026-12-04 kl. 12:25 — Lisa Larsen

### Oppgave
Klargjøre og gjennomføre telefonsjekken av «Today»-lenken på Samsung A57.

### Plan
- LAN-stakken fra `feat/booking-list-today-link` (se forrige seksjon). Lisa sjekket punkt 1–5: plass i datolinjen, Today fra en annen dag, Today på i dag, Outbox og tilbake, og tilbake-sveip.

### Resultat
- Telefonsjekken på A57 er bestått, og alle fem punktene virker som beskrevet:
  - Datolinjen med Previous day, Next day og Today får plass.
  - Today fra en annen dag viser i dag, og Today på i dag laster listen på nytt.
  - Outbox og så Booking list viser i dag.
  - Tilbake-sveipet går ikke mellom dagene.
- Lisa testet også Sign out. Sveipet fra høyre mot venstre viser innloggingssiden, ikke Booking list, og en ny innlogging går til dagens dato.
- Stakken er satt tilbake til localhost med `docker compose up -d`. Proxy er på `127.0.0.1:8443/8000`, og `https://192.168.0.3:8443` svarer ikke lenger.
- Lisa testet Ctrl-klikk og midtklikk på Today manuelt, og begge virker. Det finnes fortsatt ingen automatisk test; punktet står i `deferred-work.md`.
- Innloggingstesten med tastatur: fire nye fulle kjøringer av `test_fr16_booking_list.py` og `test_fr15_sign_in.py`, med 50 bestått hver gang. Til sammen har den feilet én gang i sju fulle kjøringer, og det var på den forkastede første implementeringen. Siden har den bestått seks ganger på rad, og feilen er ikke reprodusert. Feilen var «no element has focus after the key press»: fokus ble liggende på `<body>` i 3 s etter et tastetrykk. En lignende enkeltfeil kom i en annen tastaturtest 2026-12-02 (se 936-…-badstue-logoforslag). Dukker den opp igjen, er stedet å se på ventingen i `a11y._focus_state`.
- Lukket i `issues.md`: telefonsjekken av Today, LAN-oppsettet, modifikatorklikket (manuelt testet) og sjekken av innloggingstesten (ikke reprodusert).
- Grenen `feat/booking-list-today-link` er pushet, og [PR #49](https://github.com/IBE160-2026/G78-larsen/pull/49) er opprettet etter PR-malen. CI er grønn: API-testene og ruff passerer. Lisa ba om at «Gjennomgått av meg selv» ble krysset av, og det er gjort i PR-beskrivelsen.
- PR #49 er merget med merge-commit `e9cfbd60e381f828c0ca2b66a0988263222c2f25` etter grønn CI. Denne loggføringen ligger på grenen `chore/logg-pr-49`.

### Åpne punkter
Ingen.
