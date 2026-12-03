# Utlogging: tilbake viser aldri gjestedata – spec

## 2026-12-03 kl. 18:30 — Lisa Larsen

### Oppgave
Rette funnene fra telefonsjekken av Administrator-sidene (se [samlet-telefonsjekk-main](923-2026-12-03-17-48-11-samlet-telefonsjekk-main.md)). Viktigst: etter utlogging viser en tilbake-sveip i Chrome et glimt av gjestenavn og bookinger.

### Plan
- `bmad-build` på grenen `fix/admin-phone-findings`, laget fra `chore/telefonsjekk-main`.
- Lisa valgte å dele: mål A (personvern ved utlogging) først. Mål B (bookinglisten på telefon: Seats-kolonnen, e-postbrudd og en tydelig Cancelled) er lagt i `deferred-work.md`.
- Spec: [spec-admin-sign-out-back-preview.md](../../.docs/implementation-artifacts/spec-admin-sign-out-back-preview.md). «Godkjenn og stopp».

### Resultat
- Undersøkelse: `AdminGuard` tegner ingenting før `/api/admin/me` svarer, og `BookingList` starter i «loading». Den levende siden kan derfor ikke vise data etter utlogging. Kilden er sannsynligvis Chromes egen kopi av tidligere sider (skjermbilde ved tilbake-sveip eller back/forward-cache). Det er ikke bekreftet.
- Plan i spec-en:
  - Caddy sender `Cache-Control: no-store` på `/admin` og `/admin/*`.
  - Utlogging og hver omdirigering etter 401 bruker `window.location.replace` til innloggingssiden.
  - Nye e2e-tester: headerne, og tilbake to ganger uten gjestedata på siden.
  - AD-27 og EXPERIENCE.md oppdateres.
- Lisas beslutninger: telefontesten kjøres i Chrome. Viser Chrome fortsatt gjestedata, blir også byttet mellom Booking list og Outbox fulle sideinnlastinger.
- Spec-en har status `ready-for-dev`, commit `de4b061`. Ingen kode er endret.

### Åpne punkter
- Implementer `spec-admin-sign-out-back-preview.md` i en ny `bmad-build`-økt på `fix/admin-phone-findings`, med telefontest i Chrome etterpå.
- Mål B: bookinglisten på telefon (Seats-kolonnen, e-postbrudd, en tydelig Cancelled) i en egen spec etter mål A.
