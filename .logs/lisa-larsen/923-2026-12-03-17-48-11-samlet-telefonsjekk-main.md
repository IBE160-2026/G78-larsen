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
