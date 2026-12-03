# Review: Pay med Voucher-feltet – spec

## 2026-12-03 kl. 10:18 — Lisa Larsen

### Oppgave
Rette to UX-svakheter på Review som telefontesten 2026-12-03 avdekket (se [landing-rekkefolge](925-2026-12-03-08-32-54-landing-rekkefolge.md) på grenen `feat/fr51-landing`): Pay gjør ingenting uten tilbakemelding mens en Voucher-quote er ute, og en skrevet, men ikke brukt kode ignoreres stille ved Pay.

### Plan
- `bmad-build`: undersøkelse og spec, deretter «Godkjenn og stopp».
- Spec: [spec-review-voucher-pay-feedback.md](../../.docs/implementation-artifacts/spec-review-voucher-pay-feedback.md).

### Resultat
- Ny gren `fix/review-voucher-feedback` fra `main`. `Review.js` er lik på `main` og `feat/fr51-landing`.
- Årsak: `pay()` returnerer stille mens `quoting.current` er sann (`Review.js:249`), og `api()` har ingen tidsgrense. `pay()` sender bare `applied` (`Review.js:267`).
- Lisas beslutninger:
  - Pay mens en quote er ute: Pay venter, viser svaret og betaler ikke; gjesten trykker igjen.
  - En kode som ikke er brukt: Pay bruker koden, viser radene og det nye beløpet, og stopper.
  - Ingen ny tekst.
  - En quote uten svar stopper etter 10 s med den eksisterende feilmeldingen «could not be checked».
- Spec-en er `ready-for-dev`, commit `169af55`. Ingen kode er endret.

### Åpne punkter
- Implementer `spec-review-voucher-pay-feedback.md` i en ny `bmad-build`-økt på `fix/review-voucher-feedback`.
