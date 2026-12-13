# Sårbarhetssjekk av avhengigheter (NFR-8)

## 2026-12-13 kl. 16:50 — Lisa Larsen

### Oppgave
Kjøre `npm audit` og `pip-audit` på en ny gren — sårbarhetssjekken av avhengighetene som NFR-8 krever før innleveringen.

### Plan
- Ny gren `chore/sikkerhetsrevisjon-avhengigheter` fra `origin/main` (`f4ab9c0`).
- `npm audit` i `frontend/` mot `package-lock.json`.
- Eksportere `uv.lock` (alle grupper, uten selve prosjektet, `--frozen`) til en requirements-fil i scratchpad og kjøre `uvx pip-audit -r <fil> --disable-pip`.

### Resultat
- `npm audit` (npm 11.19.0): **found 0 vulnerabilities**.
- `pip-audit` 2.10.1 (uv 0.12.6) på alle låste Python-pakker inkl. dev-gruppen: **No known vulnerabilities found**.
- Ingen kode- eller låsfilendringer; grenen inneholder bare denne loggen.
- Lukket NFR-8-punktet fra [bekreft-antagelser-prd](898-2026-12-11-17-26-02-bekreft-antagelser-prd.md) i `issues.md`.

### Åpne punkter
Ingen.
