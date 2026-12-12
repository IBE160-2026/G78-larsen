# Refleksjon kodekvalitet

## 2026-12-12 kl. 07:39 — Lisa Larsen

### Oppgave
Lisa ba om tekst til refleksjonsrapporten, delen Kvalitet på koden: eksempler på forbedringer KI foreslo.

### Plan
- Leste triagetabellene («Review Triage Log») i de 43 specene i `.docs/implementation-artifacts/`, den samlede retroen for epic 1–5 (`epic-1-5-retro-2026-12-04.md`) og loggene for ruff og CI (932) og Change-side-hooken (905).
- Telte utfallene i tabellene og valgte eksempler med kilde: feil som ga 500, dato og tid, sikkerhet, tester som ikke kunne feile, duplisering, ustabile tester, linter. Tok også med eksempler på forslag Lisa avviste.

### Resultat
- Utkastet ble levert i chat, ikke i repoet. Det er klart til å limes inn.
- Tellingen fra tabellene er omtrentlig (telt med grep): rundt 410 funn, rundt 160 rettet (patch), rundt 30 utsatt (defer) og rundt 220 avvist (reject).
- Eksemplene i utkastet: NUL-tegn og store heltall som ga 500 (spec 1.5 #21, 1.1 BH2), 29. februar og sommertid (1.4 #1, #3, #4), passordbytte som ikke logget ut gamle økter (2.1 #5), en Set-Cookie-test som ikke kunne feile (1.2 BH3), fokus som falt til `<body>` (1.4 #13), retro F2 (217 like linjer, hooken bygget men utsatt, PR #68), F8a (keep-alive, 150 s) og F8b (referansen inneholdt «12»), og ruff (PR #37).

### Åpne punkter
Ingen.
