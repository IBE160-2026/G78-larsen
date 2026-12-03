# Samlet telefonsjekk fra main

## 2026-12-03 kl. 17:48 — Lisa Larsen

### Oppgave
Merge PR #44, og ta en samlet telefonsjekk av `main` etter at Voucher-rettelsen (#43), mobiloppsettet (#41), den faste handlingslinjen (#42) og rekkefølgen på landingssiden (#44) er merget.

### Plan
- Vanlig merge av #44 etter grønn CI.
- LAN-stakken bygd fra `main` (`9851a95`) på `https://192.168.0.3:8443`, med samme midlertidige override og Caddyfile i scratchpad som tidligere i dag, ikke i repoet. En ny test-Voucher på NOK 1 000 (id 6) lagt rett inn i databasen `booking`.
- Forrige økter: [review-voucher-pay-spec](924-2026-12-03-10-18-00-review-voucher-pay-spec.md) og [landing-rekkefolge](925-2026-12-03-08-32-54-landing-rekkefolge.md).

### Resultat
- PR #44 er merget inn i `main` med vanlig merge (`9851a95`). Ingen åpne PR-er igjen.
- Telefonsjekk på Samsung A57 (Lisa), alle bestått:
  1. Landingssiden: riktig rekkefølge, og taglinen vises ikke.
  2. Handlingslinjen: Total og Continue ligger fast nederst på Book seats og Private sauna og dekker aldri feltet hun skriver i.
  3. Voucher-feltet: en kode som er skrevet inn, men ikke brukt, blir brukt ved første trykk på Pay, og neste trykk betaler delingen.
  4. Fri test: alt ligger riktig på skjermen. Alle lenker virker, også Back. Hun booket og flyttet en badstue, og booket og kansellerte enkeltplasser mot Voucher.
- Test-Voucher id 6 er brukt opp og blir liggende som testdata.
- Stakken kjører igjen bare på localhost.

### Åpne punkter
- Ikke testet på en smalere telefon enn Samsung A57. 320 px er dekket av e2e-testene (WCAG 1.4.10), men ikke sjekket på en ekte enhet.

## 2026-12-03 kl. 18:14 — Lisa Larsen

### Oppgave
Telefonsjekk av Administrator-sidene (Samsung A57) på LAN-stakken fra `main` (`9851a95`).

### Plan
- Samme LAN-oppsett som over. Innlogging med den lokale testbrukeren fra README.

### Resultat
- Innlogging: OK. Datonavigasjon, Admin-linjen og Outbox: OK. Utlogging fører til innloggingssiden.
- Booking list: OK, med disse funnene:
  - I Seats-kolonnen står tall og badstuenavn ikke helt på linje (eksempel: 16.12.2026, 17:30–19:00). Kolonnen er 80 px og `.num` (høyrejustert).
  - Lange e-postadresser deles inne i navnet og ved «@». Regelen fra FR-51 (`23c0cdb`) bryter foran «@», men `overflow-wrap: anywhere` på `.booking-table td` kan også bryte inne i navnet.
  - Status (Active, Cancelled) står helt til høyre, så på telefon må man rulle langt sidelengs for å se den. Lisas forslag: rød farge på hele raden når status er Cancelled, så den skiller seg fra Active.
- Etter utlogging viser en tilbake-sveip et kort glimt av Administrator-siden før innloggingssiden kommer, hver gang. `AdminBar.js` bruker `router.replace`, men tidligere Administrator-sider ligger fortsatt i historikken. Siden tegnes før API-svaret `401` sender videre. `test_fr15_sign_in.py` sjekker bare at Back ender på innloggingen, ikke hva som vises før det.
- Stakken kjører igjen bare på localhost.

### Åpne punkter
- Glimt av Administrator-siden ved tilbake etter utlogging: avklar om gjestedata (navn, e-post) vises i glimtet. Hvis ja, er det et personvernproblem på en delt enhet.
- Seats-kolonnen i bookinglisten: tall og badstuenavn står ikke på linje.
- E-post i bookinglisten deles inne i navnet, ikke bare foran «@».
- Status i bookinglisten er vanskelig å finne på telefon; vurder en tydeligere Cancelled (designvalg, ikke bare farge, jf. WCAG 1.4.1) og/eller Status lenger til venstre.
