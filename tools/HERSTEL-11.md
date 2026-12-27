# Schermherstel in Jarvis 11.0

De basis is [PR 12 op 0aa40ad](https://github.com/ithyme7/ai-knop/pull/12). De wijzigingen in deze branch beschermen de hersteltijd bij veel schermmeldingen. De routeproef uit PR 11 blijft apart.

## Waarom een pagina te vroeg verdween

Een app kan een nieuw scherm aankondigen terwijl er nog knoppen ontbreken. In de eerste versie van PR 12 kon elk nieuw bericht de volgende controle naar voren halen. Zo waren alle pogingen soms al gebruikt voordat het menu beschikbaar kwam.

Jarvis 11.0 houdt per wachttijd één vervroegde controle beschikbaar. Als een controle nog geen volledige pagina oplevert, blijft het oorspronkelijke tijdstip voor de volgende leespoging staan. Bij herhaalde meldingen wacht de app kort op rust, nooit langer dan de geplande wachttijd voor die controle. Een mislukte vervroegde lezing kan een extra scan kosten. Een onvolledige pagina blijft ongeschikt voor een actie of een eindantwoord.

Een nog niet uitgevoerde, exact passende menukeuze mag hoogstens twee keer opnieuw worden gecontroleerd. Dezelfde opdracht, hetzelfde venster, de knop en het akkoord moeten nog geldig zijn. Een al uitgevoerde tik wordt niet herhaald. De timing bij een leeg scherm zonder laadindicator volgt 10.9.

## Proef met een virtuele klok

De test voert de echte Java-controller uit met verzonnen schermen en een lokale vervanger voor Android en de modelverbinding. Per type zijn er 20 intervallen tussen schermmeldingen en 20 tijdstippen waarop het menu compleet wordt. Een geslaagde proef vereist dat de taak bij het verschijnen van het menu actief is en daarna precies één modelverzoek met het menu doet. Voor die tijd mag er geen modelverzoek zijn. Er mag geen klik en geen beeldopname zijn.

| Test met 400 varianten | 10.9 | PR 12 | 11.0 |
| --- | ---: | ---: | ---: |
| Onvolledige schermstructuur | 400 | 103 | 400 |
| Leeg venster | 400 | 279 | 400 |
| Laadindicator | 198 | 198 | 400 |
| Totaal | 998 | 580 | 1.200 |

Bij de laadindicator deden de eerste twee versies in 202 gevallen een verzoek voordat het menu verscheen. Voor de onvolledige structuur daalde de mediaan van 480 naar 75 ms en de P95 van 1.360 naar 760 ms tussen het verschijnen van de inhoud en de modelaanvraag. Bij het lege venster bleven beide tijden op 100 en 415 ms. Bij de laadindicator waren ze in 11.0 respectievelijk 95 en 630 ms. Tijden zijn in stappen van 5 ms gemeten, uitsluitend voor geslaagde gevallen. De lage tijden van een versie met veel uitval kunnen daardoor misleiden.

De test eindigt bij de aanvraag aan het model. Hij meet geen modelreactie, werkelijk netwerkverkeer, fysieke Android-tijden of voltooide gebruikersopdrachten. De 1.200 gesimuleerde taken in TestRecoveryJourney zijn een andere proef. De daling van 2.040 naar 1.560 modelverzoeken daar geldt alleen voor die simulatie.

## Zelf herhalen

Gebruik een vertrouwde checkout met Git-geschiedenis van PR 12 en de basisversie, een JDK en een lokale Android SDK. Het vergelijkingsscript leest beide vastgelegde commits uit Git. Het gebruikt dezelfde test en dezelfde virtuele klok voor de drie versies en schrijft alleen naar een tijdelijke map.

```sh
python3 tools/benchmark_redraws.py --android-jar /pad/naar/android.jar
python3 tools/check.py --android-jar /pad/naar/android.jar
python3 tools/check_offline.py
```

De tweede opdracht controleert onder meer een blijvend onvolledig venster, late callbacks, STOP, pauze, privacy, wegvallende toegang en een tijdelijke fout direct na een geaccepteerde tik. De release voert deze regressieproeven ook uit.
