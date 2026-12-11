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
- Grenen er pushet, og PR #77 er laget. Første CI-kjøring: ruff og API-testene besto, mens e2e-jobben feilet på én test: `tests/e2e/test_fr22_terms_privacy_a11y.py::test_back_from_terms_and_the_privacy_notice_returns_to_review_with_everything_kept` (`Page.wait_for_url` på `/privacy` brukte opp 30 s; 1 feilet, 311 besto). Ingen kode var endret, så den feilede jobben ble kjørt på nytt (run 48869706335), og da besto alle tre sjekkene.
- De gamle review-filene under `architecture/.../reviews/` nevner fortsatt NFR-8-antagelsen; de er historikk og ble ikke endret.

### Åpne punkter
- NFR-8: kjør sårbarhetssjekk av avhengighetene (`npm audit` i `frontend/`, `pip-audit` for `uv.lock`) i frysen før man 14.12 kl. 12:00; ingen kjent kritisk sårbarhet skal stå igjen, og resultatet logges.
- Ustabil e2e-test: `test_back_from_terms_and_the_privacy_notice_returns_to_review_with_everything_kept` (FR-22) brukte opp tiden mens den ventet på `/privacy` i CI på PR #77, men besto ved ny kjøring. Finn årsaken og rett den via PR med grønn CI før man 14.12 kl. 12:00, eller noter den som kjent ustabil.
