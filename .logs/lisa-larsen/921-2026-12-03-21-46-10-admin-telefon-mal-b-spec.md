# Administrator på telefon, mål B – spec

## 2026-12-03 kl. 21:46 — Lisa Larsen

### Oppgave
Lage spec for mål B fra Administrator-telefonsjekken: bookinglisten og Outbox på telefon (Seats-kolonnen, e-postbrudd, en tydelig Cancelled) og at Booking list-lenken husker siste dag. Startet med `bmad-build` i et nytt kontekstvindu på `fix/admin-phone-goal-b`.

### Plan
- Intensjonen er hentet fra `deferred-work.md` og [utlogging-tilbake-spec](922-2026-12-03-18-30-28-utlogging-tilbake-spec.md).
- Spec: [spec-admin-phone-goal-b.md](../../.docs/implementation-artifacts/spec-admin-phone-goal-b.md). «Godkjenn og stopp».

### Resultat
- Lisas beslutninger, ført inn i spec-en:
  - Kansellerte bookinger er skjult som standard. Avkrysningsboksen «Show cancelled (n)» står under Previous day og Next day.
  - Valget huskes per fane, også mellom dager. Det nullstilles ved Sign out og ved ny innlogging.
  - Når kansellerte vises, kommer de nederst i sesjonen, med dempet grå tekst og «Cancelled» i kursiv. Aldri strek over teksten.
  - Status står rett etter Reference.
  - En sesjon der alle bookingene er kansellert, viser «No active bookings».
  - En e-post i tabellen deles bare foran «@», og Email-kolonnen blir bredere.
  - Badstuenavnet i Seats er høyrejustert som tallene.
- Lisa valgte å dele spec-en, fordi den ble rundt 2 100 tokens med bryteren:
  - B1 (bookinglisten og Outbox) er denne spec-en.
  - B2 er at Booking list-lenken husker dagen. Den står i `deferred-work.md`.
- Commits: `a155d11`, `7c68cef`, `633cb17` (deling) og `0daf2e6` (`ready-for-dev`). Ingen kode er endret.

### Åpne punkter
- Implementer `spec-admin-phone-goal-b.md` (B1) i en ny `bmad-build`-økt på `fix/admin-phone-goal-b`. Ta deretter telefonsjekk.
- B2: Booking list-lenken husker siste dag, på egen gren etter B1. Ny telefonsjekk av tilbake-sveipet (se `deferred-work.md`).
