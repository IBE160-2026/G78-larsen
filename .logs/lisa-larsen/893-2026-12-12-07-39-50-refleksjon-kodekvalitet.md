# Refleksjon kodekvalitet

## 2026-12-12 kl. 07:39 — Lisa Larsen

### Oppgave
Lisa ba om tekst til refleksjonsrapporten, delen Kvalitet på koden: eksempler på forbedringer KI foreslo.

### Plan
- Leste triagetabellene («Review Triage Log») i de 43 specene i `.docs/implementation-artifacts/`, den samlede retroen for epic 1–5 (`epic-1-5-retro-2026-12-04.md`) og loggene for ruff og CI (932) og Change-side-hooken (905).
- Telte utfallene i tabellene og valgte eksempler med kilde: feil som ga 500, dato og tid, sikkerhet, tester som ikke kunne feile, duplisering, ustabile tester, linter. Tok også med eksempler på forslag Lisa avviste.

### Resultat
- Utkastet ble levert i chat, ikke i repoet. Det er klart til å limes inn.
- Tellingen fra tabellene er omtrentlig i det første utkastet (telt med grep). Den nøyaktige tellingen står i seksjonen under.
- Eksemplene i utkastet: NUL-tegn og store heltall som ga 500 (spec 1.5 #21, 1.1 BH2), 29. februar og sommertid (1.4 #1, #3, #4), passordbytte som ikke logget ut gamle økter (2.1 #5), en Set-Cookie-test som ikke kunne feile (1.2 BH3), fokus som falt til `<body>` (1.4 #13), retro F2 (217 like linjer, hooken bygget men utsatt, PR #68), F8a (keep-alive, 150 s) og F8b (referansen inneholdt «12»), og ruff (PR #37).

### Åpne punkter
Ingen.

## 2026-12-12 kl. 08:59 — Lisa Larsen

### Oppgave
Lisa ba om en nøyaktig telling av review-funnene.

### Plan
- Et skript i scratchpad leste «Review Triage Log» i alle `spec-*.md`: både tabellene (Route-kolonnen, `\|` inne i cellene tatt hensyn til) og seksjonene som er skrevet som punktlister. Rader med «no gaps» og linjen om at Blind Hunter ble hoppet over er ikke talt. Fire rader uten Route ble lest for hånd (alle «false»).

### Resultat
- 41 av 43 specer har review-funn. Seksjonen er tom i `spec-5-5-placement-model-test.md` og `spec-change-page-hook.md`.
- 675 funn: 259 rettet, 41 utsatt, 372 avvist og 3 «intent gap» (specen var uklar).
- Av de 372 avviste var 167 merket «false», altså ikke en reell feil. De øvrige 205 var reelle, men ble ikke rettet (lav risiko, utenfor scope eller allerede avgjort i arkitekturen). Tallet «false» for punktlistene er klassifisert etter ordlyden.

### Åpne punkter
Ingen.
