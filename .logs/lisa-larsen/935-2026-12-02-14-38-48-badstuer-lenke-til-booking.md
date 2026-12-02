# Badstuer – lenke til booking

## 2026-12-02 kl. 14:38 — Lisa Larsen

### Oppgave
Lisa ba om 5 eksempler på hvordan badstuene i avsnittet «The saunas» på landingssiden kan lenke til bookingen.

### Plan
- Lage et Design-lerret (claude.ai-artifact) med 5 tegneflater, hver en kopi av «The saunas» i nettsidens farger, skrift og de ekte badstuebildene, med ulik lenkeløsning.
- Lenkene peker til Private sauna-bookingen, siden en Seat-booking ikke velger badstue (jf. kommentaren i `SaunaCard.js`: kortet er bevisst «not a link»).

### Resultat
Publisert som privat artifact: https://claude.ai/artifact/8tR9wg2puVRdCVGRwnZE8m
1. Tekstlenke under hvert kort: «Book Rauha as a private sauna».
2. Hele kortet er lenken: navnet i lenkeblått med pil, understreket ved hover.
3. Sekundærknapp i kortet (lys flate, mørk kant, knappeblå ved hover): «Book Rauha privately»; størrelse og pris på én linje.
4. Pris og lenke på én linje under en tynn strek: «Private sauna: NOK 1850 … Book →».
5. Kortene uendret; under dem et lyseblått panel med «Shared saunas» (Book seats-knapp) og «A sauna to yourselves» (lenke per badstuenavn).
Bare forslag; ingen endringer i kodebasen.
- Etterpå: Lisa droppet ideen, fordi knappene «Book seats» og «Book private sauna» allerede står i railen til venstre. Badstuekortene forblir uten lenke; lerretet er beholdt som referanse.

### Åpne punkter
- ~~`/private-sauna` tar ikke imot en forhåndsvalgt badstue (ingen `?sauna=`-parameter). Velges et forslag der lenken gjelder én badstue, må siden lære å forhåndsvelge den.~~ Bortfalt: ideen er droppet.
