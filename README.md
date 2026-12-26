# AI-knop

AI-knop is een Android-assistent voor tekst- en spraakopdrachten. De balk boven het toetsenbord start een taak en houdt **STOP** bereikbaar. De Android-app observeert de gekozen app en controleert elke actie. In Termux voert Python bekende stappen lokaal uit en schakelt het Codex in wanneer interpretatie nodig is.

[Bediening op de telefoon](ai-knop/README.md) · [Werken met meerdere modellen](CONTRIBUTING.md) · [Tests en proefbuild](tools/check.py)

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
python3 tools/route_trial.py --model
python3 tools/route_trial.py --model --interrupt
```

De assistent zoekt in een fictieve app, opent een resultaat en vergelijkt 36 routes. Een afzonderlijke controle verwacht vier juiste getallen en alle elf schermen. Met `--interrupt` valt de bevestiging van een beweging weg. De proef slaagt alleen als de onderbreking echt plaatsvond én de ontbrekende delen alsnog aan het model zijn getoond. Geef beide opdrachten dezelfde `--seed` om een nieuwe reeks te vergelijken. De gemeten tijd begint na het genereren van de afbeeldingen en omvat de modelverbinding en de beslissingen. De snelheid van Android zelf meet je hiermee niet.

## Leesproef op een gekoppelde telefoon

In Termux met AI-knop 9.6 of hoger en een actieve Codex-koppeling kun je een eigen Android-venster met 24 fictieve zalen laten openen. De proef begint op het derde schermdeel. De assistent moet de voordeligste zaal voor minstens zes personen vinden en ook de eerste en laatste naam controleren. Houd het scherm vrij. Met STOP breek je de proef af.

```sh
python tools/table_trial.py --device --model
```

Het model krijgt alleen de gegenereerde tabel. De test vraagt Android voor dit venster de openingsanimatie over te slaan. De controle vereist zeven bevestigde scrolls, alle zes schermdelen, één modelronde en de juiste vier waarden. Het resultaat toont de tijd in milliseconden vanaf de eerste lezing tot en met de eindcontrole. Het numerieke meetbestand blijft in `~/AI-werk/proeven`. Zonder beide opties wordt er geen toestelproef gestart.

## Uitvoeren op een toestel

Het ontwikkelscript maakt de indeling voor de bestaande Termux-runtime tijdelijk aan. Op het toestel staan de Android-bronnen in `~/ai-knop`, de Python-modules en `tmux.conf` in `~/.local/share/ai`, de zes `ai`-commando's in `~/.local/bin` en `termux-file-editor` in `~/bin`. Voor een werkende modelverbinding gebruikt deze installatie daarnaast de lokale Codex CLI en tmux. De gedetailleerde handleiding veronderstelt die indeling.

Een commit of pull request verandert de geïnstalleerde app niet. Het bestaande `release.py` is bestemd voor de lokale installatie met de bijbehorende ondertekening en controles. Gebruik bij ontwikkeling de tijdelijke proefbuild hierboven.

## Jarvis: lokaal gesprek, geheugen en spraak

Zeg een opdracht via **Praat** of de ingestelde Samsung-zijknop. Een uitgesproken
zin die begint met ‘Jarvis, ’ kan het antwoord met een geïnstalleerde Nederlandse
offline stem terugspreken. Gewone getypte opdrachten blijven stil. STOP, een
nieuwe tekst en het sluiten van het antwoord stoppen het voorlezen. Bij een
app-taak blijft de bestaande eindcontrole leidend; het model mag geen successen
verzinnen. De app luistert niet permanent naar een wake word. De spraakherkenning
zelf wordt nog door de ingestelde Android-spraakdienst geleverd.

| Voorbeeld | Wat gebeurt er? |
| --- | --- |
| Jarvis, hoe laat is het? | Lees de lokale klok. |
| Welke datum is het morgen? | Bereken de datum op basis van de lokale klok. |
| Jarvis, bereken (2 plus 3) keer 4 | Reken exact, zonder float-afronding. |
| Wat is mijn toestelstatus? | Lees lokaal batterijpercentage, vrije Termux-opslag en tijd sinds opstarten, waar Android dit toestaat. |
| Jarvis, onthoud project: nieuwe app | Bewaar een expliciete naam en waarde op dit toestel. |
| Geheugen lees project | Toon de waarde; geheugen wordt niet automatisch voorgelezen. |
| Geheugen lijst | Toon opgeslagen namen, eventueel met paginanummer. |
| Geheugen wis project | Verwijder deze ene opgeslagen naam. |

De herkende eenvoudige feiten vragen geen model. Een niet-herkende of
samengestelde vraag gaat intact naar de gewone planner. De exacte rekenroute
herkent een beperkte grammatica; dit is geen nieuwe invoergrens voor de app.
Het batterijpercentage kan ontbreken als Android het kernelbestand afschermt.

Het geheugen is opt-in: maximaal 64 benoemde waarden van 700 tekens, met
expliciet lezen, bijwerken of wissen. De bestanden staan in de private
Termux-map, worden atomair bijgewerkt en verlaten die map niet via de
gespreksgeschiedenis. Dit is geen versleutelde wachtwoordkluis; sla er geen
wachtwoorden of herstelsleutels in op. De nieuwe Android-client controleert bij
de koppeling of het lokale geheugenprotocol wordt ondersteund; een oude
Termux-koppeling krijgt geen geheugenopdracht. Het gewone app- en beeldakkoord
wordt hierdoor niet verruimd.

Zonder gekoppelde app kun je dezelfde lokale feiten en geheugenopdrachten direct
in Termux gebruiken:

```sh
ai jarvis hoe laat is het?
ai jarvis bereken "(2 + 3) * 4"
ai jarvis onthoud project: nieuwe app
ai jarvis geheugen lees project
```

Voer de ontwikkelproeven uit met:

```sh
python3 tools/check.py --benchmark --voice
python3 tools/check_offline.py
```

De Jarvis-benchmark meet 500 antwoorden door het echte lokale frameprotocol,
zonder model, Android-scherm, microfoon of audio. De stemproef compileert de
Java-klasse tegen deterministische vervangers van de Android TTS-service. Een
echte Android-build, werking op een S24 en de spreek- en herkenningslatentie
moeten afzonderlijk op een toestel worden getest.
