# Innlevering: sluttsjekk

## 2026-12-14 kl. 07:55 — Lisa Larsen

### Oppgave
Lisa ba om å ta det som gjenstår før innleveringen, i den rekkefølgen som er best: klone-sjekk av `main`, lenke til `smoke-pass-freeze.md` fra sensorveiledningen, om promptene fra 12.–14.12. skal med (Lisa: ja, til og med i dag), og taggen `innlevering`.

### Plan
- Rekkefølge: klone-sjekken først (den er siste sjekk i frysen for feilrettinger), så sensorveiledningen og promptene på grenen `docs/innlevering-sluttsjekk`, og taggen til slutt, når den PR-en er flettet.
- Klone `main` til en egen mappe (`G78-larsen-ren`), så compose-prosjektet får egne volumer, og kjøre README «Kom i gang» med en kort røyksjekk. Hele testsettet kjører i CI.
- Hente promptene på nytt med et skript (det forrige lå i scratchpad), kontrollere det mot dagen 11.12 i fila, og legge til resten.

### Resultat
- **Klone-sjekk** av `main` (`10f7e57`, etter PR #89): Docker Desktop måtte startes. Den første `docker compose up --build --wait` brukte gamle volumer fra sjekken 9.12 (samme prosjektnavn), så stakken ble tatt ned med `down -v` og startet på nytt med tomme volumer: fire friske tjenester på 22 s (imagene lå i lokal cache). `http://localhost:8000/` gir `308` til `https://localhost:8443/`, HSTS er satt, `/`, `/api/health`, `/admin/sign-in`, `/terms` og `/privacy` gir `200`, `/docs` og `/openapi.json` gir `404`, PostgreSQL 18.7, og 12 eksempelbookinger. Stakken er tatt ned igjen med `down -v`.
- **Sensorveiledningen** (`96c60b6`): rad 1 har tallene per PR #89 (89 PR-er, 86 flettet og 3 lukket uten fletting, 113 sesjonslogger). I rad 3 er «Gjenstår» om manuell testing strøket og lenket til `tests/manual/smoke-pass-freeze.md` (rad 1–11 bestått 12.12, A og B ikke kjørt), og testtallet er fortsatt 1000 (688 API og 312 e2e). I rad 6 er klone-sjekken strøket og merket gjort 2026-12-14.
- **`.docs/ki-prompter.md`** (`f48cca5`): skriptet ble kontrollert mot 11.12 fram til kl. 22:53 og ga nøyaktig den samme teksten. Lagt til 62 prompter fra 11.12 kl. 22:55 til 14.12 kl. 11:46. Fase 4 har nå 151 prompter (05.12.–14.12.). Prompten fra 12.12 kl. 02:00 som siterte eksamensdatoene, er tatt ut etter samme regel som de to fra 27.10. «Slik er fila laget» forklarer nå merket `[⧉ In fil]` og når fila slutter.
- `issues.md`: lukket klone-sjekken (9.12), lenken til `smoke-pass-freeze.md` (10.12) og promptene fra 12.–14.12. (14.12).

### Åpne punkter
- Sett taggen `innlevering` på `main` når PR-en for `docs/innlevering-sluttsjekk` er flettet.
- Navn og e-post fra testbookingene står ordrett i to innlimte prompter fra smoketesten (12.12 kl. 23:26 og 23:36). Lisa må bekrefte at de er oppdiktet.

## 2026-12-14 kl. 08:20 — Lisa Larsen

### Oppgave
Lisa bekreftet at navnene fra testbookingene er oppdiktet, men ba om at det ene navnet tas ut av `.docs/ki-prompter.md`. Klonemappen skulle slettes.

### Plan
- Erstatte navnet og e-postadressen (som inneholder det samme navnet) med markører i prompten fra 12.12 kl. 23:26, og forklare det i «Slik er fila laget».
- Ta navnet ut av loggen og `issues.md` også.

### Resultat
- `.docs/ki-prompter.md`: navnet og e-posten er erstattet med `[navn tatt ut]` og `[e-post tatt ut]`. «Utelatt» i «Slik er fila laget» sier det.
- Navnet er tatt ut av denne loggen og `issues.md`, og punktet om navnene er lukket.
- Klonemappen `C:\Booking platform\G78-larsen-ren` er slettet.

### Åpne punkter
- Taggen `innlevering` står fortsatt åpen (over).
