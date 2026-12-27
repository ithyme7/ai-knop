# Android-proeven met een tweede controle

De proeven gebruiken de geïnstalleerde AI-knop, de gekoppelde Termux-sessie en het model. Ze werken met nieuwe, willekeurige gegevens in eigen Android-onderdelen buiten het zichtbare scherm. De app start geen andere app en heeft voor deze proeven geen toegang tot het toetsenbord, het klembord of een ander venster nodig.

## Een proef starten

Gebruik bij voorkeur AI-knop 11.8 met de bijbehorende Termux-code. Zorg dat de koppeling vrij is en het lokale testlog aan staat. Voer in de projectmap één opdracht uit. De opties `--device --model` starten een echte modelaanvraag met de gegenereerde gegevens. Dit kan modelgebruik kosten.

| Opdracht | Wat telt als succes |
| --- | --- |
| `python -B tools/widget_trial.py --device --model` | Android-knoppen doorlopen de gekozen route, eventueel met een omweg. Het model geeft het woord op het eindscherm terug. |
| `python -B tools/reading_trial.py --device --model` | Een ScrollView doorloopt alle pagina’s. De positie en de gerenderde pixels kloppen. ID, waarde en aantal voldoen aan de opgave. |
| `python -B tools/draft_trial.py --device --model` | De juiste rij wordt gekozen. Android voert de tekst in een leeg EditText-veld in en leest die twee keer exact terug. Ook accenten, spaties en scheidingstekens tellen mee. |

De opgave wordt op het toestel gemaakt. De berekende oplossing gaat niet naar het model. De scripts toetsen de terugmeldingen zelf aan de gegenereerde opgave. Een succesmelding zonder passend eindresultaat telt niet. De tekstproef vergelijkt de lengte en controlesom van de ingevoerde tekst. Alleen eigen proefgegevens komen in de uitvoer. Een onderbreking is geen toestemming om door te gaan.

## Cijfers interpreteren

* `elapsed_ms` meet de tijd in de Android-proef, inclusief modelrondes. Het openen van de test vanuit Termux valt erbuiten.
* `model` telt ook een eventueel eindantwoord. `local` telt beslissingen die de telefoon zelf kon uitvoeren binnen het plan. Beide kunnen wachtrondes bevatten.
* `wait_ms` is de opgetelde wachttijd bij modelbeslissingen, inclusief vervoer en lokale verwerking. Die tijd alleen vertelt je niet hoeveel tijd het taalmodel aan de berekening besteedde.
* `input_us` meet alleen de Android-aanroep om tekst te zetten, in microseconden. Het is geen meting van aanslagen op het toetsenbord.
* `screen` vermeldt de schermstatus bij aanvang. Ook met een ontgrendeld toestel blijven deze proeven los van het zichtbare scherm.

Gebruik `ai logs 1` voor het laatste verloop en `ai logs analyse` voor de verdeling over recente taken. Bij onvolledige tijdregistratie wordt die taak buiten de berekening van de mediaan en P95 gehouden. Zodra gewone taken in de recente geschiedenis voorkomen, behandelt het overzicht die apart van oefeningen.

## Wat deze proeven openlaten

Een geslaagde proef bewijst niets over de zichtbaarheid van knoppen in een externe app, wisselingen van echte vensters, laden via internet of de invoermethode van een ander toetsenbord. Test die toepassingen afzonderlijk met een bereikbaar STOP, een ontgrendeld toestel en onschadelijke inhoud.

De lokale cijferlezer heeft `libturbojpeg` nodig. Hij vergelijkt complete banden en uitgelijnde kolommen met vormen van cijfers, alleen in reeds gedeelde beelden. Bij twijfel blijft de gewone visuele route beschikbaar. De cijferlezing geeft geen bevoegdheid om te tikken of te schrijven.

## Offline regressietests

Met `python -B tools/check.py` test je onder meer de controleprogramma’s met geldige en beschadigde terugmeldingen. Met `python -B tools/check_offline.py` test je de Termux-logica. Beide gebruiken nagebootste gegevens. De suites overlappen gedeeltelijk en leveren geen meting van de snelheid van een echt model.
