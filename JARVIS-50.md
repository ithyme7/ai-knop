# Jarvis 10.3 sneller laten navigeren

Werk in de openbare repository [ithyme7/ai-knop](https://github.com/ithyme7/ai-knop). Maak **50 kleine, inhoudelijke commits** op een eigen branch `feat/verified-lookahead`, vanaf `speed/jarvis-direct`. Open een pull request naar `speed/jarvis-direct`. Laat `main`, de andere branches en de installatie op het toestel ongemoeid. Houd de wijzigingen afzonderlijk toetsbaar en vermijd opvulcommits.

## Opdracht

Laat Codex tijdens zijn huidige beslissing **maximaal twee optionele vervolgstappen** voorstellen. Voer ze elk pas uit na verificatie van een nieuwe waarneming. Codex bepaalt het doel, de route en wanneer de taak af is.

Streef naar minstens **30% minder echte modelrondes** bij gelijk of beter taaksucces. De referentie is [10.3 op 84458ea](https://github.com/ithyme7/ai-knop/commit/84458ea32ab02ff9e259ef45bdc811668fc7408e) met de bestaande lokale versnelling ingeschakeld. Meet ook de totale tijd. Geef de werkelijke uitkomst, ook wanneer het doel buiten bereik blijft.

## Begin bij de meting

Eén proef met drie fictieve routes op 10.3 kostte tien modelrondes zonder lokale versnelling en zes met de versnelde variant van de [eerdere benchmark](https://github.com/ithyme7/ai-knop/blob/3f373afd2e5ac0cf61632880927a9c794a0f967e/tools/benchmark_live.py). De volledige besparing kwam uit één exacte route tussen apps. De twee overige taken vroegen elk nog drie rondes. Dit is een aanwijzing voor nieuwe proeven.

Let op de configuratie. De eerdere benchmark zet `instant` aan in de versnelde variant, maar geeft geen `ahead` door. Vergelijk twee gelijk ingestelde uitvoeringen op schermen die daadwerkelijk voor een voorspelling in aanmerking komen. Gebruik onder meer `ai-knop/tests/check_ahead.py` als referentie voor `task=True`, `instant=True` en `ahead=True` bij bediening zonder beeld. Laat in de meting zien hoeveel voorspellingen zijn aangeboden, benut en verworpen. Houd ongeschikte taken in de totale score.

## Verdeling van het werk

- **01–10** Meet waar modelrondes overbodig zijn. Leg vooraf een vaste mix van fictieve taken vast met onbekende routes, meerdere apps, laadschermen, lange lijsten, gewijzigde knoppen, zoekresultaten en herstel. Gebruik ook afzonderlijke moeilijkere controleproeven. Meet modelrondes, lokale acties, wachttijd en het uiteindelijke antwoord.
- **11–25** Breid de bestaande voorspelling van één stap uit naar maximaal twee optionele, geordende vervolgstappen. Codex bepaalt het doel en de route in dezelfde beslissing. De lokale uitvoering mag alleen door al gekozen, gewone navigatiemenu's gaan, lezen of één scherm verder scrollen. Hergebruik `live_ahead`, `live_scan` en bestaande uitvoeringscontroles. Geen extra modelaanroep om het voorstel te maken. Houd nieuwe logica zo veel mogelijk in een eigen module en tests.
- **26–35** Controleer vóór elke vervolgstap de taak, beurt, app, venster, gebruikerskeuzes, vorige bevestigde actie, verwachte schermkenmerken en unieke knop. Gebruik de actuele positie. Bij een afwijking vervalt de rest van het voorstel en krijgt het model de nieuwe observatie. Stop de reeks ook zodra relevante informatie zichtbaar is. Geen voorspelde wissel van app, coördinaten, typen, verzenden, toestemming, gegevenswijziging of eindbeslissing.
- **36–45** Test STOP vóór, tussen en na stappen, laat modelantwoord, verdwenen toestemming, herverbinding, ander venster, scherm uit, dubbel label, gewijzigd doel, onbetrouwbare instructies op het scherm, vastgelopen scroll en versprongen lijsten. Na STOP mag geen volgende actie starten. Controleer op onterechte successen en dubbele acties. Sla geen persoonlijke scherminhoud of opdrachten op.
- **46–50** Maak een herhaalbare vergelijking met dezelfde taken, modelinstellingen en succescriteria. Wissel de volgorde van beide varianten af. Rapporteer per taak succes, fouten, werkelijk voltooide modelrondes, totale duur, mediaan en p95 met aantallen. Houd mislukte taken zichtbaar en tel een ontbrekende modelverbinding nooit als snelheidswinst. Voeg een beknopt verslag en exacte testcommando's aan de PR toe.

## Samenwerken en verifiëren

Op een parallelle branch wordt gewerkt aan herstel, bewijs en gebruikerskeuzes. Houd de wijzigingen in gedeelde bestanden klein. Gebruik een eigen module waar dat de integratie makkelijker maakt. Breid de bestaande controles in `termux/live_ahead.py` uit en respecteer de grenzen van `termux/live_scan.py` en `termux/live_brain.py`.

Voer `python3 tools/check_offline.py` en de nieuwe proeven uit. Gebruik alleen synthetische schermen en opgaven. Als er geen werkende Codex-runtime of Android-toestel beschikbaar is, lever dan een herhaalbaar commando voor Termux mee en benoem welke metingen openstaan. Houd simulaties, echte modelrondes en metingen op een toestel gescheiden. Lever bij de PR de commit van de referentieversie, het testschema, de exacte commando's, de meetresultaten en de resterende fouten.
