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


## 2026-12-03 kl. 20:45 — Lisa Larsen

### Oppgave
Implementere [spec-admin-single-history-entry.md](../../.docs/implementation-artifacts/spec-admin-single-history-entry.md) med `/bmad-build`. Målet er at hele Administrator-økten bruker ett historikkinnslag, slik at tilbake-sveipet etter Sign out ikke har noe skjermbilde med gjestedata å vise.

### Plan
- Skrive testene for matrisen først i `tests/e2e/test_fr15_sign_in.py` og se dem feile (Back havnet på Sign-in; `history.length` 4 ≠ 3).
- Bytte push med replace: `SignIn.js` (`router.replace`), Previous day/Next day (`TextLink` med ny `replace`-prop), og lenkene i Administrator-linjen (`AdminBar.js`).
- Skrive regelen inn i EXPERIENCE.md («After Sign out») og AD-27 i ARCHITECTURE-SPINE.md.
- Review med tre subagenter (Blind Hunter, Edge Case Hunter, Verification Gap), deretter triage.

### Resultat
- Commit `049ec8b` på `fix/admin-phone-findings`. Testen for matrisen sjekker `history.length` etter innlogging, skrevet dato, kalendervalg, Previous/Next day, Outbox og Booking list og Sign out. Back én gang går så til `/`, og ingen gjestedata vises i DOM. Ny test: gjestesider legger fortsatt til et innslag.
- Verifisert: fr15/fr16/fr17 e2e 44 passed, hele `uv run pytest` 985 passed, ruff og format rene, `npm --prefix frontend run build` OK.
- Review: 11 funn. To ble rettet: EXPERIENCE.md lovet at ingen Administrator-side blir liggende i historikken; nå står det «ingen side med gjestedata», og den kjente grensen (adresse skrevet inn eller åpnet fra bokmerke) er nevnt. AD-27 sier nå «in-app navigation». Ett funn er utsatt i `deferred-work.md`: e2e kjører ikke i CI. Resten ble avvist, med begrunnelse i specens Review Triage Log.
- Lukket fra issues.md: punktene om å implementere specen og om at `go_back`-testen kunne være ustabil. Testen går nå til `/` uten omdirigering og er grønn i hele suiten.

### Åpne punkter
- Telefonsjekk på A57 (LAN-stack): landingsside → Sign-in → logg inn → bytt dager → Outbox → Sign out → sveip tilbake. Forventet: landingssiden, og aldri Booking list.
- PR-en bør si at e2e-suiten er kjørt lokalt (985 passed), siden CI ikke kjører e2e.

## 2026-12-03 kl. 20:54 — Lisa Larsen

### Oppgave
Sette opp LAN-stakken, så Lisa kan telefonsjekke tilbake-sveipet etter Sign out på A57 med ett historikkinnslag (`049ec8b`).

### Plan
- Docker Desktop startes; den var av.
- Samme midlertidige oppsett som tidligere i dag, i scratchpad og ikke i repoet. `compose.lan.yml` binder proxy til `0.0.0.0:8443/8000`, setter `SITE_ADDRESS` til `localhost:8443, 192.168.0.3:8443` og `BP_BASE_URL` til `https://192.168.0.3:8443`, og monterer `Caddyfile.lan`. Det er repoets gjeldende Caddyfile med `default_sni 192.168.0.3`, og `no-store` på `/admin` er med.
- `docker compose -f docker-compose.yml -f <scratchpad>/compose.lan.yml up -d --build --wait` fra `8072868` (inneholder `049ec8b`).

### Resultat
- Alle fire containere er healthy. Proxy publiserer på `0.0.0.0:8443` og `0.0.0.0:8000`.
- Verifisert med curl:
  - `https://192.168.0.3:8443/` svarer 200.
  - `/admin/bookings` sender `Cache-Control: no-store`.
  - `http://192.168.0.3:8000/` gir 308 til HTTPS.
  - Backend har `BP_BASE_URL=https://192.168.0.3:8443`.
- Databasen `booking` er beholdt fra før.

### Åpne punkter
- Telefonsjekken selv står fortsatt åpen (eget punkt fra forrige økt).
- Sett stakken tilbake til bare localhost etter telefonsjekken (`docker compose up -d`). Den er nå åpen på LAN.

## 2026-12-03 kl. 21:07 — Lisa Larsen

### Oppgave
Telefonsjekk på A57 (Chrome, LAN-stakken fra `8072868`) av tilbake-sveipet etter Sign out, nå med ett historikkinnslag for hele Administrator-økten.

