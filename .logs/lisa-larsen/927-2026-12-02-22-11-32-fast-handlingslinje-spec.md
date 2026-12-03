# Fast handlingslinje – spec

## 2026-12-02 kl. 22:11 — Lisa Larsen

### Oppgave
Lage den faste handlingslinja for mobil som egen PR. Den ble utsatt fra reflow-arbeidet (FR-51, PR #41), slik at Total og «Continue booking» alltid er synlige på Book seats og Private sauna.

### Plan
- Ny gren `feat/fr51-handlingslinje` oppå `feat/fr51-mobiloppsett`, fordi linja bygger på telefonavsnittet i PR #41.
- Kjørte bmad-build med oppføringen i `deferred-work.md` som utgangspunkt. En underagent kartla rail-markupen, CSS-en, tab-testene og hvilke tester linja kan bryte.
- Spec: [spec-fr-51-fixed-action-bar.md](../../.docs/implementation-artifacts/spec-fr-51-fixed-action-bar.md)

### Resultat
- Specen er godkjent («Godkjenn og stopp»), har status `ready-for-dev` og er committet på grenen (`a370019`). Ingen kode er endret.
- Beslutninger (Lisa):
  - **Linja:** under 600 px og når vinduet er minst 500 px høyt står Total og Continue (på Private sauna bare Continue) fast nederst. Utseendet følger DESIGN.md: `surface`-bakgrunn, en strek på toppen og ingen skygge. `scroll-padding-bottom` gjør at fokus aldri dekkes (2.4.11). DOM-plassen er uendret, med et `div.action-bar`-omslag.
  - **Ordmerket blir stående under øktlista** av hensyn til brukervennligheten: oppgaven kommer først, og fokusrekkefølgen er ryddigst. Øverst ble vurdert og forkastet, fordi det tar rundt 200 px av første skjermbilde og gir hopp i fokusrekkefølgen.
  - **Kompakt ordmerke på mobil:** logoen er 72 px i stedet for 117 px under 600 px på alle gjestesider, og navnet beholder 52 px. Det gir Details, Review og Confirmation rundt 55 px mer av første skjermbilde.
  - Specen er på omtrent 2100 tokens og ble beholdt samlet.

### Åpne punkter
- Implementere specen i en ny bmad-build-økt på `feat/fr51-handlingslinje`. E2e-testen ved 320×640 (tab-gjennomgang uten dekket fokus) skal feile først. PR-en skal ha `feat/fr51-mobiloppsett` som base, eller `main` etter at PR #41 er flettet.
