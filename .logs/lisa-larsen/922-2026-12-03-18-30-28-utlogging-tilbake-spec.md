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

## 2026-12-03 kl. 19:42 — Lisa Larsen

### Oppgave
Implementere [spec-admin-sign-out-back-preview.md](../../.docs/implementation-artifacts/spec-admin-sign-out-back-preview.md) med `/bmad-build`: tilbake etter utlogging skal aldri vise gjestedata fra en Administrator-side.

### Plan
- `bmad-build` fra step 3 (spec-en var `ready-for-dev`), med subagenter etter Lisas valg: én implementerer og tre uavhengige reviewere (Blind Hunter, Edge Case Hunter, Verification Gap).
- Triage av reviewfunnene i spec-ens Review Triage Log; patch-funn tilbake til implementereren.

### Resultat
- Commit `371ee423` på `fix/admin-phone-findings`:
  - `Caddyfile`: `Cache-Control: no-store` på `/admin` og `/admin/*`.
  - `AdminBar.js`, `AdminGuard.js`, `BookingList.js`, `Outbox.js`: utlogging og hver 401 bruker `window.location.replace(SIGN_IN_PATH)`, så Sign-in lastes som ny side.
  - AD-27 i `ARCHITECTURE-SPINE.md` og «After Sign out» i `EXPERIENCE.md` beskriver regelen.
  - e2e-tester: headerne, tilbake to ganger etter utlogging uten gjestedata (også ved gjenoppretting fra back/forward-cache), og ny side ved 401 fra Booking list, Outbox, `AdminGuard` og utlogging.
- Review: 15 funn. 5 rettet, 2 utsatt i `deferred-work.md` (CI kjører ikke e2e; mulig ustabil `go_back`), 8 avvist med begrunnelse.
- Verifisert: 984 tester passerte (hele suiten, med e2e), og `ruff` og frontend-bygget er rene.
- Testene kan ikke gjenskape glimtet på telefonen: headless Chromium viste aldri gjestedata, heller ikke før endringen. Spec-en har status `done`.
- Lukket punktet «implementer spec-en» fra forrige økt.
- Telefonsjekk (Samsung A57, Chrome, LAN-stakken fra `31db137` med `no-store` bekreftet): **ikke bestått for sveip**. Etter Sign out viste tilbake-sveipet Booking list for 30.11.2026 10:00 med Reference, navnet og en del av e-posten. Sveip nr. 2 og 3 viste andre datoer i starten av desember. Tilbakeknappen viser ingen forhåndsvisning og ble stående på Sign-in (bestått). Tolkning: Chrome viser lagrede skjermbilder av hver oppføring i historikken, og hvert datobytte er en egen oppføring. Verken `no-store` eller ny side ved Sign out fjerner dem.
- Lisas beslutning: ny spec der hele Administrator-økten bruker én oppføring i historikken (innlogging, datobytte og Booking list ↔ Outbox erstatter oppføringen, Sign out erstatter den med Sign-in). Spec-ens planlagte steg med fulle sideinnlastinger hoppes over, fordi det ikke fjerner datooppføringene.

### Åpne punkter
- Manuell sjekk i Chrome på Samsung A57 (LAN-stacken): logg inn, Booking list, Outbox, Sign out, så sveip tilbake og bruk tilbakeknappen. Ingen gjestedata skal vises, ikke engang et øyeblikk.
- Ny spec og implementering: én oppføring i historikken for hele Administrator-økten, og så en ny telefonsjekk av tilbake-sveipet.
- `test_back_after_sign_out_never_shows_guest_data` kan være ustabil hvis `go_back` avbrytes av omdirigeringen (ikke bekreftet; se `deferred-work.md`).

## 2026-12-03 kl. 20:05 — Lisa Larsen

### Oppgave
Lage en ny spec etter telefonsjekken: hele Administrator-økten skal bruke én oppføring i historikken, så tilbake-sveipet etter Sign out ikke har noe skjermbilde med gjestedata å vise.

### Plan
- `bmad-build`, step 1–2, på `fix/admin-phone-findings`. Lisa valgte «behold hel» (ca. 1 700 tokens) og «godkjenn og stopp».
- Spec: [spec-admin-single-history-entry.md](../../.docs/implementation-artifacts/spec-admin-single-history-entry.md).

### Resultat
- Undersøkelsen fant tre steder som legger til oppføringer: `SignIn.js:65` (`router.push` etter innlogging), «Previous day» og «Next day» i `BookingList.js:306-307` (`TextLink`), og lenkene i `AdminBar.js:56`. Skrevet dato og valg fra kalenderen bruker allerede `router.replace`.
- Plan: `TextLink` får en valgfri `replace`-prop, og de tre stedene erstatter oppføringen. Tastaturtesten og Back-testen i `test_fr15_sign_in.py` skrives om, så de sjekker `history.length` og at Back går til `/`. En ny test viser at gjestesidene fortsatt legger til oppføringer. EXPERIENCE.md og AD-27 oppdateres.
- Kjent begrensning: en adresse som skrives inn eller åpnes fra bokmerke under økten, legger fortsatt til en oppføring.
- Spec-en har status `ready-for-dev`, commit `1c549a5`. Ingen kode er endret.
- LAN-stakken er satt tilbake til bare localhost med `docker compose up -d` (proxy på `127.0.0.1`, `BP_BASE_URL=https://localhost:8443`). Databasen er beholdt. Neste telefonsjekk trenger et nytt LAN-oppsett.

### Åpne punkter
- Implementer `spec-admin-single-history-entry.md` i en ny `bmad-build`-økt, og ta en ny telefonsjekk av tilbake-sveipet.

