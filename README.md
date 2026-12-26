# AI-knop

AI-knop is een Android-assistent voor tekst- en spraakopdrachten. De balk boven het toetsenbord start een taak en houdt **STOP** bereikbaar. De Android-app observeert de gekozen app en controleert elke actie. In Termux voert Python bekende stappen lokaal uit en schakelt het Codex in wanneer interpretatie nodig is.

[Bediening op de telefoon](ai-knop/README.md) · [Werken met meerdere modellen](CONTRIBUTING.md) · [Tests en proefbuild](tools/check.py)

## Langere taken in 10.0

Bij drie opeenvolgende voorstellen die waarschijnlijk een bevestiging vragen zonder extra deelbewijs, geeft de planner de open doelen opnieuw mee. De telefoon beslist bij elke stap of een bevestiging nodig is. Het uitgebreide testlog heeft ruimte voor 2.048 gebeurtenissen per taak. Bij ontbrekende stappen rapporteert `ai snelheid` hoeveel modelkeuzes er in totaal waren en voor hoeveel daarvan afzonderlijke tijden beschikbaar zijn.

## Schermcontrole in 9.9

AI-knop houdt bij drukke lijsten ruimte vrij voor de letterlijke titel uit je opdracht. Een ongeldige modelstap mag hoogstens twee keer opnieuw worden beoordeeld na een nieuwe waarneming. De [handleiding voor het testlog](ai-knop/README.md#scherm-en-testlog) beschrijft de lokale meetgegevens en de bediening.

De offline proeven controleren 100 afgewezen voorstellen met wisselende knopnummers. Met `--android-jar` komt daar een proef bij met 120 laat gevonden titels in gesimuleerde Android-lijsten en WebViews. Een geslaagde proef zegt alleen iets over de geteste schermen.

## Snel beginnen

Gebruik een recente Python 3 op Linux of in Termux. De ontwikkeltest gebruikt een tijdelijke map met een eigen HOME en synthetische gegevens. Je hebt hiervoor geen telefoonverbinding, sleutel of modelaccount nodig.

```sh
python3 tools/check.py
```

Voor een snelheidsmeting van de lokale beslissingen voeg je `--benchmark` toe. De proef speelt één route honderd keer af door drie gesimuleerde apps. De knoppen wisselen van plek en er verschijnen ook knoppen voor latere stappen. Het script controleert elke stap en elke eindmelding. In het JSON-resultaat staan de mediaan en P95 in milliseconden per beslissing en voor de som van de beslissingen per route. De tijd omvat de lokale overdracht en het meetlog. De proef bevat geen Android-laadtijd of modelaanvragen.

```sh
python3 tools/check.py --benchmark
```

De Java-proeven gebruiken ook een JDK en een lokaal Android-platformbestand. De tests compileren de Android-code en simuleren onder meer de bediening, verversende schermen en een taak door drie apps.

```sh
python3 tools/check.py --android-jar "$ANDROID_HOME/platforms/android-35/android.jar"
```

Voor een losse proef-APK zet je ook de Android-buildtools `d8`, `aapt`, `zipalign`, `apksigner`, de JDK-tool `keytool` en het commando `python` op je PATH. Geef bij `--apk` een nieuwe bestandsnaam op.

```sh
python3 tools/check.py --android-jar /pad/naar/android.jar --apk demo.apk
```

De testsleutel bestaat alleen tijdens deze build. Een test-APK met zo'n handtekening kan de bestaande installatie niet bijwerken. Test op een apart apparaat of in een emulator. De Git-kopie bevat geen ondertekenmateriaal, APK, SDK, accounts of persoonlijke taaklogs.

## Waar moet ik zijn?

| Onderdeel | Belangrijkste bestanden |
| --- | --- |
| Balk, invoer en stoppen | [LivePanel](ai-knop/LivePanel.java), [Controls](ai-knop/Controls.java), [StopGate](ai-knop/StopGate.java) |
| Android-uitvoering | [LiveAgent](ai-knop/LiveAgent.java), [LiveScreen](ai-knop/LiveScreen.java), [Live](ai-knop/Live.java) |
| Scrollen en lange pagina’s | [ScrollPath](ai-knop/ScrollPath.java), [PageSeek](ai-knop/PageSeek.java), [live_pages](termux/live_pages.py), [live_scan](termux/live_scan.py) |
| Planning, herstel en eindcontrole | [live_brain](termux/live_brain.py), [live_supervisor](termux/live_supervisor.py), [live_objectives](termux/live_objectives.py) |
| Lokaal protocol en meetgegevens | [ModelLink](ai-knop/ModelLink.java), [model_link](termux/model_link.py), [live_trace](termux/live_trace.py) |
| Testomgeving | [Tests](ai-knop/tests), [Tijdelijke Termux-indeling](tools/check.py) |

Versie 9.4 controleert ook na zoeken en openen of de assistent verder kan lezen. [De herstelproef](ai-knop/tests/check_scan_after.py) simuleert gemiste schermdelen, een verbroken verbinding en STOP. De resultaten van offline tests gelden voor de gesimuleerde schermen. De snelheid van externe apps, echte modelaanvragen en websites moet afzonderlijk worden gemeten.

## Jarvis vanaf 9.6

Een opdracht vanuit de balk of de geopende spraakbediening kan desgewenst beginnen met ‘Jarvis, ’. Dezelfde opdracht loopt door de lokale navigatie en vervolgens, als interpretatie nodig is, door Codex. Elke stap gebruikt het actuele scherm en de gekozen apps. Een tik, een zichtbare stopknop in de opdracht en een geopende pagina hebben elk hun eigen controle.

Met `python3 tools/check_offline.py` draai je de uitgebreidere Python-tests. [Navigatie met eindcontrole](ai-knop/tests/check_jarvis.py) varieert de positie van het eindpunt. [De proef met meerdere apps](ai-knop/tests/check_visual_itinerary.py) controleert wisselingen van app, laden, STOP en het wegvallen van de snelle route. De nieuwe tests werken met fictieve schermen en vragen geen toegang tot je telefoon.

## Optionele proef met Codex

Met [de routeproef](tools/route_trial.py) kan een andere ontwikkelaar dezelfde opdracht met een echte modelverbinding herhalen. Hiervoor heb je een aangemelde Codex CLI, `ffmpeg` met `drawtext` en een van de ondersteunde lettertypen nodig. De proef gebruikt je eigen modelquotum. Hij verstuurt alleen de proefopdracht, gegenereerde appbeelden en bedieningsopties naar het model. Er is geen telefoon nodig.

```sh
python3 tools/route_trial.py --model --seed 981227
python3 tools/route_trial.py --model --seed 981227 --separate
python3 tools/route_trial.py --model --seed 981227 --interrupt
```

De assistent zoekt in een fictieve app, opent een resultaat en vergelijkt 36 routes. Een afzonderlijke controle verwacht vier juiste getallen en alle elf schermen. Met `--interrupt` valt de bevestiging van een beweging weg. De proef slaagt alleen als de onderbreking echt plaatsvond én de ontbrekende delen alsnog aan het model zijn getoond. De optie `--separate` laat het Android-signaal voor één verticale lijst weg. Het model krijgt dan elk scherm apart. Een gelijke `--seed` geeft dezelfde routes en dezelfde verwachte waarden. Vergelijk ook welke beelden het model werkelijk heeft gezien en of alle antwoorden kloppen. De gemeten tijd begint na het genereren van de afbeeldingen en omvat de modelverbinding en de beslissingen. De snelheid van Android zelf meet je hiermee niet.

## Leesproef op een gekoppelde telefoon

In Termux met AI-knop 9.6 of hoger en een actieve Codex-koppeling kun je een eigen Android-venster met 24 fictieve zalen laten openen. De proef begint op het derde schermdeel. De assistent moet de voordeligste zaal voor minstens zes personen vinden en ook de eerste en laatste naam controleren. Houd het scherm vrij. Met STOP breek je de proef af.

```sh
python tools/table_trial.py --device --model
```

Het model krijgt alleen de gegenereerde tabel. De test vraagt Android voor dit venster de openingsanimatie over te slaan. De controle vereist zeven bevestigde scrolls, alle zes schermdelen, één modelronde en de juiste vier waarden. Het resultaat toont de tijd in milliseconden vanaf de eerste lezing tot en met de eindcontrole. Het numerieke meetbestand blijft in `~/AI-werk/proeven`. Zonder beide opties wordt er geen toestelproef gestart.

Vanaf 9.8 kan dezelfde proef ook een horizontale rij boven de tabel zetten. Android controleert eerst met de normale schermuitlezing dat precies één verticale lijst beschikbaar is. Daarna moeten alle zeven bewegingen binnen die tabel blijven. Een verschuiving van de horizontale rij laat de proef mislukken.

```sh
python tools/table_trial.py --device --model --mixed
```

## Uitvoeren op een toestel

Het ontwikkelscript maakt de indeling voor de bestaande Termux-runtime tijdelijk aan. Op het toestel staan de Android-bronnen in `~/ai-knop`, de Python-modules en `tmux.conf` in `~/.local/share/ai`, de zes `ai`-commando's in `~/.local/bin` en `termux-file-editor` in `~/bin`. Voor een werkende modelverbinding gebruikt deze installatie daarnaast de lokale Codex CLI en tmux. De gedetailleerde handleiding veronderstelt die indeling.

Een commit of pull request verandert de geïnstalleerde app niet. Het bestaande `release.py` is bestemd voor de lokale installatie met de bijbehorende ondertekening en controles. Gebruik bij ontwikkeling de tijdelijke proefbuild hierboven.

### Taakgebonden schermoriëntatie

Tijdens bedienen houdt de agent maximaal 48 geobserveerde schermstructuren en 64 bevestigde routeovergangen per taak bij. De modelinvoer onderscheidt bezochte, mislukte en onbekende ingangen, dubbelzinnige knoplabels, zoekvelden, inhoudsrijen en ontbrekende bronapps. Een bekende route is uitsluitend een advies voor de **huidige** knopindex: nooit een opgeslagen tik, toestemming of bewijs dat een volgende stap zal werken. Zoekopdrachten en bevestigingsacties worden niet als herbruikbare routes geleerd. Bij verlies van beeldcontext wordt beeldafhankelijk geheugen verwijderd.

Controleer met `python3 tools/check.py` of `python3 tools/check_offline.py`. De extra interactietests simuleren schermen en Android-ontvangstbevestigingen; ze meten geen werkelijke taakslagingskans op een telefoon of met een echt model.

### Meerdere zoekbronnen en deelbewijs

Een opdracht zoals “Zoek in Atlas naar Maan. Zoek in Noord naar Zon.” heeft per expliciet genoemde zoekapp een afzonderlijke resultaatcontrole. Een resultaat in de verkeerde app of alleen een zoekveld telt niet mee. Bij een nieuwe zoekactie, verlopen scherm of verloren beeldcontext vervalt het bijbehorende bewijs; reeds geldig tekstbewijs in andere apps blijft behouden. De agent krijgt compacte redenen voor geweigerd bewijs, huidige open deeldoelen en actuele indices van ontbrekende bronapps. Dit zijn aanwijzingen voor het model, geen extra acties of toestemming. De parser is bewust beperkt tot expliciete, niet-alternatieve zoekopdrachten; vrije of dubbelzinnige formuleringen blijven aan het model. Tests gebruiken gesimuleerde schermen, geen echte accounts of telefoon.
