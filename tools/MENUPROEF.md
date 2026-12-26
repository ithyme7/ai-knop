# Menuproef van AI-knop 10.6

## Wat is er getest?

In elke proef kiest Codex de volgende stap op basis van één scherm. Bij een geschikt tussenmenu kan het ook een route van hoogstens twee extra stappen voorstellen. Iedere stap moet op een nieuw scherm een unieke knop én een ander herkenningspunt hebben. Een voorstel kan geen resultaat bewijzen. Bij een afwijking krijgt Codex de huidige waarneming terug en vervalt de rest van de reeks. Dezelfde modelverbinding vraagt dan geen nieuwe reeks meer.

De vergelijking gebruikt 10.3 met de lokale versnellingen van `6cfe5b8` en de kandidaat van `556c176`. Beide kregen dezelfde fictieve schermen in dezelfde volgorde, met verwisselde knopposities in de tweede ronde. De eerste versie per paar wisselde ook. Elke taak kreeg een nieuwe sessie met gpt-6.1-terra. De beoordelaar keurde alleen de juiste route én het exacte antwoord op het laatste scherm goed. De toekomstige schermen en de antwoordsleutel waren afgeschermd voor het model.

## Echte modelbeslissingen bij gesimuleerde schermen

Metingen op 27 december 2026. Per cel staan de twee afzonderlijke proeven. De tijden omvatten de modelverbinding en lokale afhandeling. Android tekende bij deze vergelijking geen schermen.

| Opdracht | Beslissingen 10.3 | Beslissingen 10.4 | Tijden 10.3 in s | Tijden 10.4 in s |
| --- | --- | --- | --- | --- |
| Boeken | 3 / 3 | 2 / 2 | 26,69 / 9,54 | 13,40 / 6,71 |
| Reiskaart | 3 / 3 | 3 / 3 | 12,86 / 8,63 | 24,63 / 8,81 |
| Ondersteuning | 4 / 3 | 3 / 2 | 14,73 / 9,86 | 12,97 / 6,88 |
| Andere tussenknop | 3 / 3 | 4 / 4 | 9,68 / 9,02 | 20,69 / 12,49 |
| Ander herkenningspunt | 3 / 3 | 3 / 3 | 12,61 / 10,11 | 11,08 / 10,29 |
| Antwoord al zichtbaar | 2 / 2 | 2 / 2 | 6,49 / 6,89 | 8,80 / 7,64 |
| Andere knopnaam | 2 / 2 | 2 / 2 | 7,35 / 6,44 | 6,22 / 7,66 |

De boekenproef gebruikte Menu → Bibliotheek → Collecties en vroeg welke rubriek zichtbaar was. Het antwoord was Taal. Bij ondersteuning liep het pad via Meer opties → Help → Informatie en was het antwoord Versie. De variant met een andere tussenknop verving Bibliotheek door Overzicht. De variant met een ander herkenningspunt verving Help door Info. Geen van deze namen is een beslisregel voor de opdracht. De boekenproef is ook tijdens het ontwikkelen gebruikt.

| Maatstaf | 10.3 | 10.4 |
| --- | ---: | ---: |
| Volledig geslaagd | 14/14 | 14/14 |
| Voltooide modelbeslissingen | 39 | 37 |
| Lokale stappen | 9 | 11 |
| Totale tijd | 150,902 s | 158,264 s |
| In afwachting van het model | 149,621 s | 156,807 s |
| Mediaan per taak | 9,61 s | 9,55 s |
| P95 per taak, afgerond naar de volgende rang | 26,69 s | 24,63 s |

De kandidaat vroeg 5,1% minder modelbeslissingen en gebruikte in totaal 4,9% meer tijd. Er is geen algemene snelheidswinst aangetoond. Van de twaalf aangeboden kansen gaf Codex twaalf voorstellen. Negen stappen doorstonden de lokale controle en negen reeksen werden geheel of gedeeltelijk verworpen. Eén reeks kan in beide tellingen terugkomen. Bij veertien metingen per versie is P95 het maximum. Wachttijden varieerden sterk en tijdens een deel van de metingen liepen ook bouwtests.

De eerste variant `f8dc309` werd afzonderlijk vergeleken met dezelfde referentie. Beide haalden 14/14. Het aantal modelbeslissingen ging van 40 naar 38, de totale tijd van 144,50 naar 145,02 seconden. Daarna is de terugval bij een afwijking aangepast en krijgen ongeschikte taken bij de start geen extra modelvelden.

## Op een Samsung Galaxy S24 Ultra

De fysieke proef gebruikt een eigen voorgrondvenster met telkens een opnieuw gekozen eindlabel. Het model krijgt geen antwoordsleutel. De knoppen veranderen van plaats. Beide configuraties draaien op dezelfde APK van 10.6. De controle gebruikt het bestaande protocol voor één vervolgstap. Het gaat om één meting per variant.

