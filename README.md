# G78 — Saunalöyly Booking Platform

Gruppeprosjekt i **IBE160 Programmering med KI** ved Høgskolen i Molde, høsten 2026 (15 studiepoeng). Repoet inneholder applikasjonen og dokumentasjonen av hvordan den er planlagt, bygget og kvalitetssikret med KI (BMAD og Claude Code).

## Medlemmer

- Lisa Katarina Larsen

## Hva appen gjør

Saunalöyly er et fiktivt, finsk-inspirert badstuanlegg med fire badstuer. Gjester velger dag og antall plasser, ser hvilke økter som har ledige plasser og hva det koster, og betaler uten konto. Administrator logger inn og ser hvem som kommer til hver økt, og leser e-postene plattformen har sendt. Betaling og e-post er simulert.

Det vanskelige er kapasiteten: plattformen skal aldri selge samme plass to ganger, heller ikke når to gjester trykker «Pay» i samme sekund. Hele kravsettet står i [PRD-en](.docs/planning-artifacts/prds/prd-booking-platform-2026-10-29/prd.md).

## Skjermbilder

Tatt 2026-12-09 fra en ren klone av `main`, startet med `docker compose up --build --wait`, med eksempelbookingene fra seeden.

| Landingssiden | Landingssiden: «Before you come» |
|---|---|
| ![Landingssiden](docs/skjermbilder/landing.png) | ![Before you come](docs/skjermbilder/before-you-come.png) |
| **Landingssiden: badstuene med størrelse og pris** | **Landingssiden på en telefon (390 px)** |
| ![Badstuene](docs/skjermbilder/badstuene.png) | <img src="docs/skjermbilder/landing-telefon.png" alt="Landingssiden på telefon" width="240"> |
| **Book seats: to plasser, med «2 seats left» kl. 17:30** | **Private sauna: badstuene for en dato** |
| ![Book seats](docs/skjermbilder/book-seats.png) | ![Private sauna](docs/skjermbilder/private-sauna.png) |
| **Bookinglisten for Administrator, med Plasseringen per badstue** | **Outbox: bekreftelses-e-posten slik den ble sendt** |
| ![Bookinglisten](docs/skjermbilder/booking-list.png) | ![Outbox](docs/skjermbilder/outbox.png) |

## Status (2026-12-09)

Core er bygget (Epic 1 og 2, PRD §10.1): landingssiden, Book seats, Details, Review og Confirmation med simulert betaling og avvisninger uten belastning, vilkår og personvern, og for Administrator innlogging, bookinglisten og Outbox. Hele plattformen går over HTTPS (Epic 3, FR-24); vanlig HTTP blir bare sendt videre til HTTPS. Epic 4 er bygget: hver Seat-booking får en Manage-lenke i bekreftelses-e-posten, og lenken åpner bookingen uten konto (Story 4.1). Med lenken kan gjesten flytte alle eller noen av plassene til en annen badstueøkt fram til 12 timer før start, og bookinglisten viser status og endringshistorikk (Story 4.2, FR-26). Gjesten kan også gi opp noen eller alle plassene mot en Voucher verdt det som ble betalt; gir gjesten opp alle, er bookingen kansellert (Story 4.3, FR-27). En Voucher betaler hele eller deler av en ny booking på Review; resten betales med simulert kortbetaling (Story 4.4, FR-28). Epic 5 er levert: siden **Private sauna** (`https://localhost:8443/private-sauna`, lenket fra landingssiden rett under Book seats) viser for en valgt dato hvilke badstuer som kan bookes hele, med størrelse, pris og ledige økter, sortert etter badstue eller etter økt (Story 5.1, FR-29, FR-30). Gjesten velger badstue og økt, trykker **Continue booking** og går gjennom de samme sidene Details, Review og Confirmation som for plasser, og betaler badstuens pris med simulert kort eller Voucher (Story 5.2, FR-29). Badstuen holdes ikke av mens gjesten betaler: er den tatt i mellomtiden, blir ingenting belastet, og Review lenker tilbake til Private sauna for samme dato. Bekreftelsen og e-posten nevner badstuen, aldri hvor mange den rommer, og bookinglisten viser badstuens navn i Seats-kolonnen. Med Manage-lenken kan gjesten kansellere en Private sauna fram til 72 timer før start, mot refusjon (hver del tilbake slik den ble betalt: kortdelen til kortet, en Voucher-del som ny Voucher) eller mot en Voucher for hele beløpet, gyldig ett år; badstuens plasser blir ledige med en gang, og bookinglisten viser bookingen som kansellert med tid, årsak og valg (Story 5.3, første del, FR-33). Gjesten kan også flytte en Private sauna til en annen økt fram til 72 timer før start, med samme badstue eller en annen badstue med samme pris; referansen og prisen er de samme, og plassene følger med en gang i begge øktene (Story 5.3, andre del, FR-33). Administrator ser Plasseringen i **bookinglisten** (`https://localhost:8443/admin/bookings`): hver økt har tabellen **Saunas** med badstuene i fyllrekkefølge og hvor mange plasser som telles i hver («7 of 7»), eller «Booked whole · {referanse}», «Blocked» eller «Private sauna only». Tallene kommer fra databasefunksjonen `placement(wid)` gjennom `GET /api/admin/bookings`, og ingen respons utenfor `/api/admin/` viser Plassering (Story 5.4, FR-31). At Plasseringen og hele badstuer holder, er vist på to måter (Story 5.5, FR-32). En modelltest (Hypothesis) kjører tilfeldige rekkefølger av alle bookinghandlinger, også flytting og kansellering av en hel badstue, og sjekker invariantene etter hvert steg. Kappløpstestene C2–C5 og testen på tvers av økter kjører plassbookinger, plassflyttinger og oppgitte plasser mot bookinger av hele badstuer, 100 runder hver gjennom det ekte API-et. Kansellering og flytting av en hel badstue er ikke testet i kappløp, men tar den samme låsen på økten. Mobiloppsettet er levert som reflow (FR-51, 2026-12-02): hver gjeste- og Administrator-side virker fra 320 px bredde uten at siden ruller sidelengs, og e2e-testene kjører axe og rullesjekken på hver tilstand ved 320 × 640. Tabellene i bookinglisten ruller inne i hver sin egen boks, som kan nås med tastaturet. På en telefon (under 600 px bredde, og når vinduet er minst 500 px høyt) står totalen og «Continue booking» på Book seats og Private sauna i en fast handlingslinje nederst i vinduet; siden holder av plass under innholdet, så linja aldri dekker fokus eller tekst (`tests/e2e/test_fr51_action_bar.py`). Under 1024 px bredde (også ved 200 % zoom på en laptop) står «Book seats» og «Book private sauna» rett under logoen på landingssiden, taglinen «A warm escape by the sea» vises bare på laptop, og åpningstider, økter og pris står rett over «Before you come» (`tests/e2e/test_fr51_landing_order.py`). Administrator-sidene er tilpasset telefon (2026-12-03–04): Seats-kolonnen står på linje, lange e-postadresser brytes bare foran «@», og bookinglisten skjuler kansellerte bookinger til Administrator krysser av for «Show cancelled ({n})». Datolinja har en «Today»-lenke, og lenken «Booking list» går tilbake til den siste dagen som ble vist. Hele Administrator-økten bruker ett innslag i nettleserhistorikken, og Caddy sender `Cache-Control: no-store` på `/admin`, så Tilbake etter utlogging aldri viser gjestedata. Status per vurderingskriterium står i [sensorveiledningen](.docs/sensorveiledning-kravsporing.md).

