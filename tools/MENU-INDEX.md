# Proef met twee eerder gevolgde menuroutes

[Volgende opdracht voor de ontwikkelaar](OPDRACHT-ROUTES.md) · [Toestelmetingen op 10.6](MENUPROEF.md)

Deze branch voegt alleen ontwikkelgereedschap toe. De actieve Android-app en Termux-koppeling blijven op 10.6. Het experiment leest geen telefoonscherm.

## Wat de planner krijgt

Bij elke taak in de experimentele groep krijgt een nieuwe SQLite-database vooraf dezelfde twee gesimuleerde routes voor de fictieve app Atlas. Menu leidt via Bibliotheek of via Overzicht naar Collecties. Bij elke tussenstap is ook Help aanwezig. Het model krijgt alleen voor de actuele herkende menuvorm een korte samenvatting. Die noemt de eerste knop, de twee mogelijke tussenknoppen en de bestemming. De test geeft geen toekomstig scherm of eindantwoord aan het model. **De twee routes naar Collecties zijn bij aanvang bekend.** De proef meet hergebruik. Zelf leren vanaf nul moet nog worden getest.

De lokale sleutel gebruikt een simulatienummer voor de app en een verzameling vaste navigatieknoppen. Omwisseling van twee knoppen verandert die sleutel niet. Een onbekende of dubbele knop maakt de toestand ongeschikt. Alleen twee verschillende routes naar dezelfde bestemming met een gedeeld herkenningspunt kunnen samen worden aangeboden. Per toestand worden hoogstens acht uitgaande verbindingen verwerkt. Bij meer vervalt die toestand. Het aanbod is beperkt tot twee routecodes en 384 UTF-8-bytes voor de samenvatting.

Codex moet een code selecteren en de eerste knop zelf kiezen. Daarna controleert de proef bij elk nieuw scherm onder meer de vorige actie, de exacte verzameling navigatieknoppen, het venster, de bestemming en een ander herkenningspunt. Een alternatief vervalt zodra de route is gekozen. De gewone controles in `live_verified.Chain` gelden ook hier. Het model beoordeelt het eindscherm. De meetcode controleert de acties en het antwoord met een eigen antwoordsleutel.

## Gepaarde meting van 27 december 2026

Echte modelrondes met gpt-6.1-terra, gesimuleerde schermen, zeven opdrachten tweemaal per variant. Per paar wisselt welke variant het eerst aan de beurt is. De tweede uitvoering wisselt de knopvolgorde. De controle gebruikt dezelfde Termux-code als `fe87be4` zonder de index. Onderstaande tijden omvatten de modelwachttijd. Elke cel bevat de resultaten van twee runs.

| Geval | Beslissingen controle | Met index | Controle in s | Met index in s |
| --- | --- | --- | --- | --- |
| Omweg via Overzicht | 4 / 3 | 2 / 2 | 11,890 / 10,543 | 6,737 / 7,715 |
| Boeken via Bibliotheek | 2 / 2 | 2 / 2 | 8,027 / 7,061 | 6,547 / 6,453 |
| Ander herkenningspunt | 3 / 3 | 3 / 3 | 9,416 / 9,111 | 9,676 / 9,427 |
| Antwoord meteen in beeld | 2 / 2 | 2 / 2 | 6,538 / 7,128 | 6,446 / 6,436 |
| Ander doel vanaf hetzelfde menu | 3 / 3 | 3 / 3 | 8,794 / 8,760 | 10,483 / 8,864 |
| Ondersteuning | 3 / 2 | 2 / 2 | 9,964 / 7,315 | 7,165 / 6,729 |
| Onbekende knopnaam | 2 / 2 | 2 / 2 | 6,295 / 6,098 | 6,549 / 6,167 |

Beide varianten haalden 14/14 juiste routes en eindantwoorden. Het aantal modelbeslissingen ging van 36 naar 32. De totale tijd ging van 116,940 naar 105,394 seconden en de mediaan van 8,393 naar 6,733 seconden. Drie van de vier bespaarde beslissingen kwamen uit de vooraf bekende omweg. Bij Ondersteuning kon geen route worden aangeboden. Het resterende verschil laat zien dat het model ook zonder die informatie kan variëren. De twee reiskaartproeven met hetzelfde startmenu duurden met de index langer. Deze kleine steekproef bewijst geen algemene versnelling.

De vergelijking telt aanroepen in `Measured.structured` en goedgekeurde lokale stappen bij het antwoord van de controller. Na de meting zijn de diagnostische tellers voor expliciete routecodes toegevoegd, de selectie bij ontbrekende velden aangescherpt en de tests uitgebreid. De tabel gebruikt de oorspronkelijke aanroepen en kloktijden.

## Schaal en beperkingen

Bij 5 en 100.005 synthetische overgangen bleef de routesamenvatting 58 bytes. In een lokale herhaling op de Samsung duurden opzoeken en samenvatten bij 100.005 overgangen 44,7 µs op de mediaan en 48,9 µs bij p95 over 1.000 herhaalde lezingen van dezelfde sleutel. De database besloeg 5.312.512 bytes. Deze meting betreft een warme cache met 100.000 ongerelateerde extra rijen. Instructies, schema, model, schermverwerking en uitvoering zijn uitgesloten.

Een simulatienummer biedt geen betrouwbare koppeling met een Android-app of profiel. De simulator levert zelf het succeskenmerk voor de twee voorbeeldroutes. Productiegebruik vereist onafhankelijke bevestiging van bron, overgang en eindresultaat. Bewaar geen routes aan de hand van alleen een zichtbare appnaam.

## Herhalen

De eerste drie tests werken offline. De laatste opdracht gebruikt modeltegoed voor 28 proefuitvoeringen in aparte processen. Gebruik een vertrouwde lokale kopie van de controleversie.

```sh
python tools/test_menu_index.py
python tools/test_menu_index.py --scale
python tools/test_menus.py
git worktree add --detach ../controle-106 fe87be4
python tools/benchmark_menus.py --live --indexed --compare ../controle-106 --cases changed-target books changed-marker early travel support other --repeats 2
```
