# Refleksjon alle faser

## 2026-12-14 kl. 06:37 — Lisa Larsen

### Oppgave
Lisa ba om nye oversikter over hver fase (Fase 1–4) i refleksjonsrapporten, med svar på «Hva gjorde dere i denne fasen?» og «Hvordan brukte dere KI her? Inkluder ALLE stegene dere gjorde». Promptene skulle leses, men ikke legges inn. I stedet skulle det være en lenke til der promptene kan leses på GitHub.

### Plan
- Kjørte `/bmad-help` først. Ingen påkrevde BMad-steg gjenstår.
- Leste alle 1 496 promptene i `.docs/ki-prompter.md` i forkortet form, uten innlimt tekst: F1 328, F2 372, F3 707 og F4 89.
- Leste resultatene i nøkkelloggene (`987`, `986`, `970`, `969`, `958`, `937`, `915`, `914`, `910`, `908`, `907`, `901`, `900`, `898`, `893`, `891`, `890`) og de første commitene i git.
- Brukte samme faseinndeling som `ki-prompter.md`, så lenkene peker til riktig seksjon: F1 7.9.–1.11., F2 2.11.–20.11. (til Story 1.1), F3 20.11.–4.12. og F4 5.12.–15.12.

### Resultat
- Utkastet til alle fire fasene ble levert i chat, ikke i repoet. Det har ingen ordrette prompter, og hver fase har en lenke til sin seksjon i `.docs/ki-prompter.md` på GitHub.
- Etterpå: alle fire fasene er levert på nytt i listeformat (Steg / KI-verktøy / Hva KI gjorde / Hva jeg gjorde), delt i Del 1 «Hva gjorde jeg» og Del 2 «Hvordan brukte jeg KI». Fase 3 har 30 steg og Fase 4 har 26, kontrollert mot alle promptene og loggene `968-…` til `888-…`.
- Ingen filer er endret utenom denne loggen og `issues.md`.

### Åpne punkter
- `.docs/ki-prompter.md` slutter 11.12. Promptene fra øktene 12.–14.12. (røyktest, sårbarhetssjekk, sprint-status, refleksjon) står ikke der. Lisa avgjør om de skal legges til før innleveringen.
- Fasegrensepunktene i `issues.md` (Fase 1/2 og Fase 3/4) kan lukkes hvis Lisa bruker grensene fra `ki-prompter.md`, slik utkastet gjør.
