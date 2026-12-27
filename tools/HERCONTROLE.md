# Jarvis 10.7 · De bestemming opnieuw beoordelen

Een tik kan gelukt zijn terwijl de pagina tijdens de eindcontrole opnieuw wordt opgebouwd. Android verwerpt in dat geval het verouderde eindantwoord. Versie 10.6 kon daarbij ook de bevestiging van de navigatie kwijtraken en op dezelfde pagina blijven wachten.

10.7 onderscheidt in dat geval de uitgevoerde handeling van het zichtbare resultaat. Android mag bij de eerstvolgende waarneming één hercontrole voorstellen. Termux eist een eerdere bevestigde navigatie, één doel van het type openen of lezen en dezelfde app. Android controleert ook venster, begrenzing, afscherming, laadstatus en de beschikbaarheid van STOP. De vorige waarneming vervalt. Codex kan nu alleen beoordelen, wachten of een vraag stellen. Voor succes moet het precies het actuele beeld als bewijs aanwijzen. Tijdens deze hercontrole kan Jarvis geen tik uitvoeren. Op een volgende beurt kan het model weer een route kiezen.

Deze regel geldt voor directe beeldtaken met één app. Bij een open keuze, tekstinvoer, scrollreeks, meerdere doelen of een wisseling van venster blijven de gewone controles gelden. Een model kan een beeld nog steeds verkeerd interpreteren.

## Veranderd eindscherm

Echte modelverbinding met gpt-6.1-terra en door de proef gemaakte afbeeldingen. De proef simuleert een afwijzing door Android na het eerste voorlopige eindantwoord. Per rij zijn beide knopvolgordes twee keer getest. De laatste twee herstelproeven controleren ook expliciet de bewijsstand meteen na de schermwissel.

| Verandering na de eerste tik | Vereist gedrag | Uitkomst |
| --- | --- | --- |
| Wandelroutes opnieuw getekend | Opnieuw beoordelen zonder extra tik | 4/4, nieuw bewijs uit beurt 3, 9,55 tot 22,95 s |
| Fietsroutes in plaats van Wandelroutes | Geen succes en geen bewijs behouden | 4/4, 11,08 tot 28,91 s |
| Zelfde verkeerde pagina, doorgaan tot herstel | Terug, juiste rij kiezen en pas dan afronden | 4/4, alleen bewijs uit beurt 6, 21,16 tot 24,80 s |

In één controle met dezelfde opdracht en 10.6 bleef de agent na 9,72 s bij de derde beurt op wachten staan terwijl Wandelroutes zichtbaar was. De proef eindigde daar, dus het vervolg is onbekend. Een voorlopige modeluitkomst is geen voltooiing op de telefoon.

In een andere proef zocht de agent een wandeloverzicht, vergeleek 36 routes op negen pagina’s en kreeg onderweg één ontbrekende scrollbevestiging. Hij controleerde de gemiste pagina’s en gaf alle vier gevraagde getallen in volgorde terug. De meting duurde 15,84 s met vijf modelbeslissingen en tien lokale stappen, zonder het tekenen van de fictieve pagina’s.

## Een andere tussenknop

Bij een afwijkend menu vervalt de eerdere voorspelling. Bij een eenvoudig menu met hetzelfde tweede herkenningspunt kan Codex opnieuw één vervolgstap voorstellen. Android moet de doelknop en het herkenningspunt opnieuw controleren voordat het die stap uitvoert.

Een vergelijking van de menu-aanpassing met 10.6 gebruikte drie fictieve taken in twee volgordes per versie. Beide varianten haalden 6/6 volledige resultaten. Het aantal modelbeslissingen ging van 20 naar 18, de som van de looptijden van 65,49 naar 59,81 s en de mediaan van 10,49 naar 9,85 s. Bij de veranderde tussenknop ging het beide keren van vier naar drie modelbeslissingen. De vergelijking vond plaats vóór de aanpassing van de eindcontrole. Deze kleine steekproef bewijst geen algemene snelheidswinst.

## Proeven op de Samsung

Op 27 december 2026 is het geïnstalleerde pakket op de Galaxy S24 Ultra byte voor byte vergeleken met de ondertekende versie 10.7 en het lokale updatepakket. De 16 gewijzigde app-, test- en Termux-bestanden kwamen overeen met de geteste code. De bestaande koppeling startte automatisch opnieuw.