| Oefenvenster | Tikken | Lokale stappen | Daarvan met dubbel herkenningspunt | Modelbeslissingen | Beslissingstijd incl. koppeling | Totaal | Eindantwoord |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Stabiel | 3 | 2 | 2 | 2 | 7,36 s | 8,37 s | juist |
| Controle op dezelfde route | 3 | 1 | 0 | 3 | 9,12 s | 10,13 s | juist |
| Overzicht in plaats van Bibliotheek | 3 | 1 | 0 | 3 | 10,08 s | 11,06 s | juist |

De drie proeven slaagden. Bij de stabiele route scheelde het één modelbeslissing en 1,76 s in dit paar. De cijfers zeggen weinig over wisselende netwerklatentie of andere apps. Er was geen fysieke STOP-proef in deze serie. De twee eerdere pogingen op 10.4 stopten vóór de eerste tik bij herkenning van de oefenknoppen. Twee pogingen op 10.5 bereikten drie tikken maar het testvenster versprong bij de eindcontrole. In 10.6 hebben de knoppen en het antwoord dezelfde vaste rijhoogten en tussenruimte.

## Wat het toestel over menu’s onthoudt

Het tijdelijke plan van Codex vervalt na de taak. Het bestaande routegeheugen in `MenuMemory.java` en `MenuStore.java` kan apart één ontbrekende tussenstap vóór een expliciet gevraagde bestemming terugvinden. Het kent alleen drie menunamen en twintig standaardbestemmingen. Er is geen achtergrondverkenning van apps.

De herkomst van een aanwijzing is de combinatie van het Android-app-ID, de verzameling herkende navigatieknoppen en de bestemming. De volgorde en posities tellen daarin niet mee. De app bewaart een verkorte hash van die combinatie met een menunummer en tijdstip in privéopslag. Het geheugen bevat geen afbeeldingen, opdrachtteksten of coördinaten. Het werkt alleen onder de ingestelde directe bediening met alle apps en routegeheugen aan. De app slaat alleen na een geslaagde taak bruikbare overgangen op. Een ingang moet nog steeds uniek aanwezig zijn en de bestemming mag nog niet in beeld staan. Vóór de tik wordt de aanwijzing opnieuw gecontroleerd.

Het geheugen bevat hoogstens 64 aanwijzingen. Na zeven dagen zijn ze ongeldig. Opruimen gebeurt bij raadplegen of opslaan. Met `routes wissen` verwijder je de aanwijzingen. `routes uit` schakelt dit uit en wist het geheugen. `routes aan` schakelt het weer in.

De Android-controller leerde in een simulatie dat Collecties via Menu te bereiken was. In alle 120 volgordes van vijf knoppen vond hij daarna de juiste ingang zonder modelbeslissing. Bij vervanging van Verkennen door Kaart in dezelfde 120 volgordes vroeg hij telkens om een nieuwe modelbeslissing zonder lokale tik. De knoppen en modelverbinding waren gesimuleerd. De proef controleert de keuze voor hergebruik en meet geen snelheid op echte apps.

## Herhalen

Voor de offline controles zijn geen modelverbinding en geen telefoon nodig. De vergelijking met `--live` gebruikt modeltegoed voor fictieve schermen. Kies een vertrouwde lokale kopie van 10.3.

```sh
python tools/test_menus.py
python tools/check_offline.py
git worktree add --detach ../controle-103 6cfe5b8
python tools/benchmark_menus.py --live --compare ../controle-103 --repeats 2
```

De extra controles gebruiken dezelfde Android-bouwomgeving als [de lange-routeproef](HORIZON.md). Voer ze uit vanuit de projectmap met de SDK-bibliotheek in `ai-knop/android.jar`.

```sh
(
  cd ai-knop
  mkdir -p classes
  javac --release 8 -encoding UTF-8 -cp android.jar -d classes *.java
  python tests/check_live_runner.py --permutations
  python tests/check_live_runner.py --interruptions
)
```

De afzonderlijke toestelproef op 10.6 opent een eigen Android-dialoog met drie oefenknoppen en een willekeurig gekozen eindantwoord. Hiervoor moeten de koppeling, directe bediening en STOP beschikbaar zijn. Codex ontvangt alleen de oefenopdracht, gangbare menunamen en het zichtbare eindlabel. Het testvenster gebruikt de gewone schermlezer, modelverbinding en knopcontroles met een eigen beperkte uitvoerder. De controlemodus laat de nieuwe functie weg op dezelfde APK. De meting omvat het openen van de dialoog en de controle na de laatste stap.

```sh
python tools/menu_trial.py --device --model --mode control
python tools/menu_trial.py --device --model --mode stable
python tools/menu_trial.py --device --model --mode detour
```
