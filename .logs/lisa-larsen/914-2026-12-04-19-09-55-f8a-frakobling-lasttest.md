# F8a: frakoblingen i FR-10-lasttesten

## 2026-12-04 kl. 19:09 — Lisa Larsen

### Oppgave
Retro-tiltak 1: forklare hvorfor `test_mixed_load_keeps_every_window_consistent` mistet forbindelsen i CI-kjøring 47423974981 (F8a i [samlet-retro-epic-1-5](915-2026-12-04-18-24-25-samlet-retro-epic-1-5.md)). Ta også med den ustabile testen `tests/test_fr29_whole_booking.py:174`, og føre begge inn i `issues.md`.

### Plan
- Lese CI-loggen (`gh run view --log-failed`), testen, fixturene og hvordan `serve` starter uvicorn.
- Sette opp en hypotese (uvicorns `timeout_keep_alive` på 5 s mot klienter som gjenbrukes etter å ha stått ledige), og prøve den med en isolert repro, måling av ledig tid i testen og testen kjørt i løkke.
- Regne ut sannsynligheten for «12» i en bookingreferanse.
- Skrive funnene inn i retroen (F8a forklart, ny F8b) og sette tiltak 1 til `done` i `sprint-status.yaml`. Rettelsene lages ikke; de er åpne punkter.

### Resultat
- **Årsak F8a:** ikke en serverkrasj. Testen lager alle 160 klientene før runde 1 og gjenbruker dem over fire runder, så mange forbindelser står ledige i rundt 5 s. uvicorn (standard `timeout_keep_alive=5`, `src/booking_platform/__init__.py:56`) lukker en slik forbindelse samtidig som neste forespørsel kommer, og httpx gir `RemoteProtocolError: Server disconnected without sending a response`. Forespørselen nådde aldri appen: ingen 5xx og ingen tapt skriving.
- **Bevis:**
  - I CI feilet `c.delete("/api/holds")` på `:208`. Backend-en (felles for hele økten) svarte videre, og de andre 685 testene passerte.
  - Måling under testen (3 kjøringer): rundt 750 forespørsler på gjenbrukte klienter, 55–77 etter 4–6 s ledig, 4–11 etter 4,9–5,1 s ledig.
  - Isolert repro med bare uvicorn: 35/120 tapt med nøyaktig CI-meldingen, mot 0/120 med `timeout_keep_alive=30`.
  - Testen i løkke lokalt: 2 feil på 46 kjøringer, begge på `:208` (`WinError 10054`, Windows-varianten av samme race). Backend-loggen fra den andre har ingen traceback, ingen 5xx og ingen advarsel: serveren så aldri forespørselen som falt bort.
- **F8b:** linje 174 sjekker at ingen linje før «Manage your booking» inneholder «12». Referansen står i de linjene og er 8 tilfeldige Crockford base32-tegn, så testen feiler i 0,68 % av kjøringene (1 av 147).
- **Endret:** `.docs/implementation-artifacts/epic-1-5-retro-2026-12-04.md` (F8a forklart, F8b, tiltak 1, vurderingen og det åpne spørsmålet) og `sprint-status.yaml` (`epic-5-retro-item-1` satt til `done`). Gren `docs/f8a-frakobling`.
- Repro-skriptene ligger utenfor repoet, i scratchpad (`ka/repro2.py`, `plug/idlegaps.py`).

### Åpne punkter
- ~~F8a-rettelse~~ laget samme dag, se seksjonen under.
- F8b-rettelse: `tests/test_fr29_whole_booking.py:174` må fjerne referansen fra linjene før «12»-sjekken (`line.replace(ref, "")`).

## 2026-12-04 kl. 19:33 — Lisa Larsen

### Oppgave
Pushe og åpne PR, og rette F8a ved å sette `timeout_keep_alive` høyere i `serve` (Lisas valg av de to alternativene).

### Plan
- Én konstant `KEEP_ALIVE_SECONDS = 150` i `src/booking_platform/__init__.py`, brukt av både `serve` og `dev`. Den må være lengre enn Caddys ledigtid mot upstream (2 min).
- En test som sender en ny forespørsel på samme socket etter 6 s ledig tid, og en mutasjonssjekk med 5 s.
- Kjøre FR-10-lasttesten i løkke og hele API-suiten, og gi grenen nytt navn `fix/f8a-keep-alive` før push, fordi den nå inneholder en kodeendring.

### Resultat
- `src/booking_platform/__init__.py`: uvicorn startes med `timeout_keep_alive=KEEP_ALIVE_SECONDS` (150 s).
- `tests/test_keep_alive.py`: to tester. Med `KEEP_ALIVE_SECONDS = 5` feiler begge, og med 150 s passerer de.
- FR-10-lasttesten i løkke: 0 feil på 40 (før: 2 på 46). `uv run pytest --ignore=tests/e2e -q`: **688 passed**. `ruff check` er ren.
- Retroen (F8a «Fixed», tiltak 1, vurderingen og spørsmålet) og `issues.md` (punktet om F8a-rettelsen er lukket) er oppdatert.

### Åpne punkter
- F8b (`tests/test_fr29_whole_booking.py:174`, «12» i referansen) er fortsatt åpen i `issues.md`.

## 2026-12-04 kl. 19:41 — Lisa Larsen

### Oppgave
Merge PR #54.

### Plan
- Merge med merge-commit etter grønn CI (API-tester og ruff), og deretter loggen på egen gren `chore/logg-pr-54`.

### Resultat
- PR #54 er merget til `main` (`42ca00d`). F8a-forklaringen, `timeout_keep_alive` = 150 s og `tests/test_keep_alive.py` ligger nå på `main`.

### Åpne punkter
- F8b (`tests/test_fr29_whole_booking.py:174`) er fortsatt åpen i `issues.md`.
