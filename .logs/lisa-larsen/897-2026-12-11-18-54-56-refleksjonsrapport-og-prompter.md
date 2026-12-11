# Refleksjonsrapport og prompter

## 2026-12-11 kl. 18:54 — Lisa Larsen

### Oppgave
Lisa ba om forslag til svar i refleksjonsrapporten, del 2.4 Utviklingsfaser: Fase 1 Planlegging, Fase 2 Analyse og design og Fase 3 Implementering. For hver fase skulle svaret si hva som ble gjort og hvordan KI ble brukt, med promptene. Til slutt ba hun om en fil i repoet med alle promptene fra alle faser.

### Plan
- Lese git-historikken, sesjonsloggene, `.memlog.md`-filene, faglærerens tilbakemeldinger, retroen og `sprint-status.yaml`.
- Skrive utkast til hver fase i chat (Fase 1 til 7.9.–1.11., Fase 2 til 29.10.–20.11., Fase 3 til 20.11.–4.12.).
- Hente promptene ordrett fra samtaleloggene til Claude Code (`~/.claude/projects/C--Booking-platform-G78-larsen/*.jsonl`) med et skript i scratchpad, og skrive dem til en Markdown-fil sortert per fase og dag.

### Resultat
- Utkast til Fase 1, 2 og 3 er levert i chat. Punkt 7–10 i Fase 2 og et utvalg prompter i Fase 3 er sitert ordrett.
- Ny fil [`.docs/ki-prompter.md`](../../.docs/ki-prompter.md) har 894 prompter fra 16.11. til 11.12.2026: 98 i Fase 2, 707 i Fase 3 og 89 i Fase 4 (fra 5.12.). Svar fra Claude, kommandoutskrift, agentvarsler, komprimeringssammendrag og tomme kommandoer som `/clear` er utelatt. Innlimt tekst er merket.
- Fila er sjekket for e-postadresser, passord, nøkler og lange tokener. Den inneholder ingen, bare testadressen `fill@example.com`.
- Committet på grenen `docs/prompt-logg` (fra `origin/main`), pushet, og PR #78 er opprettet.
- Funn: de eldste samtaleloggene er fra 16.11.2026. Promptene fra Fase 1 og fra Fase 2 før 16.11. (PRD-utkast, arkitektur, UX) finnes derfor ikke ordrett. Fila sier dette og viser til `.logs/`, `.memlog.md` og git-historikken.
- Grunnen til byttet fra SQLite til PostgreSQL 3.11 er allerede et åpent punkt i `issues.md` (2026-11-03) og er ikke lagt inn på nytt.

### Åpne punkter
- Refleksjonsrapporten må si at promptene fra Fase 1 og Fase 2 før 16.11.2026 ikke er lagret ordrett, og at de er gjenfortalt etter sesjonslogger og commits.
- Utkastet til Fase 3 sier «rundt 150 commits rett på main» (fra en prompt), mens retroen F3 teller 34 commits 2.12. Tallet må avklares før rapporten leveres.
- Skriptet som lager `.docs/ki-prompter.md` ligger bare i scratchpad. Avgjør om det skal inn i repoet, slik at fila kan lages på nytt.