### Ikke levert

Dette er ikke bygget per i dag (DR-2). Senere epics korter ned listen.

- **Suksesskriteriene SC5–SC8**: gavekort (SC5), dørkoder (SC6), medlemskap og klippekort (SC7, bare visjon) og justerbare regler (SC8).
- **FR-34 til FR-50**: holds, gjestekontoer, innstillinger, blokker, gavekort og dørkoder (FR-29 til FR-33, hel badstue, er levert, se over). Noen regler fra den første skiva (holds og blokker, FR-35, FR-36, FR-40, FR-41) finnes i databasen og har tester, men ingen side bruker dem ennå.
- **Unntak fra åpningstidene** (for eksempel jul og nyttår): plattformen har de samme åtte øktene, 10:00–22:00, hver dag. Administrator kan ikke endre økter eller stenge dager, så jul og nyttår kan bookes som vanlige dager. Det kommer med FR-38 (endre økter) og FR-40 (blokker).

## Forutsetninger

Tre verktøy må være installert:

- [uv](https://docs.astral.sh/uv/) (installerer selv Python 3.12, se `.python-version`)
- [Node.js](https://nodejs.org/) 24 LTS eller nyere (testene og utvikling av frontend)
- [Docker](https://www.docker.com/) med Docker Compose (kjører hele plattformen)

I tillegg trengs Git for å klone repoet.

## Kom i gang

```sh
git clone https://github.com/IBE160-2026/G78-larsen.git
cd G78-larsen
docker compose up --build --wait
```

Kommandoen bygger og starter de fire tjenestene (Caddy 2.11, FastAPI, Next.js og PostgreSQL 18; versjonene er festet i `docker-compose.yml` og Dockerfilene) og venter til alle er friske. Første gang tar det noen minutter. Åpne så **`https://localhost:8443`**. Bruk `localhost`, ikke `127.0.0.1`: Caddy svarer bare for `localhost`.

Nettleseren advarer én gang om sertifikatet, fordi det er utstedt av Caddys egen lokale sertifikatutsteder (CA) og ikke av en offentlig. Godta advarselen (i Chrome: «Avansert» og «Fortsett til localhost»), så åpnes landingssiden. Det er ikke nødvendig å gjøre mer.

Vil du slippe advarselen, kan du kopiere Caddys rotsertifikat ut av containeren og importere det i nettleseren eller operativsystemet. Det er valgfritt. Fjern det igjen etter sensuren, for alle som har nøkkelen i `caddy_data`-volumet, kan utstede sertifikater maskinen din da stoler på:

```sh
docker compose cp proxy:/data/caddy/pki/authorities/local/root.crt .
```

Rotsertifikatet ligger i volumet `caddy_data` og overlever `docker compose down`. Etter `docker compose down -v` lager Caddy en ny rot, og da må den kopieres og importeres på nytt (og den gamle fjernes).

På Windows (Chrome og Edge bruker Windows' sertifikatlager) importerer og fjerner du den slik, for din egen bruker:

```powershell
certutil -addstore -user Root root.crt                                        # importer
certutil -delstore -user Root "Caddy Local Authority - 2026 ECC Root"         # fjern etter sensuren
```

Navnet er det Caddy gir roten (årstallet er året den ble laget; se `certutil -dump root.crt`). På macOS brukes Nøkkelring (Keychain Access), og Firefox har sin egen sertifikatbehandler (Innstillinger → Personvern og sikkerhet → Vis sertifikater → Autoriteter).

Vanlig HTTP på port 8000 svarer bare med en omdirigering til HTTPS (HT-1). Slik ser du det:

```sh
curl -i http://localhost:8000/
```

Svaret er `308 Permanent Redirect` med `Location: https://localhost:8443/` og ingen andre av nettstedets hoder. Ingen forespørsel over HTTP når backend eller frontend, og ingenting i databasen endres. I PowerShell skrives `curl.exe` i stedet for `curl`.

Caddy er eneste inngang og har de eneste publiserte webportene (`127.0.0.1:8443` for HTTPS og `127.0.0.1:8000`, som bare omdirigerer). Den sender `/api` og `/api/*` til FastAPI og resten til Next.js. Backend og frontend nås bare på det interne compose-nettverket. Databasen er i tillegg publisert på `127.0.0.1:15432`, for utvikling og API-testene.

## Utvikling uten Docker for backend og frontend

```sh
uv sync                              # installerer Python og avhengighetene i .venv
docker compose up -d --wait db       # starter bare PostgreSQL (port 15432)
uv run booking-platform dev          # API-et på http://127.0.0.1:8001, starter på nytt ved endringer
npm --prefix frontend ci             # én gang: frontendens avhengigheter
npm --prefix frontend run dev        # Next.js på http://127.0.0.1:3000; /api/* sendes videre til 127.0.0.1:8001
```

Kjør `uv run booking-platform dev` og `npm --prefix frontend run dev` i hvert sitt terminalvindu, og åpne **`http://127.0.0.1:3000`** (Administrator: `http://127.0.0.1:3000/admin/sign-in`). Backend svarer på `http://127.0.0.1:8001/api/health`. Compose-stakken kan kjøre samtidig: den bruker databasen `booking`, utviklingsoppsettet `booking_dev` i samme `db`-container.

`uv run booking-platform dev` oppretter databasen `booking_dev` første gang og kjører migrasjonene i `migrations/`. Ved hver oppstart legges badstuene, øktplanen, eksempelbookingene og Administrator fra `seeds/` inn der de mangler; seeden overskriver aldri noe som allerede står i databasen. Øktene genereres fra planen fram til slutten av bookinghorisonten (4 uker), så en fersk klone alltid har datoer å booke.

## Tester

To forberedelser, én gang:

```sh
npm --prefix frontend ci             # frontendens avhengigheter, også axe-core som e2e-testene bruker
uv run playwright install chromium   # nettleseren til e2e-testene
```

Deretter:

```sh
uv run pytest
```

Docker må kjøre. Testene har to lag:

- **API-testene** (`tests/`) starter `db`-tjenesten, oppretter databasen `booking_test` på nytt og sender ekte HTTP-forespørsler til en egen backend-prosess mot ekte PostgreSQL. Noen skriver også rett til databasen for å vise at reglene holder utenom API-et (FR-10).
- **E2e-testene** (`tests/e2e/`) starter hele stakken som et eget compose-prosjekt, `booking_e2e`, på ledige porter (så de aldri kolliderer med stakken på 8000 og 8443), kjører Playwright og axe-core mot den og fjerner den med `down -v` til slutt.

Hele settet (1046 tester: 702 API-tester og 344 e2e-tester) tar 10–15 minutter, og opptil en halvtime første gang, når imagene bygges (på en ren klone 2026-12-09: 1000 bestått på 25 minutter). Skjermbildene fra 200 %-zoom-testen havner i `test-results/zoom/` (ikke i git). De manuelle tilgjengelighetstestene, med dato, nettleser, utfall og hvilken automatisk test som dekker hver av dem, står i [`tests/manual/core-accessibility.md`](tests/manual/core-accessibility.md). Sjekklisten for den manuelle røyktesten av alle flytene i frysen, med dato og utfall, står i [`tests/manual/smoke-pass-freeze.md`](tests/manual/smoke-pass-freeze.md).

`BP_TEST_MUTATE=<navn>` slår av én beskyttelse i databasen (se `MUTATIONS` i `tests/conftest.py`) for å vise at testene da feiler.

Modelltesten for Plassering (`tests/test_fr31_placement_model.py`, Hypothesis) kjører med profilen `default` i hver `uv run pytest`; den grundigere profilen `thorough` velges med `HYPOTHESIS_PROFILE=thorough uv run pytest tests/test_fr31_placement_model.py` (PowerShell: `$env:HYPOTHESIS_PROFILE="thorough"; uv run pytest tests/test_fr31_placement_model.py; Remove-Item Env:HYPOTHESIS_PROFILE`, så senere kjøringer i samme skall bruker `default` igjen).

### Lint, formatering og CI

Python-koden i `src/` og `tests/` sjekkes med [ruff](https://docs.astral.sh/ruff/) (oppsettet står under `[tool.ruff]` i `pyproject.toml`):

```sh
uv run ruff check .          # lint: pycodestyle, Pyflakes, importrekkefølge, bugbear og pyupgrade
uv run ruff format .         # formatering, 120 tegn per linje
```

GitHub Actions (`.github/workflows/ci.yml`) kjører på hver pull request og på `main`: jobben **ruff** kjører `ruff check` og `ruff format --check`, og jobben **API tests** kjører `uv run pytest --ignore=tests/e2e` mot PostgreSQL i Docker. Jobben **e2e tests** installerer Node 24, frontendens avhengigheter (axe-core) og Chromium, og kjører `uv run pytest tests/e2e`; fixturen bygger og starter hele stakken selv. Feiler en e2e-test, lastes skjermbildene opp som artefakt på kjøringen. Første kjøring (PR #60) tok 8 minutter.

SM-5 er dekket for katalogens gruppe A–C slik de er bygget: modelltesten, katalogeksemplene i `tests/test_fr31_placement.py` og kappløpstestene i `tests/test_fr32_races.py` (C2–C5 og på tvers av økter, 100 runder hver gjennom det ekte API-et, med INV-1 til INV-5 etter hver runde; C1 står i `tests/test_fr29_whole_booking.py`).

## Administrator og eksempelbookinger

Første gang backend starter, legger seeden inn én Administrator (`seeds/admin.json`); en omstart overskriver aldri passordet. Testinnloggingen gjelder bare lokalt:

| E-post | Passord |
|---|---|
| `admin@saunaloyly.example` | `badstue-admin-test-2026` |

Logg inn på `https://localhost:8443/admin/sign-in`. Etter innlogging åpnes **bookinglisten** på `https://localhost:8443/admin/bookings`, med gjestene per økt for valgt dato. Datoen kan skrives (dd.mm.åååå), flyttes med «Previous day» / «Next day», eller velges i en månedskalender bak «Choose from calendar» (alle dager, også tidligere måneder). Etter 5 feil på rad for én e-post er den sperret i 15 minutter.

Seeden legger også inn tolv eksempelbookinger (`seeds/bookings.json`), én gang, regnet i dager fra datoen backend startet første gang:

| Dag | Økt | Bookinger | Hvordan økten ser ut |
|---|---|---|---|
| I morgen | 14:30 | 1 (2 plasser) | Vanlig |
| Om 2 dager | 17:30 | 5 (42 av 44 plasser) | 2 plasser igjen |
| Om 3 dager | 19:00 | 5 (44 av 44 plasser) | Fullt |
| Om 5 dager | 10:00 | 1 (4 plasser) | Vanlig |

En omstart, også en senere dag, lager ingen kopier.

Seeden setter også prisen for å booke en hel badstue (`whole_price_ore` i `seeds/venue.json`, besluttet av Lisa 2026-11-25): Rauha (7 plasser) NOK 1850, Löyly (10 plasser) NOK 2600, Kajo (12 plasser) NOK 3150 og Lumo (15 plasser) NOK 3950. Alle badstuene kan bookes både med plasser og hele, med mindre en badstue er merket som ikke tilgjengelig hel (`bookable_whole = false`) eller ikke har pris. Prisen er snittet for sammenlignbare badstuer i Oslo, omtrent NOK 262 per plass, ganger antall plasser og rundet til nærmeste 50. Seeden fyller bare inn en pris som mangler i databasen, så en pris som er endret der, blir stående.

## Outbox

E-post sendes ikke ut. Hver e-post plattformen sender, legges i **Outbox**, en simulert postkasse: `https://localhost:8443/admin/outbox` (lenken «Outbox» i Administrator-linjen). Den viser hver e-post slik den ble sendt, også de gjesten aldri ser på en side. Bekreftelsen fra en ny booking dukker opp her og på Confirmation-siden. Alle lenker i e-postene er absolutte og begynner med `https://localhost:8443` (`BP_BASE_URL`).

**Eksempel på Manage-lenke:** hver eksempelbooking har en lenke i sin bekreftelses-e-post i Outbox (emne «Booking confirmed: …»), på linjen under «Manage your booking». Den ser slik ut: `https://localhost:8443/manage#t=…`. Åpne den i nettleseren, så vises bookingen på `/manage/<referanse>`, og tokenet er borte fra adresselinjen. Er du innlogget som Administrator, åpne lenken i et privat vindu eller en annen nettleser: i samme nettleser forsvinner tilgangen når Administrator-innloggingen avsluttes, og siden viser da «This page is not available.». En eksempelbooking som fantes før Manage-lenkene ble bygget, får i stedet sin egen e-post med emnet «Manage your booking: <referanse>». Lenken virker til bookingens badstueøkt er slutt (DR-2); etter det, og for en gjettet referanse, viser siden «This page is not available.». Tilgangen i nettleseren varer 30 minutter etter siste bruk; å åpne lenken på nytt gir den tilbake.

**Prøv å flytte plasser** (FR-26): åpne en Manage-lenke som over, for en booking som starter om mer enn 12 timer (for eksempel eksempelbookingen om 5 dager kl. 10:00). Velg «Move seats», hvor mange plasser som skal flyttes (spørsmålet er borte når bookingen har én plass), en dato og en annen økt; din nåværende økt står i listen som «Your current session» og kan ikke velges. Steget viser hva som vil skje, og ingenting endres før du trykker «Move 1 seat» / «Move N seats». Resultatsiden viser e-postene endringen sendte under «Sent by email:». Flytter du bare noen av plassene, får de flyttede plassene en ny bookingreferanse og sin egen Manage-lenke i den andre e-posten. I bookinglisten (`/admin/bookings`) står begge bookingene i hver sin økt med status, og under den opprinnelige står en linje som «Moved 1 seat on … from … to … · new booking …». Etter fristen (12 timer før start) tilbyr Manage-siden ingen flytting og forklarer hvorfor.

**Prøv å gi opp plasser mot en Voucher** (FR-27): åpne en Manage-lenke som over, før fristen, og velg «Give up seats for a voucher». Velg hvor mange plasser (spørsmålet er borte når bookingen har én plass). Steget viser plassene du gir opp, plassene som blir igjen, Voucherens verdi (plassene × prisen du betalte per plass) og siste gyldige dag (ett år fram, eller samme dag som Voucheren som betalte bookingen, slik at en Voucher aldri fornyes ved å bestille og gi opp plasser), og at ingen penger betales tilbake; ingenting endres før du trykker «Give up 1 seat» / «Give up N seats». Resultatsiden viser e-posten under «Sent by email:», og bare der står Voucher-koden (`XXXX-XXXX-XXXX-XXXX`); databasen lagrer bare en hash av den. Gir du opp alle plassene, er bookingen kansellert: Manage-lenken viser den fortsatt, med tidspunktet og uten endringsvalg. I bookinglisten står linjen «Gave up 1 seat on … for a voucher of NOK 250», og en kansellert booking har status «Cancelled … · Guest · Voucher» og telles ikke i «Seats booked».

**Prøv å betale med en Voucher** (FR-28): skaff deg en Voucher som over, ved å gi opp én plass på en eksempelbooking gjennom Manage-lenken fra Outbox (for eksempel bookingen om 5 dager kl. 10:00). Koden står i Change-e-posten på resultatsiden under «Sent by email:» og i Outbox (emne «Booking changed: …» eller «Booking cancelled: …»), på linjen «Code: XXXX-XXXX-XXXX-XXXX». Book så 2 plasser i en annen økt. På Review skriver du koden i feltet «Voucher code» (små bokstaver, mellomrom og bindestreker går fint) og trykker «Apply voucher» eller Enter. En Voucher på NOK 250 gir radene «Voucher −NOK 250» og «To pay by card NOK 250» i oppsummeringen, og knappen blir «Pay NOK 250»; dekker Voucheren hele beløpet, heter knappen «Book with voucher» og merknaden om simulert betaling forsvinner. Confirmation og bekreftelses-e-posten viser totalen og «Paid with voucher» / «Paid by card», mens bookinglisten viser totalen som lagret. Det som er igjen på Voucheren, kan brukes til den utløper. En ukjent, feilskrevet, brukt opp eller utløpt kode gir alltid samme melding, «This voucher code cannot be used. …», og ingen side viser saldoen eller utløpsdatoen.

**Prøv å booke en Private sauna** (FR-29): velg «Book private sauna» på landingssiden, en dato og en badstue med økt (for eksempel Kajo kl. 10:00), og trykk «Continue booking». Details og Review er de samme sidene som for plasser. Review viser badstuen først i oppsummeringen («Sauna Kajo»), aldri hvor mange den rommer, vilkårene for hel badstue med «The sauna is not held while you pay.» og knappen «Pay NOK 3150». En Voucher kan brukes som for plasser. Confirmation og e-posten sier «Sauna: Kajo» der en plassbooking sier «Seats: 2». Badstuens plasser forsvinner fra økten med en gang: i en tom økt går ledige plasser fra 44 til 32. I bookinglisten står badstuens navn i Seats-kolonnen. Åpner du Manage-lenken, viser den bookingen med «Move booking» og «Cancel booking». Er badstuen tatt mens du står på Review, får du «This sauna can no longer be booked for this session. You have not been charged.» og en lenke tilbake til Private sauna for samme dato.

**Prøv å kansellere en Private sauna** (FR-33): åpne Manage-lenken fra bekreftelses-e-posten til en Private sauna som starter mer enn 72 timer fram i tid, og velg «Cancel booking». Steget spør «What do you want back?»: «A refund» (betalt tilbake slik du betalte) eller «A voucher» (hele beløpet, gyldig ett år). «What will happen» viser hva som skjer, og ingenting endres før du trykker «Cancel booking». Resultatsiden viser e-posten under «Sent by email:»: ved refusjon «Refunded to card: NOK 3150» med betalingsnotatet, ved Voucher en ny Voucher-kode. Ledige plasser i økten går fra 32 tilbake til 44, Manage-siden sier når bookingen ble kansellert og hva du valgte, og bookinglisten viser «Cancelled … · Guest · Refund» med historikklinjen «Cancelled on … for a refund». Etter 72-timersgrensen viser Manage-siden grunnen, og kanselleringen avvises.

**Prøv å flytte en Private sauna** (FR-33): åpne Manage-lenken til en Private sauna som starter mer enn 72 timer fram i tid, og velg «Move booking». Velg en dato («1. Choose a date»), så badstue og økt («2. Choose a sauna and a session»). Din egen badstue står først med «Your sauna», og økten du har nå er en grå knapp «Your current session». De andre badstuene har en annen pris enn du betalte, så de viser prisen og «This sauna has another price than you paid. To book it, cancel this booking and book again.» uten øktknapper. «What will happen» viser From, To og «Price NOK 3150 (unchanged)», og ingenting endres før du trykker «Move booking». Resultatsiden viser e-posten «Booking changed» under «Sent by email:». Ledige plasser går fra 32 til 44 i den gamle økten og fra 44 til 32 i den nye, og bookinglisten viser «Moved on … from Kajo … to Kajo …».

## Drift

### Ny Administrator eller nytt passord

```sh
docker compose exec backend booking-platform create-admin   # i compose-stakken
uv run booking-platform create-admin                         # mot booking_dev (utvikling)
```

I PowerShell er det de samme kommandoene. Mot en annen database settes URL-en først:

```powershell
$env:BP_DATABASE_URL = "postgresql://postgres:booking@127.0.0.1:15432/booking_dev"; uv run booking-platform create-admin
```

Kjør den i et vanlig terminalvindu (PowerShell, Terminal eller cmd), ikke gjennom en pipe: den spør etter e-post og to ganger etter passordet uten å vise det; passordet tas aldri som argument eller miljøvariabel. Den skriver e-posten og «created» eller «password changed». Passordet må ha minst 15 tegn, kan ikke stå på listen over vanlige passord og kan ikke være lik e-postadressen; et passord som bryter en regel, gir én linje og exit-kode 2 uten at noe lagres.

### Testbrytere

Testbryterne lar deg prøve en avvist betaling (`payment = "fail"`), en betaling som venter (`"hold"`) eller en tvunget databasekonflikt (`force_conflict = true`). Ingen av dem belaster noe eller lagrer en booking:

```sh
cp config/test-switches.example.toml config/test-switches.toml   # virker også i PowerShell
docker compose restart backend
```

Endre `config/test-switches.toml` mellom de to kommandoene. Backend leser filen bare ved oppstart, så kjør `docker compose restart backend` etter hver endring (`cp` trengs bare første gang; den overskriver endringene dine). Uten filen er alle brytere av: slett den og kjør `docker compose restart backend` igjen for å slå dem av. Filen committes ikke.

### Status, logger og stopp

```sh
docker compose ps                    # status og helsesjekker for de fire tjenestene
docker compose logs backend proxy    # logger fra backend og Caddy
docker compose down                  # stopper og fjerner containerne; dataene blir liggende
docker compose down -v               # fjerner også volumene: databasen og Caddys data (ny rot)
```

Etter `down -v` starter neste `docker compose up --build --wait` med en tom database, ny seed og eksempelbookinger regnet fra den dagen. `down -v` fjerner også `booking_dev` fra utviklingsoppsettet, som ligger i samme `db`-container.

## Konfigurasjon

Alt har en standardverdi som virker lokalt, og ingen `.env`-fil trengs. Backend leser bare `BP_*`-miljøvariabler:

| Variabel | Standard | Betydning |
|---|---|---|
| `BP_DATABASE_URL` | `postgresql://postgres:booking@127.0.0.1:15432/booking_dev` | Databasen (`booking_dev` opprettes bare når standard-URL-en brukes) |
| `BP_BASE_URL` | `http://127.0.0.1:3000` | Opprinnelsen nettleseren bruker; skrivende forespørsler må komme derfra (CSRF) |
| `BP_HTTPS` | `off` | Gjør øktens informasjonskapsel `Secure`; krever at `BP_BASE_URL` begynner med `https://` |
| `BP_HOST`, `BP_PORT` | `127.0.0.1`, `8001` | Hvor backend lytter |
| `BP_ROOT` | repoets rot | Rot for `migrations/`, `seeds/`, `content/` og `config/` (imaget setter `/app`) |
| `BP_TEST_SWITCHES` | `config/test-switches.toml` | Testbryterfilen; mangler den, er alle brytere av |

Docker Compose og frontenden leser i tillegg disse:

| Variabel | Standard | Betydning |
|---|---|---|
| `HTTPS_PORT` | `8443` | HTTPS-porten Caddy lytter på og publiserer på `127.0.0.1`; også i `BP_BASE_URL` i compose og i omdirigeringen |
| `HTTP_PORT` | `8000` | HTTP-porten Caddy lytter på og publiserer på `127.0.0.1`; den svarer bare med omdirigering til HTTPS |
| `HSTS_MAX_AGE` | `3600` | `max-age` i `Strict-Transport-Security` (sekunder); settes bare når du vil overstyre |
| `DB_PORT` | `15432` | Databaseporten på `127.0.0.1` (en annen verdi krever en tilsvarende `BP_DATABASE_URL`). Standardverdien ligger under 49152, utenfor det dynamiske portområdet der Windows og Hyper-V reserverer porter |
| `SWITCHES_DIR` | `./config` | Mappen som monteres skrivebeskyttet som `/app/config` i backend (testbryterne) |
| `API_INTERNAL_URL` | compose: `http://backend:8000`, ellers `http://127.0.0.1:8001` | Hvor frontendens server kaller backend (`frontend/lib/server-api.js`) |

## Sikkerhet

Slik beskyttes dataene i denne versjonen (FR-21). Det stemmer med personvernerklæringen på `https://localhost:8443/privacy` ([kilden](frontend/app/privacy/page.js)).

- **Passord** lagres bare som Argon2id-hash. Testpassordet over står i klartekst i `seeds/admin.json` fordi det bare gjelder lokalt.
- **Roller** sjekkes på serveren ved hver forespørsel. Alle Administrator-endepunkter ligger under `/api/admin/`, og uten en innlogget Administrator-økt svarer de `401`; en gjests bookingøkt gir ingen tilgang. Sidene under `/admin` sender en anonym besøkende til innloggingen (`tests/e2e/test_fr15_sign_in.py`).
- **Økter** er rader på serveren. Nettleseren får én informasjonskapsel med et tilfeldig token, og databasen lagrer bare en hash av det. Gjesten får kapselen på Book seats eller når en Manage-lenke åpnes; ved Administrator-innlogging får den samme kapselen et nytt token. Administrator-innloggingen avsluttes etter 2 minutter uten aktivitet, med et varsel etter 1 minutt, eller omtrent 30 sekunder etter at den siste Administrator-fanen er lukket eller forlatt. En fane som nettleseren har fryst, kan ikke svare, så da kan det å lukke en annen fane logge den ut. Tilgangen til en Manage-side eller en Confirmation som er åpnet i samme nettleser, avsluttes sammen med Administrator-innloggingen (akseptert, Lisa 2026-12-30).
- **Ingen tredjepartsforespørsler**: fontene og bildene er selvhostet (se `ASSETS.md`), og API-dokumentasjonen (`/docs`, `/openapi.json`) er slått av (`tests/test_fr20_access.py`).
- **Ingen hemmeligheter i loggene** (AD-19): loggene har metode, sti, statuskode og feilkode, aldri forespørselskropper, hoder, informasjonskapsler, passord eller tokener. E2e-testene sjekker loggene for testpassordet, økttokenene og forespørselskroppene.
- **Skrivende forespørsler** må komme fra plattformens egen opprinnelse (CSRF, FR-18), og all inndata valideres på serveren.
- **HTTPS** (FR-24): alle sider og hele API-et går over HTTPS, og HTTPS ender i Caddy. Backend og frontend nås bare på det interne compose-nettverket, og Caddy publiserer bare på `127.0.0.1`. Vanlig HTTP får bare en omdirigering og returnerer eller endrer aldri data. Hvert HTTPS-svar har `Strict-Transport-Security: max-age=3600` (uten `includeSubDomains` og `preload`), og øktens informasjonskapsel er `Secure`, `HttpOnly`, `SameSite=Strict` og `Path=/` (`tests/e2e/test_fr24_https.py`). Ingen forespørsel går til en tredjepart. En produksjonsinstallasjon ville brukt et offentlig sertifikat og HSTS i ett år; den korte verdien her hindrer at sensors `localhost` låses til HTTPS lenge.
- **Manage-lenker** (PRD §4.8, FR-25): tokenet har 256 tilfeldige biter og ligger bare i lenkens fragment (`#t=`), så det havner aldri i en sti, en spørring, en logg eller en referrer. Databasen lagrer bare en SHA-256-hash av det. Siden fjerner fragmentet fra adresselinjen og bytter tokenet mot en tilgang knyttet til nettleserens økt; tilgangen gjelder bare den ene bookingen, varer 30 minutter etter siste bruk og forsvinner ved utlogging. Er lenken åpnet i samme nettleser som en Administrator-innlogging, forsvinner den også når innloggingen avsluttes (se «Økter»). Ukjente, ugyldige, utløpte og andres lenker og referanser får det samme svaret, «This page is not available.» (`404`). Caddy legger `X-Robots-Tag: noindex` og `Referrer-Policy: no-referrer` på Manage-sidene og -API-et. Outbox, som er en simulert postkasse, viser lenkene slik de ble sendt, og er bare åpen for Administrator (`tests/test_fr25_manage_link.py`, `tests/e2e/test_fr25_manage.py`).

## Kjente begrensninger

- **`Secure`-kapsler til `http://localhost`**: nettlesere regner `localhost` som en sikker opprinnelse og sender derfor også `Secure`-kapsler til `http://localhost:8000`. Der svarer Caddy bare med omdirigeringen, så forespørselen når aldri backend, og økten endres ikke.
- **HSTS fra `localhost`**: Chrome og Firefox ser bort fra `Strict-Transport-Security` fra `localhost`. Hodet sendes likevel, og omdirigeringen i Caddy er det som sender HTTP over til HTTPS.
- **Sertifikatadvarselen**: sertifikatet er fra Caddys lokale CA, så nettleseren advarer én gang (se «Kom i gang»).
- **WCAG 2.2 AA er ikke bevist i sin helhet**: de automatiske testene (axe-core, tastatur, 200 % zoom og 320 px) kjenner ikke noe avvik, men automatiske verktøy dekker ikke alle kriteriene. De manuelle testene og funnene deres står i [`tests/manual/core-accessibility.md`](tests/manual/core-accessibility.md).
- **En Voucher kan fornyes**: plasser som er betalt med en Voucher, kan gis opp (FR-27) mot en ny Voucher for hele verdien, gyldig ett år fra da. Slik kan en Voucher som snart går ut, holdes i live ved å booke og gi opp plasser. Regelen burde latt den delen beholde den brukte Voucherens utløpsdato; det rakk vi ikke å rette før levering.
- **Ingen CSP fra Caddy**: Caddy sender `Strict-Transport-Security`, og `X-Robots-Tag` og `Referrer-Policy` på Manage-sidene, men ikke `Content-Security-Policy`, `X-Content-Type-Options: nosniff` eller beskyttelse mot innramming (AD-27 har dem ikke). Siden laster ingenting fra tredjeparter, men nettleseren håndhever det ikke.
- **Mange innlogginger samtidig**: Argon2id-sjekken av passordet (64 MiB) kjører inne i databasetransaksjonen, så en storm av innloggingsforsøk kan bruke opp tilkoblingene til databasen en stund. Sperren etter 5 feil per e-post begrenser det for én adresse, ikke for mange.
- **Back på Terms og Privacy i eldre nettlesere**: uten Navigation API (eldre Firefox og Safari) går Back-lenken tilbake i historikken også når siden ble nådd med nettleserens tilbake/frem-knapp.
- **Ordmerket er venstrestilt i stablet visning**: logoen og navnet «Saunalöyly» midtstilles bare under 600 px. Fra 600 til 1023 px står navnet til venstre, som i fullt vindu. Vi ønsker å midtstille både logo og navn også der, men først etter eksamen.

## Mappestruktur

```
src/booking_platform/   Python-pakke (backend): api/ → services/ → db/, config.py
migrations/             Nummererte SQL-migrasjoner; skjemaet endres bare her
seeds/                  Seed-data: badstuene (venue.json), eksempelbookingene (bookings.json), Administrator (admin.json)
content/                Tekst som deles av sider og e-post (bookingvilkår, resepsjonssetningen)
config/                 Eksempel på testbryterfil (den ekte filen committes ikke)
frontend/               Next.js (App Router, JavaScript): app/, components/, lib/, public/ (fonter og bilder)
tests/                  API-tester mot ekte backend og PostgreSQL
tests/e2e/              Nettlesertester med Playwright og axe-core mot hele stakken
tests/manual/           Sjekklistene og resultatene for de manuelle testene: tilgjengelighet (FR-23) og røyktesten i frysen
docs/skjermbilder/      Skjermbildene i denne README-en
Caddyfile               Proxyen: eneste inngang, ruting og svarhoder
docker-compose.yml      De fire tjenestene (proxy, backend, frontend, db) med helsesjekker
Dockerfile              Backend-imaget (frontend/Dockerfile er frontend-imaget)
ASSETS.md               Register over fonter og bilder med kilde og lisens (DR-3)
.docs/                  Planlegging: brief, PRD, UX, arkitektur, epics og spesifikasjonene per story
.logs/<bruker>/         Sesjonslogger: oppgave, plan, resultat og åpne punkter per økt
_bmad/, .claude/skills/ BMad Method og prosjektets egne skills for Claude Code
pyproject.toml, uv.lock Avhengigheter (eneste kilde), låste versjoner og ruff-oppsettet
.github/                CI (workflows/ci.yml: ruff, API-testene og e2e-testene) og PR-malen
```

## Plan- og prosessdokumentasjon

| Dokument | Innhold |
|---|---|
| [Product brief](.docs/planning-artifacts/briefs/brief-booking-platform-2026-09-20/brief.md) og [tilbakemelding](.docs/planning-artifacts/briefs/brief-booking-platform-2026-09-20/tilbakemelding-product-brief.md) | Hva som skal bygges, og lærerens vurdering av briefen |
| [PRD](.docs/planning-artifacts/prds/prd-booking-platform-2026-10-29/prd.md) og [addendum](.docs/planning-artifacts/prds/prd-booking-platform-2026-10-29/addendum.md) | Krav (FR-1 …), testbare konsekvenser, leveringskrav (DR-1 …) og åpne spørsmål |
| [Research](.docs/planning-artifacts/research/) | Samtidighet og plassreservasjon, kapasitetsmodell med 85 eksempler, dørkoder |
| [UX](.docs/planning-artifacts/ux-designs/ux-booking-platform-2026-11-05/EXPERIENCE.md) og [design](.docs/planning-artifacts/ux-designs/ux-booking-platform-2026-11-05/DESIGN.md) | Hvordan plattformen oppfører seg og ser ut |
| [Arkitektur](.docs/planning-artifacts/architecture/architecture-booking-platform-2026-11-03/ARCHITECTURE-SPINE.md) | FastAPI + PostgreSQL, Next.js og Caddy i Docker Compose |
| [Epics og stories](.docs/planning-artifacts/epics.md) | Arbeidet delt i stories, med akseptansekriterier |
| [Brainstorm: minste v1](.docs/brainstorming/brainstorm-minste-v1-mvp-2026-10-27/brainstorm-intent.md) | Hva som er kjerne og hva som er «hvis tid» |
| [Sesjonslogger](.logs/lisa-larsen/) | Hva som ble spurt om, planlagt og besluttet i hver KI-økt |
| [Åpne punkter](.logs/lisa-larsen/issues.md) | Avklaringer som gjenstår, med lenke til økta de oppstod i |
| [Sensorveiledning: kravsporing](.docs/sensorveiledning-kravsporing.md) | Status per vurderingskriterium og hva som gjenstår |

## Prosess

Planleggingen er gjort med BMAD-skills i Claude Code. Hver økt logges i `.logs/` med oppgave, plan og resultat, og beslutninger føres inn i PRD-en med dato. Under implementeringen arbeides det på én gren per story, med pull request som viser hvilke krav (FR-nummer) som er dekket, hvordan KI ble brukt, og hvilke tester og funn kvalitetssikringen ga. Se [PR-malen](.github/pull_request_template.md). Avhengigheter legges til med `uv` (`pyproject.toml` og `uv.lock`), aldri med pip eller `requirements.txt`. Hver PR kjøres gjennom CI (ruff og API-testene, se «Lint, formatering og CI») før den flettes.

Ingen endring går rett på `main`, heller ikke sesjonslogger: alt skjer på en gren og flettes gjennom en pull request. Etter en klone slås sperren på med `git config core.hooksPath .githooks`; da nekter `.githooks/pre-commit` commit på `main`, og `.githooks/pre-push` nekter push til `main`.

Prosjektet bruker ikke GitHub-issues. Det som gjenstår, spores i to filer i repoet:

- [`.logs/lisa-larsen/issues.md`](.logs/lisa-larsen/issues.md): alle åpne punkter fra arbeidsøktene, hvert med dato og lenke til sesjonsloggen det oppstod i. Et løst punkt blir stående, avkrysset med løsningsdato, så historikken er synlig.
- [`.docs/implementation-artifacts/deferred-work.md`](.docs/implementation-artifacts/deferred-work.md): funn fra kodegjennomgangen av hver story som bevisst er utsatt, med begrunnelse og story.

Det som ikke leveres i det hele tatt, står i «Ikke levert» øverst.
