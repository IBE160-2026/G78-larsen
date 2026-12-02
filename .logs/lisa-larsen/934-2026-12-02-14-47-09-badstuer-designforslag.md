# Badstuer – designforslag

## 2026-12-02 kl. 14:47 — Lisa Larsen

### Oppgave
Lisa ba om 7 forslag til designendringer i avsnittet «The saunas» på landingssiden (pynt, skille o.l.). Forslagene skal passe med resten av siden.

### Plan
- Lese `frontend/app/page.js`, `components/SaunaCard.js`, `lib/sauna-copy.js` og Landing-delen av `app/styles.css`.
- Bare bruke det siden alt har: Finlandica, lenkeblått og steam-deep, panel-blått, 1 px-strekene fra Rule list, rail-label-stilen, rette hjørner, ingen skygger, {spacing.9}-margene.
- Ingen lenker på kortene (droppet i [badstuer-lenke-til-booking](935-2026-12-02-14-38-48-badstuer-lenke-til-booking.md)).

### Resultat
Sju forslag gitt i chat, ingen kodeendringer:
1. En 1 px strek over navnet på hvert kort, som over titlene i Rule list.
2. Betydningen av navnet som liten etikett i rail-label-stil over navnet (PEACE, STEAM, GLOW, ENCHANTMENT).
3. Badstuenavnene i lenkeblått, som tagline-linja.
4. Introteksten i lead-stil (24 px Light), som venue-description.
5. Størrelse og pris som etikett over verdi, som rail-facts (A2).
6. En liten strek-logo eller 1 px strek mellom Before you come-panelet og overskriften.
7. Kortene på en lys flate (`--color-surface`) med indre marg, eller hele seksjonen på flaten mellom margene.

### Åpne punkter
Ingen.

## 2026-12-02 kl. 18:55 — Lisa Larsen

### Oppgave
Lisa ba om å se de sju forslagene i nettleseren.

### Plan
- Lage et Design-lerret (claude.ai-artifact) med «The saunas» slik avsnittet er i dag, og ett kort per forslag ved siden av.
- Bruke de ekte badstuebildene, Finlandica og Source Sans 3 og fargene fra `styles.css`. Navn, størrelse og pris er hentet fra `seeds/venue.json`.

### Resultat
Publisert som privat artifact: https://claude.ai/artifact/EAyiXhaV5qpUxfZRksjBab
- Øverste rad: Nå, 1 (strek over navnet), 2 (betydningen som etikett), 3 (navnene i lenkeblått).
- Nederste rad: 4 (ingress i lead-stil), 5 (fakta som etikett over verdi), 6 (logo som skille), 7 (lys flate under kortene).
- En lyseblå stripe øverst på hvert kort viser hvor «Before you come»-panelet slutter.
Ingen endringer i kodebasen.

### Åpne punkter
Ingen.

## 2026-12-02 kl. 19:00 — Lisa Larsen

### Oppgave
Lisa ba om et eksempel der forslag 1 og 4 er kombinert.

### Plan
- Legge til et nytt artboard på samme lerret med strek over navnet (1) og ingress i lead-stil (4).

### Resultat
Nytt artboard «1 + 4» står til høyre for forslag 3 på https://claude.ai/artifact/EAyiXhaV5qpUxfZRksjBab. Ingen endringer i kodebasen.

### Åpne punkter
Ingen.

## 2026-12-02 kl. 19:10 — Lisa Larsen

### Oppgave
Lisa valgte eksempelet «1 + 4» og ba om at det tas i bruk på landingssiden.

### Plan
- Endre CSS for «The saunas» i `frontend/app/styles.css` og oppdatere spesifikasjonen i DESIGN.md tilsvarende.

### Resultat
- `frontend/app/styles.css`: `.saunas-intro p` bruker lead-stilen (24 px / 1.45 / 300). `.sauna-card .heading-lg` har `{spacing.4}` over, en 1 px `--color-border`-strek og `{spacing.3}` mellom streken og navnet.
- `DESIGN.md`: raden for «The saunas», Lead-raden og Sauna card-punktet er oppdatert, merket «Lisa, 2026-12-02, proposals 1 + 4».
- Frontend-containeren er bygget på nytt. `tests/e2e/test_fr01_landing.py` ga 14 bestått, og den nye CSS-en serveres på https://localhost:8443.
- Committet som 72dd003 («feat: line over the Sauna names and a lead intro under The saunas»), ikke pushet.

### Åpne punkter
Ingen.

## 2026-12-02 kl. 19:20 — Lisa Larsen

### Oppgave
Lisa ba om en strek over «Find us» (under dampbildet) som tilsvarer streken over badstuenavnene.

### Plan
- `.find-us` hadde allerede `border-top`, men streken lå tett inntil dampbildet og var ikke synlig. Gi den samme avstand som over badstuenavnene.

### Resultat
- `frontend/app/styles.css`: `.find-us` har nå `margin-top: {spacing.4}` og `padding-top: {spacing.3}` (før: `padding-top: {spacing.6}`).
- `DESIGN.md`: Find us-raden er oppdatert.
- Frontend-containeren er bygget på nytt, og `tests/e2e/test_fr01_landing.py` ga 14 bestått. Committet som 8d720be, ikke pushet.

### Åpne punkter
Ingen.

## 2026-12-02 kl. 19:30 — Lisa Larsen

### Oppgave
Lisa ba om push.

### Plan
- Pushe `main` til `origin`.

### Resultat
`main` er pushet til origin (ef6f553..d915b9c, 12 commits). Blant dem er 72dd003 (strek over badstuenavnene og ingress i lead-stil) og 8d720be (strek over Find us).

### Åpne punkter
Ingen.
