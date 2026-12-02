# CLAUDE.md

**Aldri rett på `main`.** Alt arbeid, også små justeringer og sesjonslogger, gjøres på en egen gren (`feat/…`, `fix/…`, `copy/…`, `docs/…`, `chore/…`) og går inn i `main` bare gjennom en pull request med grønn CI. Står du på `main` når en oppgave starter: lag gren først. Sesjonsloggen committes på samme gren som arbeidet. `.githooks/` nekter commit og push på `main` (slås på med `git config core.hooksPath .githooks`).

**Logg sesjonen.** Når en oppgave/økt avsluttes — før sluttoppsummeringen — bruk `sesjonslogg`-skillen: den logger Oppgave + Plan + Resultat + åpne punkter per bruker i `.logs/<bruker>/` og fører åpne punkter i `.logs/<bruker>/issues.md`.
