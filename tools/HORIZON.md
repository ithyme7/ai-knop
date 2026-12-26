# Hoe ver kan Codex vooruit plannen?

Eerste proef van 26 december 2026 op basis van 6cfe5b8 en de oorspronkelijke kandidaat uit PR 7 met aanvullende controles. Deze proef ging vooraf aan de aangepaste modelinstructies in 10.4. De [metingen van 10.4](MENUPROEF.md) staan apart.

## Alle fictieve schermen vooraf bekend

Codex kreeg in één verzoek honderd regels en drie mogelijke namen per regel. Elke uitvoer moest precies even lang zijn als het antwoordmodel en op elke positie kloppen. Vijf verschillende routes per proef met seeds 727 t/m 731. Het model was gpt-6.1-terra met redeneerinstelling low.

| Taak per regel | Volledig correcte plannen | Seconden per verzoek in volgorde van seed | Mediaan |
| --- | --- | --- | --- |
| Kies de kortste tijd | 5/5 | 9,47 / 8,60 / 10,78 / 8,83 / 9,02 | 9,02 s |
| Volg vanaf Atlas de uitgang van de vorige bestemming | 5/5 | 14,86 / 14,43 / 13,17 / 12,67 / 12,49 | 13,17 s |

Dit meet plannen inclusief de modelverbinding. De plannen werden nooit uitgevoerd. Er is geen informatie over onverwachte apps, laadtijden of de betrouwbaarheid van honderd toekomstige tikken op een echt toestel. De vijf routes per taak vormen een kleine steekproef.

## Onbekende schermen één voor één

De proef in benchmark_menu_probe.py toont Codex pas na elke keuze het volgende fictieve menu. Het model vond in twee proeven de zichtbare rubriek Taal. Eén proef draaide op de oorspronkelijke kandidaat, één op de aangepaste versie. Beide vroegen drie modelbeslissingen en gebruikten één lokale stap via na_openen. Beide keren kwam er geen voorstel via vooruit. De aangepaste versie kwam uit op 13,02 seconden. In een eerdere vergelijking van de oorspronkelijke kandidaat met 10.3 op unknown-library voldeden beide modellen niet aan de eindcontrole. Op het laatste scherm stond de verwachte tekst alleen op een knop. In die eerste meting is geen snelheidswinst van twee stappen vooruit aangetoond.

## Lokale controle en onderbreking

De Android-controller draaide met gesimuleerde schermen, klok en modeltransport. Voor elk van honderd posities werd het verwachte menu vervangen. In 100/100 gevallen vroeg de controller een nieuwe beslissing zonder door te tikken. Daadwerkelijk herstel door het model werd hiermee niet gemeten. In 100/100 STOP-proeven op diezelfde posities volgde geen extra tik. Deze proeven gebruiken vooraf opgegeven routes. Ze staan los van de gegenereerde plannen.

De lokale variant controleert ook vlak voor een voorspelde actie of direct uitvoeren nog aanstaat en het extra herkenningspunt van het scherm nog klopt. Een openstaande gebruikerskeuze blokkeert een voorspelling.

## Herhalen vanuit de projectmap

Offline met de bouwomgeving van AI-knop en android.jar in ai-knop/

```sh
python tools/test_benchmark_horizon.py
(
  cd ai-knop
  mkdir -p classes
  javac --release 8 -encoding UTF-8 -cp android.jar -d classes *.java
  python tests/check_live_runner.py --interruptions
)
```

De volgende optionele opdrachten gebruiken modeltegoed en verzenden fictieve gegevens. Er is geen verbinding met een echte app. De instructies van de menuproef hangen af van de gekozen revisie.

```sh
for seed in 727 728 729 730 731
do
  python tools/benchmark_horizon.py --live --seed "$seed" --modes choose path
done
python tools/benchmark_menu_probe.py --live
```
