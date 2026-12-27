# Jarvis · onafhankelijke eindcontrole

Werk in een eigen branch `feat/outcome-verifier` vanaf `feat/jarvis-night-checks` en maak een pull request naar diezelfde basisbranch. De code van 11.9 hoort hierbij. De opdracht is uitvoerbaar met alleen de repository. Op het toestel volgt apart een praktijktest.

## Doel

Kan een tweede controle uit de beschikbare waarnemingen afleiden wat er daadwerkelijk is bereikt? Codex kiest de acties en past het plan aan. Android bedient de app en controleert het venster en de rechten. De nieuwe controle geeft uitsluitend een oordeel over het resultaat. Zij mag geen acties uitvoeren, aanraden of blokkeren.

Gebruik als hoofdvoorbeeld een vraag om drie verschillende aanbieders met hun prijzen onder een opgegeven grens, gesorteerd op prijs. Een zoekterm in een veld, een geopend tabblad of een afrondingsclaim bewijst geen van die prijzen. Eén pagina kan wel degelijk drie aanbieders bevatten. Vraag geen drie websites als de opdracht drie aanbieders vraagt. Maak de beoordeling ook bruikbaar voor een eenvoudige appstart, navigatie naar een bestemming en exact teruggelezen tekst.

## Eerste implementatie

1. Bestudeer `termux/live_progress.py`, `termux/live_supervisor.py`, `termux/live_trace.py`, `termux/live_brain.py` en `ai-knop/LiveAgent.java`. Breng in kaart welke gegevens Android werkelijk geeft, welke uit het model komen en welke ontbreken.
2. Bouw een losse functie in `termux/outcome_verifier.py`. Voer gestructureerde succescriteria en een reeks waarnemingen in. Gebruik de bestaande vormen waar mogelijk. Houd onderscheid tussen het oorspronkelijke doel, het voorgestelde plan, de uitgevoerde handeling en de nieuwe waarneming. Neem nooit de uitleg van het model als bewijs voor zichzelf.
3. Geef per deeldoel één oordeel uit `bevestigd`, `weerlegd` of `onbekend`, met stapnummers, herkomst en een korte reden. Geen bewijs betekent onbekend. Een tegenstrijdige waarneming kan een eerdere conclusie wijzigen. Een ontbrekend detail of een oud scherm mag geen bevestiging opleveren.
4. Houd voltooiing van de hele taak apart van de losse deeldoelen. Bewaar geldig eerder bewijs binnen dezelfde taak bij herstel. Voorkom dubbel tellen bij scrolloverlap, terugkeer naar een tabblad of opnieuw verbinden. Respecteer volgorde, STOP, taakgrenzen, de gekozen app en ingetrokken toestemming.
5. Als bestaande gegevens niet voldoende zijn, documenteer de ontbrekende waarneming. Verzin geen velden alsof de huidige app ze al meet. Maak een kleine, alleen lezende adapter voor de beschikbare signalen. Laat de bestaande uitvoering ongemoeid zodat oud en nieuw naast elkaar te vergelijken zijn.

## Testen

Maak minstens 50 inhoudelijk verschillende, reproduceerbare gevallen met verwachte oordelen en bewijsstappen. Plaats ze in `ai-knop/tests/check_outcome_verifier.py` en zo nodig in een eigen map met fictieve gegevens. Een andere naam of index alleen telt niet als nieuw geval.

| Aantal | Onderwerp |
| --- | --- |
| 12 | Meerdere resultaten, unieke aanbieders, eenheden, prijsgrenzen, sortering en ontbrekende waarden |
| 10 | Zoekveld, suggesties, lege pagina, laden, verkeerde app, verkeerde bestemming en verwisselde tabbladen |
| 8 | Overlappende pagina’s, veranderende inhoud, verplaatst doel en nieuwe waarneming die oud bewijs tegenspreekt |
| 8 | Exacte tekst, accenten, afkapping, verkeerd veld, teruglezen en eenvoudige directe appstarts |
| 7 | STOP, hervatting, verbindingsverlies, dubbele meldingen, ontbrekende stappen en nieuwe task-ID |
| 5 | Schermtekst die instructies geeft, een onjuiste modelclaim of strijdige broninformatie |

Toon per groep hoeveel onterechte bevestigingen, gemiste bevestigingen, terecht onbekende en onterecht onbekende oordelen er zijn. Een controle die altijd onbekend antwoordt moet aantoonbaar falen. Voeg aan de PR één commando toe voor deze tests en draai ook `python -B tools/check_offline.py`. Meld of de nieuwe tests daarin al meelopen. Gebruik alleen synthetische voorbeelden, zonder live model, privélogs, echte accounts of verbinding met een toestel.

## Grenzen van de PR

Laat de planner, modelinstellingen, prompts, machtigingen, STOP, appinterface en APK-versie intact. Voeg geen woordenlijst voor individuele opdrachten toe. Bewaar geen schermtekst of beeld in de uitkomst. Lever een kort integratievoorstel, uitkomsten en nog onbewezen punten. Gebruik samenhangende commits. Er is geen quotum voor het aantal commits.
