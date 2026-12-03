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

## 2026-12-02 kl. 23:24 — Lisa Larsen

### Oppgave
Implementere specen for den faste handlingslinja med bmad-build på `feat/fr51-handlingslinje`. PR-en skal ha `feat/fr51-mobiloppsett` som base, eller `main` hvis PR #41 er flettet.

### Plan
- bmad-build fra steg 3, fordi specen var `ready-for-dev`. En underagent implementerte etter [specen](../../.docs/implementation-artifacts/spec-fr-51-fixed-action-bar.md).
- Diffen ble kontrollert mot oppgavene og I/O-matrisen, og de målrettede testene ble kjørt.
- Tre uavhengige review-lag gikk gjennom diffen (blind, edge case, verification gap). Funnene ble vurdert og ført i Review Triage Log i specen. Patcher gikk tilbake til implementeringsagenten.

### Resultat
- **Linja:** under 600 px og når vinduet er minst 500 px høyt står Book seats' Total og Continue, og Continue på Private sauna, i `div.action-bar` fast nederst i vinduet. DOM-plassen er uendret.
  - Siden holder av plass med `--action-bar-height`.
  - `scroll-padding-bottom` på `html:has(.action-bar)` hindrer at linja dekker fokus.
  - Hele blokken står i `@supports selector(:has(a))`.
  - Totallinja har fast minimumshøyde, så linja ikke hopper når totalen dukker opp.
- **Kompakt ordmerke:** under 600 px er logoen 72 px, med `--space-3` mellomrom.
- **Ny testmodul:** `tests/e2e/test_fr51_action_bar.py` med 25 tester. Den dekker:
  - hver rad i matrisen;
  - tab-gjennomgang i begge retninger, der nettleserens egen fokusrulling er sjekket, med fokusring;
  - feiloppsummeringen og lenkene i den på begge sider;
  - tilstanden der stedet ikke kan lastes, når backend er stoppet;
  - at det ikke er noen linje i lave vinduer og fra 600 px.
- **Review:** 19 funn ført i triageloggen. 13 ble rettet, 3 utsatt til `deferred-work.md` og 3 avvist. De utsatte er at e2e ikke kjører i CI, den faste høydesummen mot tekstzoom og 1.4.12, og skjermtastaturet på en ekte telefon. Ingen funn krevde endring i specen.
- **Dokumentasjon:** EXPERIENCE.md, DESIGN.md, README («Ikke levert») og `deferred-work.md` er oppdatert. Baren er merket løst, og Landing-omordningen har fått en egen åpen oppføring. I sensorveiledningen er rad 3 oppdatert til 940 tester (686 API-tester og 254 e2e-tester), og rad 4 til at linja er levert.
- **Verifisering:** hele `uv run pytest` ga 940 bestått. `ruff check` og `ruff format --check` er rene.
- **Commit:** `2e410babd38830aa4521cb2080d1107f6a3e423e`, og specen har status `done`.

### Åpne punkter
- Manuell kontroll av skjermbilder ved 320×640 på Book seats (øverst, midt og nederst) og Private sauna, før fletting: linja med strek og uten skygge, og ingenting skjult nederst.
- Teste den faste linja på en ekte telefon med fokus i datofeltet, fordi skjermtastaturet kan dekke det (`deferred-work.md`).

## 2026-12-02 kl. 23:51 — Lisa Larsen

### Oppgave
Teste den faste handlingslinja på Lisas egen mobil før PR-en.

### Plan
- Plattformen ble startet med en midlertidig compose-tilleggsfil i scratchpad, som binder Caddy til `0.0.0.0` med `SITE_ADDRESS`/`BP_BASE_URL` = `192.168.0.3:8443`. En kopi av Caddyfile har `default_sni 192.168.0.3`, fordi nettlesere ikke sender SNI for en IP og Caddy da avviste TLS. Repoets `docker-compose.yml` og `Caddyfile` er urørt.

### Resultat
- **Book seats:** linja står fast nederst når siden rulles. Når tastaturet er oppe i datofeltet, dekker tastaturet linja. Linja dekker aldri feltet, så kalenderen er synlig. Linja kommer tilbake når gjesten ruller ned til «How many seats», og Lisa godtar det fordi kalenderen trenger plassen. Når antall plasser velges, kommer totalen uten at linja hopper. «Privacy notice» ligger over linja. I liggende format er linja borte, og knappen står i flyten.
- **Private sauna:** samme oppførsel. Linja kommer tilbake ved logoen. «By sauna» og «By session» får ikke knappen til å hoppe.
- Den utsatte posten om skjermtastaturet i `deferred-work.md` er merket løst (false).
- Utseendet er kontrollert på mobilen: linja har strek øverst og ingen skygge. Dermed er den manuelle skjermbildesjekken i specen gjort.

### Åpne punkter
- Plattformen kjører fortsatt med mobiloppsettet. Start den igjen med `docker compose up --build --wait` for å gå tilbake til localhost.