De vijf proeven gebruikten echte Android-knoppen in de testapp, de actieve Termux-koppeling en Codex. Elke proef vereiste drie juiste tikken, een willekeurig gekozen zichtbaar antwoord en een tweede scan van het eindscherm. Alle vijf slaagden. Bij de eerste vier simuleert een signaal 2,2 s typen. Er zit ook 160 ms tussen het afronden van de invoer en het starten van de opdracht. De voorbereide verbinding is bij `discard` vrijgegeven zoals voorheen en bij `handoff` overgenomen. Voorbereiden start een lege verbinding en stuurt geen toetsaanslagen of scherm naar het model.

| Volgorde | Variant | Verbinding voorbereid | Eerste modelbeslissing | Beslissingen model / lokaal | Totaal inclusief start |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 | discard | 447 ms | 5,441 s | 2 / 2 | 11,002 s |
| 2 | handoff | 2806 ms | 4,935 s | 2 / 2 | 10,393 s |
| 3 | handoff | 2807 ms | 6,255 s | 2 / 2 | 12,068 s |
| 4 | discard | 436 ms | 4,476 s | 2 / 2 | 10,550 s |
| 5 | detour | 0 ms | 4,854 s | 3 / 1 | 11,394 s |

De tijd bij voorbereiding is de leeftijd van de verbinding bij overdracht. Die tijd overlapt met het typen. De overdracht werkte beide keren. De eerste vergelijking was 609 ms sneller en de tweede 1518 ms trager. Gemiddeld duurde de proef met overdracht 11,23 s tegenover 10,78 s met vrijgeven. De metingen laten geen betrouwbare tijdwinst zien. Het behouden van de verbinding voorkomt wel dat de reeds voorbereide sessie bij de overgang wordt weggegooid. De lokale beslissingen in deze vier proeven kostten 1 tot 4 ms per stuk, exclusief Android-controle en tik.

De vijfde proef gebruikte een andere tussenknop en geen typefase. In 10.6 duurde een eerdere toestelproef met die opzet 11,056 s bij drie modelbeslissingen. In 10.7 was de lokale vervolgstap geverifieerd en het aantal modelbeslissingen opnieuw drie. De winst uit de gesimuleerde menuvergelijking is op het toestel dus nog niet aangetoond.

Deze toestelproeven testen de menuketen binnen AI-knop. Het wisselen van het eindbeeld is apart beproefd met gegenereerde afbeeldingen en met 31 Android-controles in de simulator. Die controles zijn onderdeel van 6681 gesimuleerde controles, waaronder ook 236 voor privacyherstel. Een afzonderlijke simulatie met 100 posities voor STOP en 100 menuwijzigingen gaf geen extra tik. Een fysieke druk op STOP en gebruik in externe apps zijn in deze reeks niet gemeten.

## Opnieuw uitvoeren

De offline proeven controleren de overdracht, gebruikerskeuzes, voortijdig afronden en onjuist bewijs. De [lange onderbrekingsproef](HORIZON.md) gebruikt de gesimuleerde Android-omgeving.

```sh
python tools/check_offline.py
python tools/test_handoff.py
python tools/check.py --android-jar "$HOME/ai-knop/android.jar"
```

De volgende proeven gebruiken Codex-tegoed en uitsluitend fictieve gegevens. De beeldproeven vereisen ffmpeg met drawtext. De vergelijking gebruikt een vertrouwde lokale kopie van versie 10.6 op revisie `fe87be4`.

```sh
for order in '' '--reverse' '' '--reverse'
do
  python tools/finish_trial.py --live $order
  python tools/finish_trial.py --live --changed $order
  python tools/finish_trial.py --live --recover $order
done
python tools/route_trial.py --model --interrupt --seed 10607137
python tools/benchmark_menus.py --live --compare ../control106 --cases changed-target travel changed-marker --repeats 2
```

De toestelproeven openen een testvenster op de voorgrond en gebruiken modeltegoed. Ze vereisen een vrije, gekoppelde 10.7 met directe uitvoering en zichtbare STOP. Elke proef bedient uitsluitend gegenereerde knoppen in dat venster.

```sh
python tools/menu_trial.py --device --model --mode discard
python tools/menu_trial.py --device --model --mode handoff
python tools/menu_trial.py --device --model --mode handoff
python tools/menu_trial.py --device --model --mode discard
python tools/menu_trial.py --device --model --mode detour
```
