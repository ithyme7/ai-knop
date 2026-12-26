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

## Modelrondes meten en herstellen

De getypte opdracht blijft de hoofdroute. Een modelbeurt kan meerdere gevalideerde telefoonstappen afhandelen zonder voor elke stap een nieuwe conversatie te starten. Een nieuwe taak krijgt wel altijd een afzonderlijke tijdelijke thread.

- De bevestigde beschikbaarheid van het voorkeursmodel wordt maximaal 90 seconden onthouden per koppeling; bij een expliciete afwijzing wordt de lijst opnieuw opgehaald. Er wordt geen modelcontext tussen taken gedeeld.
- Vroege antwoord- en toolgebeurtenissen worden bewaard tot de startbevestiging; STOP, de tijdslimieten en de scopecontrole blijven gelden.
- Een expliciete onderbreking van de modelstream gebruikt het bestaande begrensde herstelpad. Een nog onbevestigde actie wordt niet automatisch herhaald.
- Eén fout in de voorgestelde telefoonactie kan binnen dezelfde modelbeurt worden gecorrigeerd, zonder een nieuw schermbeeld te versturen. Bij een tweede fout volgt de normale nieuwe waarneming.
- Na contextcompactie of een herstelronde wordt de volledige opdracht opnieuw meegestuurd, ook een lange tekst met exacte getallen.

Bij een afwijzing door de resultaatcontrole mag het model, naast de formuliercorrectie, maximaal één gezamenlijke herkansing op dezelfde waarneming gebruiken. De controle blijft identiek; een afgewezen voorstel levert geen nieuw Android-bewijs op. Als de modelbeurt ondertussen is beëindigd, de context is ingekort of minder dan tien seconden van het budget resteren, volgt de gewone herstelroute. De runtime leest beschikbare protocolmeldingen zonder te wachten vóór een nieuw toolantwoord, zodat een contextreset de hele oorspronkelijke opdracht terugkrijgt en een gesloten beurt niet opnieuw wordt aangesproken. Permanente providerfouten (zoals HTTP 401, 403 en 429) starten geen nieuwe modelthread.

De compacte context verwijst uitsluitend naar exact dezelfde observatierecords die de huidige modelbeurt al heeft ontvangen. Nieuwe of gewijzigde observaties, de gekozen bewijzen en recente schermen worden volledig verstuurd. De offline proef `check_traffic.py` vergelijkt 150 fictieve schermen: de volledige JSON was 975.507 bytes, de eerdere compacte variant 418.697 bytes, de gecontroleerde compacte variant 416.817 bytes. Deze bytes zijn geen gemeten modeltokens of inferentietijd.

Een eenmalige, nog ongebonden Codex-stdioverbinding mag alvast opstarten tijdens de eerste 20 seconden na het koppelen of bij de voorbereiding van een goedgekeurde Live-taak. De handshake wordt via dezelfde eventlus voltooid zonder op modeluitvoer te wachten. Alleen bij een goedgekeurde Live-voorbereiding of begrensd verbindingsherstel mag ook de alleen-lezen modelcatalogus alvast worden opgehaald als de positieve cache ontbreekt. Er bestaat nog geen modelthread en er gaat geen opdracht, appnaam of beeld naar het model. Een gewone tekstopdracht hoeft nooit op die Live-catalogus te wachten. De verbinding wordt eenmalig gebruikt door de volgende geïsoleerde tekst- of Live-taak en anders gesloten bij STOP, ontkoppeling of verlopen tijd. Bij een kapotte voorbereide verbinding valt de runtime terug op de gewone koude start. Niet-gebruikte tokendelta's worden onderdrukt, niet de afgeronde items en hun controles.

De lange opdracht blijft exact behouden. De sidechannel controleert voor iedere stap opnieuw lengte, CRC en volgnummer en hergebruikt de gevalideerde tekst alleen bij volledig gelijke payloadbytes binnen dezelfde run. Een begrensde memo hergebruikt uitsluitend letterlijke zoek- en schrijfdoelcontroles; de huidige opties, schermen, toestemming en actievalidatie worden iedere ronde opnieuw gecontroleerd. De proeven `check_brief_cache.py` en `check_goal_checks.py` meten deze lokale verwerking met bijna 100.000 tekens, zonder model of Android-toestel.

Termux toont na een nieuwe modelronde een numerieke regel `modelronde` met totale milliseconden, starttijd, resterende tijd, verzonden/ontvangen bytes en of de voorbereide verbinding is gebruikt. Resttijd omvat ook netwerk, lokale parsing en servicewachttijd: het is niet de pure inferentietijd. De regels bevatten geen opdrachten, antwoorden, schermbeelden, appnamen of identifiers. De proef `check_warm_model.py` gebruikt een fictieve app-server met 200 ms opstarttijd; `check_cancel_poll.py` test het bespaarde parseerwerk op een onveranderde opdracht en een nieuwe STOP.

De tests `check_model_rounds.py` en `check_runtime.py` herhalen de protocolgebeurtenissen zonder modelquotum of telefoontoegang. Een herhaalde start bespaart één catalogusaanvraag, een succesvolle directe correctie één nieuwe schermwaarneming. Dit zijn aantallen op protocolniveau, geen gemeten winst in seconden op een toestel. Vergelijk voor echte end-to-end-tijden dezelfde opdracht, hetzelfde model, dezelfde seed en dezelfde verbinding met de routeproef hieronder.

### Lokale modelpipeline opnieuw meten

Draai `python tools/check_offline.py` voor de volledige offline regressies, inclusief echte lokale pipes, expliciet shellakkoord, onvolledige modelberichten, contextcompactie en STOP. `python tools/benchmark_model_pipeline.py` vergelijkt op dezelfde machine de volledige en hergebruikte verwerking van exacte lange opdrachten, bewijzen en gedecodeerde modelbeslissingen. De medians zijn CPU/transportmetingen met fictieve data, zonder provider of telefoon. Er worden geen snelheidsdrempels gebruikt om correctness-tests te laten slagen.

De modelstream begrenst de werkelijk gebufferde bytes over beide eventlezers, verwerkt beschikbare pipebytes zonder extra readiness-syscall en gebruikt bij hoge descriptornummers een poll-fallback. Een expliciete afwijzing van de optionele stille handshake wordt alleen kort onthouden nadat de oorspronkelijke handshake werkelijk is gelukt; een nieuwe koppeling wist deze en de modelcataloguscache. Bij een gewijzigde modelkeuze door de provider wordt de oude positieve cache ongeldig, maar een al gestarte thread wordt nooit dubbel gestart. Beide in-turn correctiepaden controleren de beschikbare tijd en modelmeldingen. Een bevestigd lokaal commando wordt niet uitgevoerd als de modelbeurt ondertussen is gesloten of niet betrouwbaar kan worden gecontroleerd. De tekstinhoud, het ingestelde model, de effort en de actuele telefooncontroles blijven ongewijzigd.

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