### Plan
- Lisa kjørte sjekken: Booking list 30.11.2026 → Outbox → Sign out → sveip tilbake.
- Funn målt med Playwright mot LAN-stakken i 384 × 832.

### Resultat
- **Tilbake-sveip: bestått.** Etter Sign out gikk sveipet til Google, altså siden før Sign-in, og Booking list ble ikke vist. Lisa godtar dette: spec-en sier «siden før Sign-in», og det var Google fordi hun ikke kom fra landingssiden.
- **Nytt funn: Outbox ruller sidelengs.** Linjen «To {e-post}» over e-postboksen brytes ikke. Med en lang adresse er siden 397 px bred i 384 px (`p.reference-label`, 381 px i en boks på 352 px). Selve e-postteksten brytes allerede.
- **Nytt funn: Booking list-lenken åpner alltid dagens dato.** Siden økten har ett historikkinnslag, kommer Back ikke lenger tilbake til 30.11.
- Lisas beslutninger:
  - «To»-linjen brytes bare foran @, som i Booking list.
  - Lenken husker sist viste dato. Datoen ligger i `sessionStorage` og slettes ved Sign out. Lenken erstatter fortsatt innslaget.
  - Begge tas i mål B på egen gren. `fix/admin-phone-findings` får sin PR uendret.
  - Lisa ville ikke risikere at feilen kommer tilbake. Den sikringen er matrisetesten med `history.length` pluss en ny telefonsjekk.
- Ført inn i `deferred-work.md` (commit `93c625f`).
- Lukket i issues.md: telefonsjekken av tilbake-sveipet.

### Åpne punkter
- Mål B (spec + bmad-build på ny gren): Seats-kolonnen, e-postbrudd foran @ i Booking list og Outbox, tydelig Cancelled, Booking list-lenken husker sist viste dato. Deretter ny telefonsjekk av tilbake-sveipet.

## 2026-12-03 kl. 21:12 — Lisa Larsen

### Oppgave
Lage PR for `fix/admin-phone-findings`.

### Plan
- Pushe grenen, fylle ut PR-malen (inkludert at e2e er kjørt lokalt), og vente på CI.

### Resultat
- PR #45: https://github.com/IBE160-2026/G78-larsen/pull/45, med grunnlag i `d27c035`.
- CI er grønn: ruff, og API-testene på 3m34s. CI kjører ikke e2e. PR-en sier at hele suiten med e2e er kjørt lokalt (985 passed).
- Avkrysningen «Gjennomgått av meg selv (diff lest linje for linje)» står åpen for Lisa.
- Lukket i issues.md: punktet om å si i PR-en at e2e er kjørt lokalt.

### Åpne punkter
- Lisa leser diffen i PR #45, krysser av og merger.

## 2026-12-03 kl. 21:17 — Lisa Larsen

### Oppgave
Krysse av for egen gjennomgang i PR #45 og merge den.

### Plan
- Avkrysningen er gjort i PR-beskrivelsen etter Lisas beskjed.
- Før merge: sjekket at CI var grønn på siste commit (`d276b52`) og at PR-en var CLEAN. Merget med vanlig merge, låst til den commiten.

### Resultat
- PR #45 er merget til `main` med merge-commit `e6e4bc0`. Lokal `main` er oppdatert.
- Ny gren `fix/admin-phone-goal-b` er laget fra `e6e4bc0` til mål B, og denne loggen er committet der.
- Lukket i issues.md: punktet om å lese diffen i PR #45 og merge.

### Åpne punkter
- Stakken er fortsatt åpen på LAN. Sett den tilbake til localhost (eget punkt fra før).
- Mål B på `fix/admin-phone-goal-b` (eget punkt fra før).

## 2026-12-03 kl. 21:18 — Lisa Larsen

### Oppgave
Sette stakken tilbake til bare localhost etter telefonsjekken.

### Plan
- Kjøre `docker compose up -d --wait` uten LAN-overstyringen, så proxy og backend lages på nytt med repoets innstillinger.

### Resultat
- Proxy lytter igjen bare på `127.0.0.1:8443` og `127.0.0.1:8000`.
- Backend har `BP_BASE_URL=https://localhost:8443`.
- `https://localhost:8443/` svarer 200, og `https://192.168.0.3:8443/` svarer ikke lenger.
- Databasen er beholdt.
- Lukket i issues.md: punktet om å sette stakken tilbake til localhost.
- Neste telefonsjekk trenger nytt LAN-oppsett. Overstyringen ligger i scratchpad og ikke i repoet; se seksjonen kl. 20:54.

### Åpne punkter
Ingen nye.
