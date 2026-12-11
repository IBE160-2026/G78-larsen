# Bekreft antagelser i PRD

## 2026-12-11 kl. 17:26 — Lisa Larsen

### Oppgave
Lisa bekreftet ni antagelser i PRD-en (FR-3, FR-5, FR-15, FR-22, FR-27/28, FR-33, NFR-3, NFR-8) og ba om at de føres som beslutninger i PRD-en. For NFR-8 skulle det i tillegg sjekkes om sårbarhetssjekken av avhengighetene er gjort.

### Plan
- Finn `[ASSUMPTION]`-merkene i `prd.md` §4/§7 og linjene i §13 (antagelsesindeksen).
- Fjern dem, og før beslutningene i `addendum.md` M.3 med «(replaces the assumption)», slik FR-28 og NFR-1 ble ført 2026-11-19.
- Sjekk koden for FR-15 og loggene/CI for NFR-8.

### Resultat
- Gren `docs/bekreft-antagelser`, commit `ec804e9`: `prd.md` (ni merker og ni linjer i §13 fjernet, `updated: 2026-12-11`), `addendum.md` M.3 (ni nye rader, Lisa 2026-12-11), `.memlog.md` (én linje).
- FR-15: Lisas formulering fjerner «startverdier som arkitekturen kan justere»; 5 forsøk / 15 minutter er nå endelige. Koden gjør allerede dette (`tests/test_fr15_sign_in.py`, AD-11).
- NFR-8: **ikke gjort.** Ingen logg, ingen åpent punkt og ingen audit-steg i `.github/workflows/ci.yml`. Avhengighetene ligger i `uv.lock` (Python) og `frontend/package-lock.json` (npm).
- De gamle review-filene under `architecture/.../reviews/` nevner fortsatt NFR-8-antagelsen; de er historikk og ble ikke endret.

### Åpne punkter
- NFR-8: kjør sårbarhetssjekk av avhengighetene (`npm audit` i `frontend/`, `pip-audit` for `uv.lock`) i frysen før man 14.12 kl. 12:00; ingen kjent kritisk sårbarhet skal stå igjen, og resultatet logges.
