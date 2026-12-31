# Ordmerket midtstilt i stablet visning

## 2026-12-30 kl. 21:54 — Lisa Larsen

### Oppgave
Midtstille ordmerket (logo og navn) også fra 600 til 1023 px (`/bmad-build`). Punktet ble utsatt til etter eksamen i [manuell-testrunde](901-2026-12-10-09-42-22-manuell-testrunde.md).

### Plan
- Egen gren `fix/wordmark-centred-stacked` fra `origin/main`, uavhengig av `feat/admin-session-expiry` (Lisas valg).
- [Spesifikasjon](../../.docs/implementation-artifacts/spec-wordmark-centred-stacked.md), rute «oneshot»: endring, én uavhengig gjennomgang, rettelser.

### Resultat
- Committet i `bfefed8`. Ordmerket er midtstilt i kolonnen under 1024 px på alle gjestesider. Størrelsen er uendret: 117 px logo fra 600 px, 72 px under. Fra 1024 px står det til venstre som før.
- README-linjen under «Kjente begrensninger» er borte. `DESIGN.md` og `EXPERIENCE.md` har den nye regelen.
- Review: 12 funn, begrunnet i spesifikasjonen. Rettet blant annet hull i testene (599 px og midtstilling i kolonnen på mobil). Ingenting er utsatt.
- Tester: `ruff` ren. 135 e2e-tester i de sju filene som berører ordmerket, besto før rettelsene, og 64 i de tre nærmeste filene etter dem. Hele testsettet er ikke kjørt lokalt.
- Skjermbilder ved 600, 800 og 1023 px av Landing, Book seats og Terms er vist til Lisa. På Terms er teksten smalere enn kolonnen, så ordmerket står litt til høyre for tekstens midte.
- Lukket punktet fra 2026-12-13 i `issues.md`.
- Loggen har nummer 884 fordi 885 er brukt på `feat/admin-session-expiry`.

### Åpne punkter
Ingen.
