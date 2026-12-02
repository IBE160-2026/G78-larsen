# Ingen commits rett på main

## 2026-12-02 kl. 19:29 — Lisa Larsen

### Oppgave
Rydde opp i at rundt 150 commits har gått rett på `main` uten gren eller PR siden PR #35, mens kravsporingen sier «én gren og én PR per story». Gjøre sporingen synlig, og legge arbeidet framover i grener og PR-er.

### Plan
- Telle hva som faktisk gikk rett på `main` etter PR #35 (`git rev-list --first-parent --no-merges`).
- Ikke skrive om historikken. Det ville krevd force-push til `main`, og PR-er laget i etterkant ville gitt et falskt bilde av prosessen. Avviket dokumenteres åpent i stedet.
- Sperre for videre direkte commits: branch protection på GitHub hvis kontoen har rettighetene, ellers git-hooks i repoet.
- Regelen i `CLAUDE.md` (gjelder også sesjonslogger), i README og i minnet. Alt på grenen `chore/branch-guard` med PR.

### Resultat
- Opptelling: 135 commits rett på `main` 1.–2.12: 98 sesjonslogger og 37 justeringer, mest av landingssiden og sidekolonnen (10 `feat`, 16 `style`, 8 `copy`, 3 `docs`).
- Branch protection er ikke mulig: kontoen har `push`, men ikke `admin` på repoet. Ingen rulesets finnes.
- `2e089f4`: `.githooks/pre-commit` nekter commit mens `main` er sjekket ut, og `.githooks/pre-push` nekter push til `refs/heads/main`. Begge er slått på i denne klonen med `git config core.hooksPath .githooks`. Testet: commit på `main` og push til `main` nektes, mens push av en gren går. En tom testcommit som slapp gjennom ved første forsøk (stash fjernet hookene), fantes bare lokalt og er fjernet.
- `d44c1ef`: `CLAUDE.md` har fått regelen «Aldri rett på `main`», også for sesjonslogger. README «Prosess» forklarer regelen og hvordan hookene slås på. Rad 1 i sensorveiledningen nevner avviket 1.–2.12 åpent, med tallene, og at historikken ikke er skrevet om.
- Minne: `aldri-rett-paa-main.md`.

### Åpne punkter
- Branch protection på `main` (krev PR og grønn CI) må settes av noen med admin-rettigheter i organisasjonen IBE160-2026, for eksempel læreren. Hookene virker bare i kloner der `core.hooksPath` er satt.
