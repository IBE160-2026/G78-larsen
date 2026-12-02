# Badstue-logoforslag

## 2026-12-02 kl. 06:35 — Lisa Larsen

### Oppgave
Lisa ba om 7 eksempler på en elegant logo med badstuedamp i en sirkel.

### Plan
- Lage et Design-lerret (claude.ai-artifact) med 7 tegneflater på 480×480, ett logoforslag i hver, tegnet som inline SVG.
- Gi hvert forslag sin egen stil og fargepalett og en fargejustering (Tweaks).

### Resultat
Publisert som et privat artifact: https://claude.ai/artifact/3k8uExLPGLLW9DvWaxbhSk
1. Klassisk linje: dobbel tynn ring, tre dampslør over en benk og «BADSTUE» i serif.
2. Emblem med tekst: «BADSTUE · VARME · RO» rundt ringen, damp i midten (sand på marineblå).
3. Fylt segl: grønn skive med damp i negativ form.
4. Steiner og damp: badstuesteiner, og dampen slipper ut gjennom en åpning i ringen.
5. Monolinje: én sammenhengende damplinje fra bunnen til toppen av sirkelen.
6. Fjordbadstue: hytte ved vannet, med damp fra pipa.
7. Art deco: gull på marineblå, tredelt damp og trappet sokkel.
8. Emblem – Saunalöyly (etter ønske): nr. 2 med «SAUNALÖYLY» buet over toppen av ringen, små rutersymboler i hver ende og prikker nederst. Ny tegneflate; nr. 2 er uendret.
9–13. Fem web-tilpassede versjoner av Saunalöyly-emblemet i ny rad, med nettsidens tokens fra `frontend/app/styles.css` (side #F5F3EB, tekst #26353D, primær #B5D2E1, lenke #2F5A71, skrift Finlandica): lys, blå skive, mørk, emblem + ordmerke (Finlandica 52 px / 400 som `.wordmark`), og ikon/favicon (64/32/16 px).
14–20. Sju varianter av nr. 1 «Klassisk linje» uten tekst, i nettsidens farger: ren, én ring, blå skive, mørk, luftig, damp ut av ringen, kraftig.
21. Nr. 14 (ren, to ringer) på lyseblå skive #B5D2E1 med mørk #1E2D35 strek.
22. Som nr. 21, men det blå fyllet stopper ved ytterste ring (fyll på r130-ringen, ingen kant utenfor).
Alle logoene er også samlet på en scrollbar HTML-side i scratchpad (`saunaloyly-logoer.html`) og åpnet i nettleseren.
Ingen endringer i kodebasen i denne delen.

## 2026-12-02 kl. 06:59 — Lisa Larsen

### Oppgave
Lisa valgte logo nr. 22 og ba om at den legges inn på nettsiden som lenke til landingssiden, slik at den samsvarer med ordmerket «Saunalöyly».

### Plan
- bmad-build, oneshot-rute: [spec-wordmark-logo.md](../../.docs/implementation-artifacts/spec-wordmark-logo.md).
- Tegne logoen som dekorativ inline-SVG i `Wordmark`-komponenten, over navnet, inne i samme h1 (Landing) eller lenke til `/` (alle andre gjestesider).

### Resultat
- Commit `8f98b42`: `frontend/components/Wordmark.js` (logo-SVG, `aria-hidden`), `frontend/app/styles.css` (64 px, farger fra `--color-primary`/`--color-on-primary`), DESIGN.md og EXPERIENCE.md (beslutning 9 gjenåpnet 2026-12-02), ASSETS.md (ny Logo-seksjon).
- Logoen står over navnet, ikke ved siden av, fordi navnet alene fyller railens 240 px. Strekene er omtrent doblet for å synes i 64 px.
- Verifisert: frontend-bygg ok; skjermbilde av /terms (1366 og 400 px) viser logoen over navnet, og én lenke «Saunalöyly» til `/`.
- Adminlinjen er uendret (viser bare navnet, som test_fr15 krever). Ingen favicon.

- Etterpå, på lerretet: nr. 23 = nr. 10 (Saunalöyly-emblem i Finlandica) med blått fyll som stopper ved ytterste ring. Bare forslag; nettsiden bruker fortsatt nr. 22.

### Åpne punkter
- E2e-testene er ikke kjørt etter logoendringen (Docker kjørte ikke); kjør `uv run pytest tests/e2e` før levering. (Løst samme dag, se under.)

## 2026-12-02 kl. 07:45 — Lisa Larsen

### Oppgave
Lisa ba om å erstatte overskriften «Saunalöyly» med logo 23 (Saunalöyly-emblemet i Finlandica, blått til ytterste ring), og tilpasse størrelsen.

### Plan
- bmad-build, oneshot: [spec-wordmark-emblem.md](../../.docs/implementation-artifacts/spec-wordmark-emblem.md).
- Emblemet alene i Wordmark (h1 på Landing, lenke til `/` ellers), med «Saunalöyly» som visuelt skjult tekst. Størrelse målt mot førstevisningskravene på 1366 × 768.

### Resultat
- Commit `8fd6568`: `Wordmark.js` (emblem-SVG, bokstavene i ringen som konturer av Finlandica 500, generert med fontTools), `styles.css` (`--wordmark-logo-size: 240px`, railens innholdsbredde, som knappene), DESIGN.md, EXPERIENCE.md, ASSETS.md.
- Bokstavene måtte bli konturer: som SVG-tekst ga `innerText` «SAUNALÖYLY\nSaunalöyly», og test_fr01 feilet.
- Målt med 176 px: Landing-railen slutter på 505 px, Book seats-railen er 652 px høy; 240 px får plass.
- Hele e2e-suiten: 223 bestått, 1 tidsavbrudd i test_fr17_outbox (admin, bruker ikke Wordmark), som bestod alene. Dermed er åpent punkt om e2e lukket.
- Hele stakken er startet (`docker compose up`), og https://localhost:8443/ og /book-seats er åpnet i nettleseren.
- Etterpå, på lerretet: nr. 24 = nr. 14 (linje, uten blått) med ordmerket «Saunalöyly» i Finlandica 52 px under, som i nr. 12.
- Så, etter ønske: nr. 24 på nettsiden i stedet for nr. 23 (commit `aa24ff1`, [spec-wordmark-line-logo.md](../../.docs/implementation-artifacts/spec-wordmark-line-logo.md)). Linjelogoen 176 px i tekstfargen, sentrert over det synlige navnet i ordmerke-typografien; størrelsen holder skissens proporsjon og får plass i første visning. Hele e2e-suiten: 224 bestått. Stakken er bygget på nytt, og landing og Book seats er åpnet i nettleseren.
- Logoen gjort 1/3 mindre etter ønske: 117 px (commit `68d55f8`). E2e for Landing og Book seats: 32 bestått.
- Pushet `main` til origin etter ønske (`5e8d414..7e6bc86`, 16 commits).
- Etterpå, på lerretet: nr. 25–31, logo 24 i ekte størrelse (117 px) med slankere og/eller mindre navn: Finlandica 40 px; Finlandica 34 px sperret; Source Sans 3 Light 44 px; Source Sans 3 ExtraLight 48 px; versaler Source Sans 3 Light sperret; versaler Finlandica sperret; liggende (logo 64 px ved navnet). Bare forslag; nettsiden er uendret.
- Så, etter ønske: nr. 30 på nettsiden, logo 80 px og navnet i samme forhold (commit `7857701`, [spec-wordmark-capitals.md](../../.docs/implementation-artifacts/spec-wordmark-capitals.md)): «SAUNALÖYLY» i sperrede Finlandica-versaler 18 px, tegnet som konturer, med «Saunalöyly» som skjult tekst. E2e for Landing, Book seats, betaling og tilgjengelighet: 95 bestått. Ikke pushet.
- 80 px ble for lite: nå nr. 30 i sin egen størrelse, logo 117 px over versaler 26 px, sentrert i kolonnen (commit `1796580`). E2e (samme utvalg): 95 bestått. Ikke pushet.
- Ny tekst om åpningstider på landingssiden etter ønske (commit `a51264b`): «Normal opening hours / Every day 10:00–22:00 / Sessions last 1 h 30 min» og «Opening hours may change. Check booking for the day you want.» (de to siste ordene bundet med hardt mellomrom). test_fr01 og EXPERIENCE.md oppdatert; test_fr01 + fr23: bestått. Ikke pushet. Merk: systemet har fortsatt ingen avvikende åpningstider; teksten lover bare at de kan endres.
- Etter ønske: nr. 25 på nettsiden, linjelogo 117 px over «Saunalöyly» som vanlig tekst i Finlandica 400, 40 px (mellom railens 15–24 px tekst og sidenes 44 px overskrifter), sentrert. Konturene og den skjulte teksten fra nr. 30 er fjernet. DESIGN.md (token wordmark 40 px), EXPERIENCE.md og ASSETS.md oppdatert. Book seats-railen er 623 px høy. E2e fr01, fr02, fr05, fr22, fr23, fr30: 89 bestått. Ikke pushet.
- Etter ønske: navnet tilbake til størrelsen fra i går (Finlandica 52 px, -0.01em) og venstrestilt i linje med teksten under; logoen er fortsatt midtstilt (commit `ed269f6`). DESIGN.md og EXPERIENCE.md oppdatert. Book seats-railen er 636 px høy. Samme e2e-utvalg: 89 bestått. Ikke pushet.
- Etterpå, på lerretet: nr. 32–38, nettsidens ordmerke (logo 117 px midtstilt, navnet 52 px venstrestilt) i andre farger på strek og tekst, med en Book seats-knapp i knappeblå #B5D2E1 under for å se samspillet: lenkeblå #2F5A71 i alt; lenkeblå strek og mørk tekst; knappeblå strek og mørk tekst; kobber #8A5236 i alt; kobberstrek og mørk tekst; mosegrønn #2E6047 i alt; ringer i knappeblå med damp og tekst i lenkeblå. Bare forslag; nettsiden er uendret.
- Nr. 39 etter ønske: ringer og tekst i lenkeblå #2F5A71, damp i knappeblå #B5D2E1. Bare forslag; nettsiden er uendret.
- Nr. 40 etter ønske: som 39, men de to benkestrekene under dampen er lenkeblå. Bare forslag.
- Nr. 40 på nettsiden etter ønske (commit `cbf8bea`): ringer, benk og navn i `--color-link` #2F5A71, dampen i `--color-primary` #B5D2E1 (ny regel `.wordmark-steam`). DESIGN.md og ASSETS.md oppdatert. Samme e2e-utvalg: 89 bestått. Ikke pushet.
- Pushet `main` til origin etter ønske (`7e6bc86..b2b8093`, 17 commits): nr. 30, åpningstidene, nr. 25 og nr. 40 med loggene.
- Sikkerhetsregelen på landingssiden endret etter ønske til «Alcohol is not allowed in shared saunas.» (commit `94c7e12`); test_fr01 og EXPERIENCE.md oppdatert; test_fr01: 14 bestått. Ikke pushet. Lisa spurte om «NOK 250 per seat / incl. VAT» må stå på to linjer: ingen regel krever det, og på én linje er den 183 px av 240; uendret til hun bestemmer seg.
- Etter ønske (commit `fad3e93`): prisen på én linje, «NOK 250 per seat incl. VAT», og kolon i «Normal opening hours:». test_fr01 oppdatert; test_fr01 + fr23: 19 bestått, deretter test_fr01: 14 bestått. Ikke pushet.
- Konsekvent tegnsetting i landingsrailen etter ønske (commit `4f8c184`): punktum etter «Every day 10:00–22:00», «Sessions last 1 h 30 min» og «NOK 250 per seat incl. VAT», som i merknaden mellom dem; «Normal opening hours:» beholder kolon. test_fr01: 14 bestått. Ikke pushet. Book seats-railen («NOK 250 per seat in every session») er ikke endret.
- Book seats-railen etter ønske (commit `31d33db`): per-sete-linjen i samme størrelse som merknadene under (token total-note 17 / 1.45, før 15 / 1.35) og med punktum. «NOK 250 per seat in every session.» brøt over to linjer i 17 px, så den er forkortet til «NOK 250 per seat.», som Lisa ba om i det tilfellet. DESIGN.md og test_fr02 oppdatert; fr02 + fr05 + fr23: 31 bestått. Book seats-railen er 641 px høy. Ikke pushet.
- Book seats etter ønske (commit `7ba2bdd`): «NOK 250 per seat.» står nå under «Continue booking» ({spacing.3} over), med vanlig avstand (16 px) til neste avsnitt; totalen står fortsatt over knappen. Ny `PerSeatNote` i TotalBlock.js; test_fr02 og DESIGN.md oppdatert; fr02 + fr05 + fr23: 31 bestått.
- Landing etter ønske (commit `07d1a57`): «incl. VAT» fjernet, prisen er «NOK 250 per seat.». test_fr01: 14 bestått. Totalen, Review, kvitteringen og vilkårene sier fortsatt «incl. VAT». Ikke pushet.
- Pushet `main` til origin etter ønske (`203632c..7842c99`, 11 commits): alkoholregelen, pristekstene, tegnsettingen og per-sete-linjen under Continue booking, med loggene.
- Etter ønske (commit `5bf0961`): logoen midtstilt over navnet i stedet for i kolonnen (`.wordmark` er `width: fit-content`; navnet står fortsatt til venstre). Målt på Landing: midten av logo og navn er like (177,8 px). DESIGN.md oppdatert. E2e fr01, fr02, fr22, fr23, fr30: 81 bestått. Ikke pushet.
- Pushet `main` til origin etter ønske (fra `4c54f92`, 3 commits med denne loggen): logoen midtstilt over navnet.
- Etterpå, på lerretet: 5 design for faktadelen av landingskolonnen (åpningstider, øktlengde, merknad, pris), Fakta A–E: etiketter i små versaler over verdiene; tabell med tynne linjer; åpningstiden stor i Finlandica; lys boks med merknaden ved en knappeblå kant; prisen stor over knappene. Også side om side i `rail-preview.html` i scratchpad. Bare forslag; nettsiden er uendret.
- Fakta A2 på lerretet etter ønske: A uten punktum etter de tre verdiene; merknaden har fortsatt punktum. Side om side med A i `rail-a2.html`. Bare forslag.
- Fakta A2 på landingssiden etter ønske (commit `8021e8c`): `<dl>` med etiketter i små grå versaler (nye tokens `--type-rail-label-*`, 13 px / 600 / 0.08em) over verdiene uten punktum, og merknaden under i 15 px grå. Prisen står nå over merknaden. test_fr01 (etikettene kommer som versaler i innerText), DESIGN.md og EXPERIENCE.md oppdatert. fr01 + fr23: 19 bestått. Ikke pushet.
- Pushet `main` til origin etter ønske (fra `1501ac0`, med denne loggen): Fakta A2 på landingssiden.
- Etterpå, på lerretet: 5 design for Book seats-kolonnen (per-sete-pris og merknadene), Seter A–E: etiketter som på landingssiden (A2); pris over knappen og små merknader; boks «Good to know» med punktliste; merknader med knappeblå kant; kort pris med «changing time included» og lenken «Book a private sauna». Side om side i `seter-preview.html`. Bare forslag; nettsiden er uendret.
- Seter A2 på lerretet etter ønske: A, men gruppesetningen byttet med «Want to stay together as a group? Book a private sauna» (lenke) fra E, under «SHARED SAUNAS». Side om side med A i `seter-a2.html`. Bare forslag.
- Seter A2 i Book seats-kolonnen etter ønske (commit `796f70d`): under «Continue booking» en `<dl>` som på landingssiden: «Price» / «NOK 250 per seat», «Shared saunas» / setestatementet og «Want to stay together as a group? Book a private sauna» (lenke til /private-sauna), «Changing time» / «Part of your session». Ny `BOOK_RAIL` i copy.js; `PerSeatNote` og `.total-note` fjernet (tokenet `--type-total-note-*` står ubrukt). test_fr02, DESIGN.md og EXPERIENCE.md oppdatert. fr02 + fr05 + fr23 + fr30: 42 bestått. Book seats-railen er 681 px høy. Ikke pushet.
- Pushet `main` til origin etter ønske (fra `d0943bf`, med denne loggen): Seter A2 i Book seats-kolonnen.
- Landingssiden etter ønske, forslag 2 av 5 (commit `ecf1d84`): under «PRICE» står også «Private sauna from NOK 1850», laveste `whole_price_ore` fra `/api/venue` (utelates når ingen badstue tilbys hel). test_fr01 og EXPERIENCE.md oppdatert; fr01 + fr23: 19 bestått. Ikke pushet.
- Pushet `main` til origin etter ønske (fra `444549d`, med denne loggen): fra-prisen for privat badstue på landingssiden.
- Private sauna-kolonnen etter ønske, det første tekstforslaget (commit `ab9a8f8`): under «Continue booking» etiketter over verdiene: «Price» / «Per sauna, for one session», «The same however many you are»; «Saunas» / «Rauha, up to 7 · NOK 1850» osv. fra `/api/venue`; «Your group» / «Yours alone for the session»; «Changes» / «Move or cancel up to 72 hours before the session starts»; så «Want a seat instead? Book seats» (lenke). Gruppelinjen er forkortet fra forslaget («The sauna is yours alone for the session. Changing time is part of it.») fordi kolonnen ellers ble 806 px og Terms/Privacy havnet under 768 px; nå 757 px. Ny test for første visning i test_fr30; tab-rekkefølgen i testen har fått lenken. EXPERIENCE.md oppdatert. fr30 + fr23: 16 bestått, fr30 + fr02: 30 bestått. Ikke pushet.
- Pushet `main` til origin etter ønske (fra `6efcd38`, med denne loggen): faktaene i Private sauna-kolonnen.
- Etter ønske (commit `a6f4e1c`):
  - Private sauna: «Your group / Yours alone for the session» fjernet; ingressen er nå «Book a whole private sauna for your group for one session.». Kolonnen er 703 px.
  - Book seats: ny «Changes». Lisas tekst «Move seats or give them up for a voucher up to 12 hours before the session starts» ga 816 px med totalen vist (grense 768). Lisa valgte å slå «Changing time» inn i prisen («NOK 250 per seat, changing time included»), som ga 787 px, og deretter å korte Changes til «Move seats or give them up for a voucher up to 12 hours before». Nå 730 px uten totalen, og testen for første visning med totalen består. Punktum utelatt som i de andre verdiene.
  - test_fr02, test_fr30 og EXPERIENCE.md oppdatert. fr02 + fr05 + fr23 + fr30: 42 bestått og 1 feil i test_keyboard_alone_completes_the_three_choices_and_continues, som bestod ved to nye kjøringer (fr02: 18 bestått). Ikke pushet.
- Etter ønske (commit `cfde610`): «The same however many you are» fjernet fra prisen i Private sauna-kolonnen; kolonnen er 679 px. EXPERIENCE.md oppdatert; fr30: 12 bestått. Ikke pushet.
- Etterpå, på lerretet: Navn A–F, «löyly» i egen farge i ordmerket, vist i landingskolonnen: dampens blå #B5D2E1 (1,4:1); lys dampblå #6B93A8 (3,0:1); dyp dampblå #4F7F99 (3,9:1); «Sauna» mørk #26353D med «löyly» lenkeblå; kobber #8A5236 (5,7:1); grå #4C5D66 (6,2:1). Side om side i `navn-preview.html`. Bare forslag; nettsiden er uendret.
- Navn G og H på lerretet etter ønske: C med gradvis overgang fra lenkeblå #2F5A71 til dyp dampblå #4F7F99 (CSS `background-clip: text`), G over hele ordet, H med overgangen fra «löyly». Side om side med C i `navn-c.html`. Bare forslag.
- Navn H på nettsiden etter ønske (commit `661cfa0`): `.wordmark-name` får `linear-gradient(90deg, --color-link 45%, --color-steam-deep 100%)` med `background-clip: text` og `-webkit-text-fill-color: transparent` inne i `@supports`, så tvungne farger og eldre nettlesere beholder lenkeblått. Nytt token `--color-steam-deep: #4F7F99` (3,9:1). DESIGN.md oppdatert. E2e fr01, fr02, fr05, fr22, fr23, fr30: 90 bestått (axe inkludert). Ikke pushet.
- Pushet `main` til origin etter ønske (fra `7dbcf8d`, med denne loggen): Changes-teksten på Book seats, Private sauna-tekstene og navnet med fargeovergang.
- Etterpå, på lerretet: 7 design for ingressen om löyly under hero-bildet, vist med bildet og «Before you come» (Ingress 1–7, og dagens som referanse): 24 px Light; 20 px Regular; 18 px grå som bildetekst; etikett «LÖYLY» over 20 px Light; Finlandica 26 px; 22 px Light med knappeblå kant; delt med forklaringen i Finlandica 28 px og resten i 18 px grå. Side om side i `ingress-preview.html`. Bare forslag; nettsiden er uendret.
- Ingress 8 (21 px Light) og 9 (22 px Light) på lerretet etter ønske, linjehøyde 1,45, bredde 620 px. Sammen med 24 px Light og 20 px Regular i `ingress-21-22.html`. Bare forslag.
- Ingress 10 (23 px Light) på lerretet etter ønske. 21–24 px Light side om side i `ingress-21-24.html`. Bare forslag.
- Ingressen om löyly på landingssiden etter ønske (commit `80a1f64`): 22 px Light, linjehøyde 1,45 (token `--type-lead-*`, før 30 / 1,3), linjebredde 620 px (`--measure-lead` 732 px med sidemargene, før 800). DESIGN.md oppdatert. fr01 + fr23: 19 bestått. Ikke pushet.
- Etter ønske (commit `5955379`): ingressen 24 px Light, uten maksbredde, så linjene følger bildet og vinduet, med samme marg som resten av siden (56 px på hver side, `--space-9`); høyre kant flukter med kolonnene i «Before you come». `--measure-lead` fjernet. Kontrollert på 1366 og 1920 px. DESIGN.md oppdatert. fr01 + fr23: 19 bestått. Ikke pushet.
- Eksempler på sideoverskriftene (`--type-heading-xl`, brukt av «Before you come», «The saunas» og h1 på alle sider) i 44 (nå), 40, 36 og 32 px: skjermbilder av ekte sider med overstyrt CSS (forsiden, Book seats, Private sauna), samlet i `overskrifter.html` i scratchpad. Bare forslag; nettsiden er uendret.
- Sideoverskriftene til 36 px etter ønske (commit `a6db958`): `--type-heading-xl` 36 / 1,25 (før 44 / 1,12), gjelder h1 på alle sider og «Before you come» / «The saunas». Med linjehøyde 1,18 feilet test_fr16 (kalenderen i bookinglisten ved 200 % zoom stakk 0,16 px utenfor); 1,25 gir hele piksler, og testen bestod. Hele e2e-suiten: 225 bestått. DESIGN.md oppdatert. Ikke pushet.
- Lisa testet selv at sideoverskriftene på 36 px passer på landingssiden, bookingsidene og Administrator-sidene. Pushet `main` til origin etter ønske (fra `d93ce14`, med denne loggen): «Price» uten «The same however many you are», ingressen i 24 px Light over hele bildebredden, og overskriftene på 36 px.
- Etterpå, som eget artifact: 7 forslag til pynt i landingskolonnen (logo, fakta, knapper), i ekte størrelse 320 × 768 px ved siden av dagens versjon: 1 dampskille under navnet; 2 linjeikoner ved etikettene; 3 dobbel kantlinje (som logoens ringer) mot hovedkolonnen; 4 havbølger under knappene; 5 «Sauna word» (kiulu) under knappene; 6 dampbilde under knappene; 7 dobbel ramme rundt faktaene. https://claude.ai/artifact/3nwkxLuczyN7HnfP3jYZPx (kilde `kolonnepynt/index.html` i scratchpad). Kolonnen står til venstre på siden; tolket «høyre kolonne» som denne. Bare forslag; nettsiden er uendret.
- Nr. 3b i samme artifact etter ønske: nr. 3 uten den lille ringen, bare de to linjene langs kolonnens høyre kant. Bare forslag.

- Nr. 3b på nettsiden etter ønske (commit `1c70a94`): kolonnens høyre kant er en tykk (2,5 px) og en tynn (1 px, 6 px inn) linje i lenkeblått, som logoens ringer, fra toppen til bunnen av siden. Lagt på `.rail`, så den gjelder alle gjestesider med kolonnen (landing, Book seats, Private sauna, Details, Review, Confirmation, endringssidene, Terms og Privacy); `.shell` har `min-height: 100vh`, så linjen når bunnen av vinduet også på korte sider. Skjules når kolonnen stables under 1024 px. Hero-bildet starter nå 56 px inn fra kolonnen og går til høyre kant, som bildet under «Before you come» og båndet (beskåret, ikke skalert). DESIGN.md oppdatert. E2e fr01, fr02, fr05, fr22, fr23 (to filer), fr30: 107 bestått. Ikke pushet.
- Pushet `main` til origin etter ønske (`5f85d42..d54137a`, 4 commits): kolonnepynt-forslagene i loggen og nr. 3b med hero-bildet i linje med de andre bildene.
- Etterpå, som eget artifact: 7 forslag til pynt mellom delene på forsiden (ingress → Before you come → The saunas, og over Find us i stedet for den grå linjen), som skjermbilder av den ekte siden i 1366 px med CSS lagt inn via Playwright: 1 dampskille (linje med dampslør); 2 dobbel linje som kolonnelinjene; 3 ringmedaljong (mini-logo på linje); 4 kort dobbel strek over overskriftene; 5 bølgelinje; 6 lyst dampblått felt bak Before you come (#E9F1F5); 7 bare dampslør. https://claude.ai/artifact/5hBGvPyNF96SSzMFrTjDMG (kilde `seksjonspynt/` og `sections.py` i scratchpad). Bare forslag; nettsiden er uendret.
- Forslag 6 (fargefelt bak Before you come) i 7 farger etter ønske, som skjermbilder av den ekte siden: 1 dis #E9F1F5 (11,1:1); 2 lys dampblå #E2EDF2 (10,6:1); 3 himmelblå #D5E6EE (9,9:1); 4 knappeblå #B5D2E1 (8,0:1); 5 gråblå tåke #DDE5E8 (9,9:1); 6 sjøblå #D6E3E3 (9,6:1); 7 mørk lenkeblå #2F5A71 med lys tekst #F5F3EB (6,7:1). https://claude.ai/artifact/XcUU87jpuA3WzGJEqNCHrz (kilde `feltfarger/` og `felt.py` i scratchpad). Bare forslag.
- Lisa spurte om nr. 2 eller nr. 7 er mest brukervennlig: nr. 2 (høyere kontrast for lang tekst, fokusringen #2F5A71 ville nesten forsvunnet på nr. 7, lenkeblått beholder betydningen sin). Deretter nr. 2 på landingssiden etter ønske (commit `3f78c86`): «Before you come» på et lyst dampblått felt, nytt token `--color-panel` #E2EDF2, fra 56 px inn fra kolonnen til høyre kant; overskrift og kolonner 40 px inn og 56 px fra toppen; håndklebildet over hele feltets bredde lukker det (56 px over). Kontrast på feltet: tekst 10,6:1, muted 5,8:1, border 3,2:1, fokus 6,3:1. Linjen over «Find us» er uendret. DESIGN.md oppdatert (token og Before you come-raden). E2e fr01, fr05, fr22, fr23 (to filer): 77 bestått. Ikke pushet.
- Høyremarg på landingssiden etter ønske (commit `5c5130d`): hero-bildet, Before you come-feltet og dampbåndet slutter 56 px fra høyre kant, i flukt med Löyly-kortet; den blå fargen går ikke ut i margen. Bildene beskjæres: hero mister høyre side (`object-position: left`), håndklebildet og båndet venstre (`right`). Innholdet i feltet står 40 px inn på begge sider. DESIGN.md oppdatert. E2e fr01, fr05, fr22, fr23 (to filer): 77 bestått. Ikke pushet.
- Lisa testet selv at høyremargen er riktig og at bildene fortsatt ligger pent på siden.
- Etterpå, som eget artifact: 7 forslag til selgende tekst/pynt i eller over hero-bildet, som skjermbilder av første visning (1366 × 768) med CSS/HTML lagt inn via Playwright: 1 «Finnish saunas by the sea» nederst i bildet med mørk overgang; 2 «Heat, steam and the open sea.» over bildet; 3 rundt stempel «Swim all year round» med logoens doble ring; 4 «Sit in the heat. Swim in the sea. Repeat.» i himmelen; 5 faktastripe (4 badstuer, 365 dager sjøbad, 10–22); 6 dampblått kort over bildekanten «An evening by the sea»; 7 logoens dampslør over badstua med «Löyly». https://claude.ai/artifact/5BWJij4CdByHca8YbCtCa3 (kilde `heropynt/` og `hero.py` i scratchpad). Bare forslag; nettsiden er uendret.
- Kombinasjon etter ønske (teksten i 3, designet i 6), øverst i samme artifact: dampblått kort over bildekanten med «Swim all year round» og «Warm up in the sauna, cool off in the sea, and do it again.»; variant B med etiketten «SEA · SAUNA» over. Bare forslag.
- 5 eksempler etter ønske med teksten «Heat, steam and the open sea» i kortet fra nr. 6, øverst i samme artifact: A1 med setning under; A2 bare overskriften i et bredt, lavt kort; A3 med etiketten «SEA · SAUNA»; A4 i tre linjer, 36 px; A5 kortet til høyre over havet. «open sea» i dampblå `--color-steam-deep` unntatt i A1. Bare forslag.
- A2 B etter ønske, først i samme artifact: A2 med hele linjen i lenkeblått #2F5A71, uten dampblått på «open sea». Bare forslag.
- Nr. 2 B etter ønske, først i samme artifact: overskriften «Heat, steam and the open sea.» over bildet (Finlandica 44 px) med hele linjen i lenkeblått. Bare forslag.
- Nr. 2 B på landingssiden etter ønske, uten punktum (commit `e014834`): «Heat, steam and the open sea» over hero-bildet som `<p class="hero-tagline">` (ikke overskrift; ordmerket er fortsatt eneste h1), Finlandica 44 / 1,15 i lenkeblått, nytt token `--type-tagline-*`, 32 px fra toppen og 24 px over bildet, i 56 px-margene. Bildet flyttes ca. 107 px ned. test_fr01 (rekkefølge og tekst), DESIGN.md og EXPERIENCE.md oppdatert. E2e fr01, fr05, fr22, fr23 (to filer): 77 bestått. Ikke pushet.
- Pushet `main` til origin etter ønske (`d54137a..6e617d9`, 15 commits): Before you come-feltet, høyremargen, salgslinjen over hero-bildet og loggene.
- Etterpå, som eget artifact: 7 forslag til design/pynt for «Find us», som skjermbilder av den ekte forsiden i 1366 px fra dampbåndet og ned (CSS/HTML lagt inn via Playwright), med dagens som referanse: 1 etiketter (ADDRESS / CONTACT / MORE) som i kolonnen; 2 dobbel lenkeblå linje i stedet for den grå; 3 dampblått felt (#E2EDF2) med åpningstider; 4 liten ringlogo og «See you by the sea»; 5 linjeikoner for adresse, telefon og e-post; 6 mørk bunn i lenkeblått med lys tekst og logo; 7 lyst kort halvt over dampbåndet med dampslør-linje under. https://claude.ai/artifact/Vhejp3iRuhhPzC7JikmCgJ (kilde `findus/` og `findus.py` i scratchpad). Bare forslag; nettsiden er uendret.
- Nr. 2 B i samme artifact etter ønske, først: nr. 2 (dobbel lenkeblå linje) med «See you by the sea» i grått under overskriften. Bare forslag.
- Nr. 1 B i samme artifact etter ønske, først: nr. 1 (etiketter ADDRESS / CONTACT / MORE) med «See you by the sea» i grått under overskriften. Bare forslag.
- «See you by the sea» på landingssiden etter ønske, ellers dagens Find us (commit `ca25dd0`): `<p class="find-us-greeting">` under overskriften i `--color-muted`, 4 px under; overskrift og hilsen i en `<div>`, så de tre kolonnene er uendret. test_fr01 (linjene i Find us, også når venue-lesingen feiler), DESIGN.md og EXPERIENCE.md oppdatert. E2e fr01 + fr23: 19 bestått. Kontrollert med skjermbilde i 1366 px. Ikke pushet.
- Pushet `main` til origin etter ønske (`6e617d9..ef6f553`, 5 commits): «See you by the sea» under Find us og loggene med Find us-forslagene.

### Åpne punkter
Ingen.
