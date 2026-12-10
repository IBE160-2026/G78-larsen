# Kravsporing: gren og PR

## 2026-12-10 kl. 19:32 — Lisa Larsen

### Oppgave
Lisa spurte om kravsporingen tar med at alt har gått gjennom gren og PR siden 2.12, som bevis på at avviket ble rettet, og om den viser hvor mye som gikk riktig før avviket. Deretter ba hun om at rad 1 rettes.

### Plan
- Sjekke påstanden i rad 1 i `.docs/sensorveiledning-kravsporing.md` mot `main`s first-parent-historikk og `gh pr list`.
- Skrive hele gren- og PR-historikken inn i rad 1 på grenen `docs/kravsporing-gren-og-pr`, med PR mot `main`.

### Resultat
- Funn: rad 1 sa «ingen commits rett på `main` siden 2.12 … (PR #38–#60)». Tre sesjonslogger gikk likevel rett på `main` kvelden 2.12, mellom flettingene av PR #37–#39 (`89907f3`, `7a6cd48`, `ab36225`). Den siste direkte commiten var `ab36225`, like før PR #40 (`.githooks/`). De tre er med blant de 135 avvikscommitene, så det tallet stemmer.
- Funn: Story 1.5, 1.6 og 2.1 ble pushet rett til `main` (`386518d`, `7dbe87a`, `b776a96`). PR #8–#10 er bare åpnet for å vise endringen og er lukket. Retroen beskriver dette, men kravsporingen gjorde det ikke, og den sa at «hver story» hadde egen PR.
- Tall fra git: 472 direkte commits i planleggingen (7.9–20.11). PR #1–#35 ga 32 flettede PR-er med 243 commits på grener og 44 direkte commits (33 logger, 6 sprint-status, 2 specs, 3 storyer). Etter PR #40 har `main` 0 direkte commits og 35 PR-flettinger (#40–#74). Totalt er det 74 PR-er: 71 flettet og 3 lukket.
- Rad 1 er oppdatert med avsnittet «Gren og PR, hele historikken» i fire trinn, og første setning sier nå «17 av 20 storyer» (commit `4226fad`).

### Åpne punkter
- Ingen nye. Tallene oppdateres som før etter klone-sjekken i frysen (punktet fra [sensorveiledning-gjenstaar](902-2026-12-10-09-33-52-sensorveiledning-gjenstaar.md) står fortsatt åpent i `issues.md`).
