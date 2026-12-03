# Landingssiden på smale skjermer – spec

## 2026-12-03 kl. 00:06 — Lisa Larsen

### Oppgave
Lage PR-en for den faste handlingslinja. Deretter starte en egen gren for landingssiden på smale skjermer, med Lisas beslutning om rekkefølgen, og skrive spec for den.

### Plan
- PR #42 fra `feat/fr51-handlingslinje` med `feat/fr51-mobiloppsett` som base, fordi PR #41 fortsatt er åpen. Basen byttes til `main` når #41 er flettet.
- Ny gren `feat/fr51-landing` oppå `feat/fr51-handlingslinje`.
- bmad-build planla spec-en. Undersøkelsen dekket `frontend/app/page.js` (RailFacts og sidekolonnen), CSS for stablingen og telefon, og testene for landingssiden.
- Spec: [spec-fr-51-landing-narrow-order.md](../../.docs/implementation-artifacts/spec-fr-51-landing-narrow-order.md)

### Resultat
- **PR #42 opprettet:** https://github.com/IBE160-2026/G78-larsen/pull/42. Ruff er grønn i CI, og API-testene kjørte fortsatt da sesjonen ble avsluttet.
- **Spec godkjent** («Godkjenn og stopp»). Den har status `ready-for-dev` og er committet på `feat/fr51-landing` (`ab5e66e`). Ingen kode er endret.
- **Beslutninger (Lisa):**
  - Rekkefølgen er Wordmark, så «Book seats» og «Book private sauna» rett over «Heat, steam and the open sea», så hero-bildet og beskrivelsen, så fakta-feltene rett over Before you come-boksen, og så resten som i dag.
  - Rekkefølgen gjelder under 1024 px, overalt der siden stables, også ved 200 % zoom på laptop (2026-12-03).
  - Spec-en er på omtrent 1850 tokens og beholdes samlet.
- **Planleggers valg:** fakta (eller feilmeldingen når stedet ikke lastes) skrives to steder i HTML-en, og bare én kopi vises. Den skjulte har `display: none`, så den er skjult også for skjermlesere. `display: contents` på `main` eller sidekolonnen er forbudt, fordi landemerkene kan forsvinne.

### Åpne punkter
- Implementere [spec-fr-51-landing-narrow-order.md](../../.docs/implementation-artifacts/spec-fr-51-landing-narrow-order.md) i en ny bmad-build-økt på `feat/fr51-landing`. PR-en skal ha `feat/fr51-handlingslinje` som base, eller den grenen #42 da er flettet inn i.
