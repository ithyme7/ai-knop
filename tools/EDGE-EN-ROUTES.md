# Jarvis 10.9 op Android

## Wat er op de telefoon verandert

De balk uit [PR 8](https://github.com/ithyme7/ai-knop/pull/8) is overgezet naar de 10.7-lijn. Het toetsenbord blijft de hoofdroute. Met de microfoon in het invoervak kun je een concept of antwoord aanvullen. Je houdt de tekst in beeld en beslist wanneer je die verstuurt. Bij een leeg invoervak zonder open vraag kan een spraakopdracht direct starten. De eerste meting op een Galaxy S24 Ultra met 10.8 gaf 1 pixel tussen de onderkant van de editor en de bovenrand van het toetsenbord bij 4 pixels tolerantie. De bediening en rand waren aanwezig. De 15 proeven met spraakresultaten gebruikten gesimuleerde Android-terugmeldingen. Er is geen stem opgenomen.

**Eén akkoord per opdracht** dekt ook herkenbare, unieke resultaatknoppen in een lijst of webpagina van een gewone app. De controle gebruikt onder meer de rol van de knop, de titel, de bovenliggende lijst en de actuele schermtoestand. De app controleert dit opnieuw voor de klik. Ook bij dezelfde titel kan een andere functie om bevestiging vragen. Bij een onduidelijke actie, een echte keuze of aanvullende Android-rechten kan de taak pauzeren. STOP beëindigt de lopende opdracht. Een al door Android aanvaarde klik kan nog aankomen.

De gesimuleerde Android-controller doorliep vijf opdrachten van zes opeenvolgende resultaatknoppen met nul tussenbevestigingen. De 141 controles voor dit onderdeel omvatten ook gewijzigde acties en STOP. De controle van de balk en de tikproef zijn afzonderlijk herhaalbaar in Termux bij een gekoppeld toestel in rust.

```sh
python tools/test_edge_editor.py
python tools/test_fifty_trial.py
python tools/edge_trial.py --device
python tools/fifty_trial.py --device
```

De laatste opdracht start één reeks in een eigen dialoogvenster. Iedere klik gaat via Android ACTION_CLICK. Dezelfde fysieke knop krijgt telkens een andere resultaattitel. Een teller in de ontvanger én een nieuwe schermlezing moeten de overgang bevestigen. Het laatste label dient alleen als bewijs. De proef houdt STOP in beeld en stopt bij focusverlies. De meting blijft lokaal en bevat alleen tijden, aantallen en statuscodes. Er zijn geen externe apps, beelden of modelbeslissingen nodig. De proef meet de Android-uitvoering bij een vast doel. De afzonderlijke tests van de controller dekken de beslissingen over bevestigen.

### Eerste meting op een Galaxy S24 Ultra met 10.9

In één reeks kwamen 50 van de 50 Android-klikken aan. Alle 50 volgende schermtoestanden werden bevestigd. Er waren nul herlezingen na een mislukte controle en er was geen gebruikersinvoer nodig tussen de klikken. De proef start buiten de toestemmingsdialoog van de agent en meet de lokale uitvoering met de toegestane knoppen.

| Meting | Resultaat |
| --- | ---: |
| Volledige proeftijd vanaf ontvangst door de app | 4,823 s |
| Som van de 50 cycli van lezen tot en met eindcontrole | 4,394 s |
| Gemiddelde lokale cyclus | 87,88 ms |
| Mediaan | 91,50 ms |
| P95 | 107,35 ms |
| Langste cyclus | 110,03 ms |
| Cycli onder 150 ms | 50/50 |

De tijd tussen de start van het Termux-script en ontvangst door Android valt buiten de meting. In andere apps komen onder meer paginalaadtijd, animaties en mogelijke nieuwe modelrondes erbij.

## Wat de 100 commits meten

[PR 9](https://github.com/ithyme7/ai-knop/pull/9) en [PR 10](https://github.com/ithyme7/ai-knop/pull/10) bevatten experimenten. Deze versie gebruikt de bestaande routeplanner. De proeven hieronder lezen de kandidaat uit een afzonderlijke vertrouwde checkout van commit `1e09387dda963e9f124f780293ea4ac806294c35`. Er is geen verbinding met een echte app tijdens de routevergelijking.

Na 14 oefeningen daalt het aantal aanroepen van de gesimuleerde planner van 1.456 naar 1.132 over 368 taken. Dat is 22,25% minder. Een leeg routegeheugen levert daar geen besparing op. In deze set zijn er 304 successen en 64 verwachte blokkades.

Een extra proef verwisselt Bibliotheek en Verkennen als doel in hetzelfde menu. Beide bestemmingen blijven beschikbaar. In 32 volgordetests per richting koos de aangeleerde route bij alle 64 gevallen de oude bestemming. Zonder geheugen ging het 64 keer goed. Met de extra regel dat een lokale stap precies één knop en één herkenningspunt vereist, ging het ook 64 keer goed. De oorspronkelijke set kwam met die regel op 1.168 aanroepen, 19,78% minder dan zonder geheugen. Dit is een gericht tegenvoorbeeld voor de gesimuleerde planner. De frequentie zegt niets over het foutpercentage in willekeurige apps.

## Vergelijking met echte modelantwoorden

Dezelfde vier fictieve taken zijn per variant tweemaal aan Codex voorgelegd, met afwisselende volgorde. Een losse adapter bood maximaal twee gekozen routes aan met controle van de volgende menu's. De 14 oefentaken waren vooraf uitgevoerd. Geen van de testmenu's met vervolgstappen had meer dan twee knoppen.

| Uitkomst | Bestaande planner | Adapter met segmenten |
| --- | ---: | ---: |
| Voltooide taken met juist antwoord | 8/8 | 8/8 |
| Modelaanroepen | 20 | 18 |
| Lokale stappen | 8 | 10 |
| Mediane taakduur | 9,194 s | 7,814 s |
| Totale duur | 90,258 s | 98,983 s |

De twee uitgespaarde aanroepen zaten in de proef met een gewijzigde tussenbestemming. De totale tijd steeg ongeveer 9,7%, met een uitschieter van 27,151 s bij een vroeg zichtbaar antwoord. De kleine steekproef bewijst geen algemene tijdwinst. De extra controle op twee knoppen is na de modelmeting toegevoegd en offline getest.

```sh
git worktree add --detach ../route100 1e09387dda963e9f124f780293ea4ac806294c35
python ../route100/tools/benchmark_adaptive_routes.py
python tools/segment_fork.py --source ../route100
python tools/test_segment_trial.py --source ../route100
```

De volgende optionele proef gebruikt echt Codex-tegoed met fictieve schermgegevens.

```sh
python tools/segment_trial.py --source ../route100 --live
```
