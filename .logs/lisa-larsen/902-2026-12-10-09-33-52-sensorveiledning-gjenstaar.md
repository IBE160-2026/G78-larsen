# sensorveiledning-gjenstaar

## 2026-12-10 kl. 09:33 — Lisa Larsen

### Oppgave
Sjekke om noe i sensorveiledningen ([`sensorveiledning-kravsporing.md`](../../.docs/sensorveiledning-kravsporing.md)) gjenstår, og deretter rette «Gjenstår» i rad 4 og 6 med en gang.

### Plan
- Gå gjennom «Gjenstår» i alle sju radene og varseltegnene mot README og repoet.
- Rette rad 4 og 6 på grenen `docs/sensorveiledning-gjenstaar`. Tallene i rad 1 og 3 venter til etter klone-sjekken i frysen.

### Resultat
- Det eneste som faktisk gjenstår, er en ny sjekk på en ren klone av `main` før man 14.12 kl. 12:00 (rad 6 og varseltegnet om README-kommandoer). Punktet står allerede åpent i `issues.md` (ren-klone-sjekk).
- `49db258`: i rad 4 er «Skjermbilder i README» strøket og merket gjort 2026-12-09 (`b398ef8`, `a0e8643`). I rad 6 er skjermbildene og «Ikke levert» strøket og merket gjort 2026-12-09 (retro F9). Klone-sjekken står igjen som det eneste som gjenstår.
- Lisa sa at manuell testing gjenstår. Det er lagt inn som «Gjenstår» i rad 3, med frist før man 14.12 kl. 12:00, så feil kan rettes via PR. Kandidater fra `issues.md`: skjermleser på landingssiden ved 320 px og 200 % zoom, og telefonsjekk på en smalere skjerm enn Samsung A57.
- Punktet fra 2026-11-06 om 200 %-testen på 1366 × 768 og 1920 × 1080 er lukket. Det ble kjørt 2026-11-24 (`tests/manual/core-accessibility.md` rad 2).
- Tallene i rad 1 og 3 (58 PR-er, 88 sesjonslogger, 1000 tester, per 9.12) er ikke oppdatert ennå. Lisa valgte å vente med dem til etter klone-sjekken.

### Åpne punkter
- Manuell testing i frysen: Lisa tester flytene for hånd på `main` før man 14.12 kl. 12:00 (sensorveiledningen rad 3).
- Oppdater tallene i rad 1 og 3 i sensorveiledningen (PR-er, sesjonslogger, tester) etter klone-sjekken i frysen.
