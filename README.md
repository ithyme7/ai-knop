# AI-knop

AI-knop is een Android-assistent voor tekst- en spraakopdrachten. De balk boven het toetsenbord start een taak en houdt **STOP** bereikbaar. De Android-app observeert de gekozen app en controleert elke actie. In Termux voert Python bekende stappen lokaal uit en schakelt het Codex in wanneer interpretatie nodig is.

[Bediening op de telefoon](ai-knop/README.md) · [Werken met meerdere modellen](CONTRIBUTING.md) · [Tests en proefbuild](tools/check.py)

## Navigeren en controleren in 11.8

Als een verwachte knop ontbreekt, kan Codex vooraf één omweg kiezen via een tussenknop die je zelf hebt genoemd. Jarvis controleert opnieuw in welke app en welk venster hij zit, of een vast herkenningspunt nog aanwezig is en wat er na de vorige tik gebeurde. Dit werkt alleen bij eenvoudige leesmenu’s. Bij een afwijking vervalt de voorspelling. De laatste controle blijft nodig.

Bij duidelijke tabellen met hele getallen kan de telefoon een tweede lezing van de cijfers aanbieden. Codex bekijkt de beelden, kiest de rijen en bepaalt de voorwaarden en sortering. De telefoon rekent het antwoord uit. Dit werkt alleen bij een passende reeks gedeelde schermdelen in één app. Onvolledige kolommen, kleine cijfers of een afwijkend lettertype kunnen een lokale lezing verhinderen.

Typ **taaklog analyse** in AI-knop of gebruik `ai logs analyse` in Termux. De eerste regel toont hoeveel echte bedieningsopdrachten een controleerbaar eindresultaat hebben. Met `ai logs praktijk` zie je de recente opdrachten apart. De telling is bewust streng. Een bevestigde directe appstart en exact teruggelezen invoer tellen mee. Een label, zoekterm of modelantwoord is geen zelfstandig bewijs voor de hele opdracht. Ontbrekend bewijs blijft in de noemer. STOP, lopende taken, meekijken en oefeningen blijven buiten het percentage. Je ziet de eerste modelkeuze, vervolgkeuzes en lokale beslissingen apart. De tijden gelden voor de beslissingen. De laadtijd van de app komt daar nog bij. Oefeningen en gewone opdrachten worden apart behandeld.

[De drie Android-proeven en hun beperkingen](tools/TOESTELPROEVEN.md) beschrijven hoe je met gegenereerde inhoud menu’s, tabellen en tekstinvoer kunt testen.

## Acties plannen met de Termux-koppeling van 11.1

Codex kiest uit de acties van het actuele scherm. Ook wanneer de taak buiten een menu begint, kan Codex later maximaal zes tussenstappen voorstellen in een herkenbaar, leeg navigatiemenu. Jarvis zoekt per scherm de gekozen knop en een tweede herkenningspunt opnieuw op. Een oude positie is nooit voldoende. Als het venster wisselt, een knop dubbel voorkomt of de pagina al relevante inhoud toont, vervalt het vervolg en krijgt Codex de nieuwe waarneming. STOP wist het plan.

Bij een geschikte leesopdracht kan Codex bepalen hoeveel opeenvolgende schermdelen het samen wil beoordelen. Jarvis controleert na iedere beweging of de pagina daadwerkelijk is doorgeschoven. Afhankelijk van de aanwezige bediening geldt een bovengrens van vier of acht bewegingen. De bestaande grenzen voor invoer, appkeuze, delen van beeld en eindcontrole blijven gelden.

### Meting bij een menu dat pas later verschijnt

Echt Codex, vijf nagebootste schermen op hetzelfde toestel, twee metingen per versie in de volgorde oud, nieuw, nieuw, oud. Elke proef begon buiten het menu en eindigde met een controle van de zichtbare categorie. Alle vier antwoorden klopten.

| Termux-koppeling | Modelbeslissingen per proef | Tijden |
| --- | --- | --- |
| 11.1 bij `5c3a754` | 4 | 15,11 s en 16,25 s |
| Met vervolgplan | 3 | 11,22 s en 9,76 s |

Dit meet één korte route met wisselende modelwachttijden. De proef gebruikt geen externe apps. De zes vervolgposities zijn afzonderlijk getest met gesimuleerde beslissingen, alle 64 knopvolgordes en onderbrekingen op elke positie.

De eerste opdracht test offline. De tweede gebruikt modeltegoed voor fictieve menu’s.

```sh
python tools/check_offline.py --only verified runtime scan scan_after search_read
python tools/benchmark_menu_probe.py --live --late
```

## Browseronderzoek in 11.1

Bij een browseropdracht met de melding over openbare zoektermen geeft **Deel + start** toestemming voor die ene taak. Codex maakt eerst maximaal drie zoektermen uit de opdracht zelf. Deze losse sessie krijgt geen scherm, applijst of eerdere gesprekken. Daarna bepaalt Codex aan de hand van de gedeelde vensterbeelden welke bron hij wil lezen en wanneer hij moet scrollen. De browser verwerkt de zoekopdracht met zijn eigen zoekfunctie.

Vanaf 11.9 geeft **Deel + Google** Codex voor één opdracht ook een tweede, genummerde zoekactie. Die opent een resultatenpagina via Google in dezelfde gekozen browser. Alleen een exacte term uit het goedgekeurde zoekplan komt hiervoor in aanmerking. Het model kan geen adres, host of andere app invullen. De standaardknop **Deel + start** geeft die extra mogelijkheid niet. Bij een direct resultaat vraagt Android om tabbladhergebruik. De browser beslist of dat ook gebeurt.

Codex ontvangt tijdens een browseropdracht afzonderlijk of Android webinhoud, een actief invoerveld en scrolacties ziet en waar de zoekterm voorkomt. Als hetzelfde beeld en dezelfde bediening terugkeren, ziet Codex het nummer van de eerdere waarneming. Deze informatie bepaalt geen route en bevestigt op zichzelf geen resultaat.

Android bindt de extra zoektermen aan één geselecteerde, ondersteunde browser. Ze werken via de Android-zoekactie of de apart gekozen Google-optie. Invoer in andere apps en in tekstvelden blijft beperkt tot de bestaande regels. Bij **Start zonder beeld** vervalt de extra zoekplanning. STOP tijdens het plannen annuleert ook een laat antwoord. Een nieuwe vraag krijgt geen zoektermen uit de vorige taak.

Het lokale taaklog onderscheidt nu de knop **Start zonder beeld** van een start met alleen knoppen. Oudere logs tonen alleen of er beeld is verzonden. Opdrachten, zoektermen en scherminhoud blijven buiten de gewone taakgeschiedenis.

### Tijdelijk privélog voor een mislukte opdracht

Bij een actief testlog kun je in **Termux** voor één uur apart een privélog aanzetten met `ai logs prive aan`. Standaard staat dit uit. Het bewaart bij nieuwe bedieningsopdrachten alleen stappen met een al gedeeld vensterbeeld en een ontvangen model- of lokale beslissing. Een opdracht zonder gedeeld beeld, een oefening of meekijken levert geen privélog op. Er komen geen extra opnames of uploads bij.

Dit kan persoonlijke gegevens bevatten. De bestanden omvatten het door Android afgeschermde beeld, de opdracht, app, labels, de vorige stap en het voorstel. Invoervelden blijven gemaskeerd. Het voorstel is op zichzelf geen bewijs dat een actie is uitgevoerd. Gebruik het gewone taaklog om de echte uitvoering ernaast te leggen.

* Met `ai logs prive lijst` zie je de bewaarde stappen zonder inhoud. `ai logs prive toon 1` toont privétekst en het lokale afbeeldingspad van de nieuwste stap in je terminal.
* Met `ai logs prive uit` stop en wis je het privélog. Dit kan ook vanuit de app met **testlog uit** of **taaklog uit**. STOP beëindigt de lopende taak.
* Er passen 32 stappen in de privémap van Termux. De gekoppelde sessie ruimt het privélog op aan het eind van het uur. Als Android het proces heeft beëindigd, gebeurt dit bij het opnieuw koppelen of openen van het privélog. Uitgeschakelde of verlopen opnames kunnen niet worden teruggelezen via het log. Deel de map en terminaluitvoer niet.

De proef hieronder gebruikt je Codex-tegoed en fictieve browserpagina’s. Ze controleert of Codex zelf een zoekterm kiest, naar een tweede scherm scrolt en drie prijzen onder een strikte grens vindt. Bij twee proeven op hetzelfde toestel duurde dat 17,52 en 16,19 seconden inclusief zoekplanning. Bij een open bestemming vroeg het model om het eiland. In een eerdere proef zonder scrolmogelijkheid bleef de derde prijs buiten beeld en kwam er geen volledige uitkomst. Deze proef meet geen laadtijden van echte sites.

```sh
python tools/browser_trial.py --live --style 1
python tools/browser_trial.py --live --style 2
python tools/browser_trial.py --live --broad
python tools/browser_choices_trial.py --model
```

## Schermherstel in 11.0

Bij snel veranderende schermen kan Jarvis eerder kijken of een menu klaar is. Ontbreekt er nog een onderdeel, dan blijft de geplande herstelpoging beschikbaar. Een vervroegde controle mag een al uitgevoerde tik nooit herhalen.

[Vergelijking met 10.9 en PR 12 op 1.200 gesimuleerde laadmomenten](tools/HERSTEL-11.md)

## Bediening in 10.9

Typ boven het toetsenbord of vul je tekst aan met de microfoon. Met **Eén akkoord per opdracht** kan Jarvis gewone stappen en herkenbare resultaten achter elkaar openen. Bij twijfel pauzeert de app. STOP blijft in beeld.

In het oefenvenster op een Galaxy S24 Ultra met 10.9 werden alle 50 lokale klikken gecontroleerd in 4,823 seconden. De proef gebruikt een vaste opdracht zonder modelrondes.

[Toestelproeven, bevestigingen en vergelijking van de routeplanners](tools/EDGE-EN-ROUTES.md)

## Eindcontrole in 10.7

Als het scherm net tijdens het afronden verandert, kan Codex bij een eenvoudige navigatie- of leestaak de bestemming opnieuw beoordelen. De eerdere tik blijft geregistreerd. De nieuwe beoordeling moet het actuele beeld als bewijs geven. Een afwijkend menu kan ook een korter vervolg krijgen. Bij het starten van een directe tekstopdracht kan Jarvis de al voorbereide verbinding meenemen.

[Resultaten, grenzen en herhaalbare proeven](tools/HERCONTROLE.md)

## Gecontroleerd vooruit navigeren in 10.6

Bij een eenvoudig tussenmenu kan Codex tegelijk twee mogelijke vervolgstappen voorstellen. Android vergelijkt de knop en een tweede herkenningspunt op elk nieuw scherm. Direct voor de tik controleert de app beide opnieuw. Verandert het menu of verschijnt er inhoud, dan vervalt de rest van het voorstel en krijgt Codex het huidige scherm terug. STOP en de keuze voor directe bediening blijven gelden.

De nieuwe functie is beperkt tot gewone navigatie. Ze kan geen invoer, bevestiging, appwissel of eindantwoord voorspellen. De [menuproef en resultaten](tools/MENUPROEF.md) onderscheiden modelbeslissingen, lokale controles en tijd op het toestel. De [proef met honderd vooraf bekende schermen](tools/HORIZON.md) meet alleen het maken van plannen.

## Taakherstel in de Termux-koppeling van 10.3

De koppeling bewaart per opdracht welke zoekresultaten zijn bevestigd. Een zoekactie in een andere app kan een oudere waarneming niet opnieuw bevestigen. Bij herverbinding vervalt afhankelijkheid van eerder gedeeld beeld. Een dubbel gestelde keuzevraag geeft het model nog een kans om het bestaande antwoord te gebruiken. Eén hoeveelheid in een antwoord op twee verschillende vragen legt geen twee grenzen vast. Als de app geen voortgang kan bevestigen, stopt het herstel na een beperkt aantal pogingen.

Deze aanpassingen en de vier reeksen foutproeven zijn gebaseerd op [de bijdrage voor betrouwbaardere uitvoering](https://github.com/ithyme7/ai-knop/commits/3f373afd2e5ac0cf61632880927a9c794a0f967e). De bestaande planner blijft verantwoordelijk voor open opdrachten.

```sh
python tools/check_offline.py --only reliability_recovery reliability_cross_app reliability_preference reliability_evidence
python tools/test_benchmark_live.py
```

### Vergelijken met een echte modelverbinding

```sh
python tools/benchmark_live.py --live --compare --runs 1 --ahead
```

Deze optionele proef gebruikt je Codex-tegoed en fictieve schermen. De ene variant vraagt het model om stappen, de andere gebruikt ook de lokale versnelling. Met `--ahead` krijgt de versnelde variant dezelfde optie voor voorspellen als de telefoon. Laat die vlag weg om het oorspronkelijke meetprotocol te herhalen. Een voorspelling is alleen mogelijk op geschikte schermen. De drie korte routes meten geen algemeen effect van voorspellen. De uitkomst bevat per route de totale tijd, inclusief mislukte pogingen tot het eerste afwijkende antwoord. Android-laadtijd en bediening van echte apps vallen buiten die meting.

## Wie beslist in 10.3

Bij open opdrachten bepaalt Codex in de eerste modelronde welke resultaten nodig zijn, welke route past en of de inhoud de vraag beantwoordt. Een lokaal vermoeden over een genoemde app of eindplek kan de taak dan niet meer tegenhouden. Na een antwoord van de gebruiker vervallen het oude plan en de voorspelde stappen. De eerder waargenomen feiten, de gekozen apps en de beperkingen van de opdracht blijven beschikbaar.

Voor een zoekplan met meerdere apps of zoekacties koppelt Codex elke letterlijke zoekterm aan een app. Vóór de uitvoering controleert Termux of de stap bij die combinatie past. Daarna controleert het of de aangehaalde waarneming de juiste app en zoekactie betreft. Alleen een ingevuld zoekveld is onvoldoende. Bij een fout krijgt Codex de reden en de open doelen. Deze controles kunnen een fout in de oorspronkelijke interpretatie van het model niet uitsluiten.

Exacte routes, de paginalezer, STOP en de controles op toegestane apps en tekstinvoer blijven lokaal. De volgende opdracht test de taakverdeling met fictieve schermen en een gesimuleerd model.

```sh
python tools/check_offline.py --only model_plan
```

Met de bijbehorende installatie in Termux kun je ook `python "$HOME/ai-knop/tests/check_model_plan.py" --model` uitvoeren. Deze extra proef gebruikt een echte Codex-sessie en fictieve appgegevens. Hij bedient geen andere apps.

## Schermcontrole bij het laden in 10.2

Na een eerdere modelronde kan een goedgekeurde taak een tijdelijk afgeschermd scherm opnieuw controleren. De app houdt hetzelfde venster vast, verwerpt het oude voorstel en wacht op twee volledige controles met dezelfde opties, venstergrenzen en afscherming van invoervelden. Tijdens dit herstel gaan er geen nieuwe beelden of opdrachten naar het model. De app vraagt daarna een nieuwe beslissing. Een wachtwoordveld of door Android gemarkeerd gevoelig onderdeel stopt de taak meteen.

Bij aanhoudende afscherming zijn er maximaal vier nieuwe pogingen met een tijdgrens van 2,6 seconden. Per modelronde kan dit één keer en per taak maximaal drie keer. STOP, pauze en verlies van de koppeling onderbreken de controle. In `ai logs 1` herken je de aanleiding aan een vaste categorie. Het log bewaart hiervoor alleen getallen.

### Herstel lokaal vergelijken

```sh
python tools/replay_guards.py --android-jar /pad/naar/android.jar --compare /pad/naar/vertrouwde/10.1
```

Laat `--compare` en het bijbehorende pad weg voor alleen de huidige versie. Beide versies krijgen dezelfde gesimuleerde klok, schermwijzigingen en modelkeuzes. In 100 gevallen verdwijnt een afgeschermd label na 20 tot 1.735 ms. De oude tik mag nooit plaatsvinden en de taak moet met een nieuwe keuze en eindcontrole slagen. In 112 andere gevallen moet de uitvoering stil blijven liggen, onder meer bij STOP, een wissel van venster en blijvende afscherming. Deze proef meet geen model- of toestelsnelheid.

## Sneller starten en antwoorden in 10.1

Bij het openen van het tekstvak geeft de app via de bestaande privékoppeling één byte door. Termux kan dan één lokaal Codex-proces voorbereiden. Tot het verzoek zelf stuurt de voorbereiding alleen het bericht `initialize`. Bij het sluiten van het veld, STOP of het verlopen van de voorbereiding wordt het ongebruikte proces opgeruimd. De voorbereiding geldt twintig seconden. Bij verder typen kan ze tot maximaal één minuut worden verlengd.

De Android-app kan een antwoord lezen zodra het tijdelijke bestand van de koppeling verandert. De timer blijft beschikbaar als Android geen melding geeft. De app controleert opnieuw de koppeling, de volgorde, de geldigheid van het antwoord en bij bediening ook de opdracht en de stap.

Bij een ongewijzigde lange opdracht mag Jarvis de codering en tekstcontroles binnen de huidige taak hergebruiken. Iedere stap controleert de inhoud, de nieuwe volgorde en het actuele scherm. Na een onvolledig antwoord over meerdere schermen houdt Jarvis bij wat nog opnieuw gelezen moet worden. Het model, de redeneerinstellingen, de bestaande controle op persoonlijke gegevens en de keuze van apps blijven ongewijzigd.

### Meten met fictieve gegevens

```sh
python tools/check_offline.py --timings
python tools/benchmark_link.py
```

De tweede opdracht vergelijkt lokale bewerkingen met en zonder hergebruik. Voor de volgende metingen heb je Termux op het toestel nodig. De eerste start tijdelijke sessies met de lokale Codex CLI en stuurt geen modelopdracht. De tweede vereist de Android-buildtools en gebruikt één tijdelijk bestand. Deze proef meet de vertraging tussen het schrijven en het lezen van een klaarstaand antwoord.

```sh
python tools/benchmark_link.py --cli
python tools/reply_trial.py --android-jar "$HOME/ai-knop/android.jar"
```

Met zeven afwisselende paren op een Galaxy S24 Ultra zakte de mediane opstarttijd na verzenden van 262 naar 67 ms. De voorbereide variant had één seconde gesimuleerde typtijd vóór de meting. In een aparte Android-proef met twintig metingen per variant daalde de mediane wachttijd na schrijven van 49 naar 0,9 ms bij de timer van 85 ms voor bediening en van 112 naar 1,0 ms voor tekst. De korte timers aan het begin van een bedieningsstap blijven actief. De totale tijd voor een opdracht hangt ook af van het model, het aantal beslissingen en de apps.

Deze versie gebruikt geselecteerde onderdelen uit [PR #2](https://github.com/ithyme7/ai-knop/pull/2) met extra controles voor het teruglezen van ontbrekende schermen en voor het stoppen van de voorbereiding.

## Minder modelbeslissingen met AI-knop 10.0

Deze zoek- en leesfuncties werken vanuit Termux met Android-app 10.0 of hoger. De app controleert elke actie opnieuw. STOP en de gekozen appgrenzen blijven gelden.

- Bij een letterlijke zoekopdracht in één gekozen app kan Jarvis zelf de zoekterm gebruiken. Staat er daarna precies één bevestigde inhoudsrij met de gevraagde titel, dan kan hij die openen. Een ingevuld veld op zichzelf bewijst geen zoekresultaat.
- Tijdens het lezen van één verticale lijst kan het model acht schermdelen tegelijk ontvangen. Een vaste terugknop, zoekfunctie of menuknop hoeft die groep niet te verkleinen. Android moet de beweging telkens bevestigen. Een gewijzigd menu verkort de groep. Bij een onderbreking worden de buffers gewist en moeten ontbrekende gegevens opnieuw worden gecontroleerd.
- Bij een vergelijking kan het model bij terugkeer uit een detailpagina alvast één andere titel aanwijzen. De app zoekt die titel opnieuw in de actuele lijst. Ook bij een andere sortering moet dezelfde verzameling unieke resultaten zichtbaar zijn. Na elke overgang beoordeelt het model de nieuwe detailpagina. De voorgestelde vervolgstap verloopt zodra het scherm of het doel niet meer voldoet.
- Voor een expliciet getelde opdracht als ‘Open de detailpagina van elk van de vier titels’ controleert Jarvis de dekking als alle vier de unieke inhoudsrijen al op het eerste scherm staan. Een tik, een dubbele titel en een laadscherm tellen niet als nieuwe detailpagina. Deze controle zegt niets over de juistheid van een afgelezen waarde.

De [zoek- en leesproef](ai-knop/tests/check_search_read.py) en [terugkeerproef](ai-knop/tests/check_return.py) testen onder meer sorteren, laden, geweigerde acties, voortijdige afronding en STOP. Een ongeldige eerste bewijslijst kan de volgende poging niet meer vastzetten op een verkeerd doel.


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
python3 tools/route_trial.py --model --seed 26122603 --start results
python3 tools/route_trial.py --model --seed 26122604 --start list
python3 tools/detail_trial.py --model --seed 26122605
```

De assistent zoekt in een fictieve app, opent een resultaat en vergelijkt 36 routes. De test controleert de uitgevoerde navigatie, de ontvangst van alle negen lijstbeelden door het model en vier juiste getallen. De eerste twee navigatiestappen kunnen lokaal worden afgehandeld. Met `--start results` heeft Android al gezocht. Met `--start list` staat de assistent meteen in de lijst en voegt Android de status van de zoekterm toe aan elke scrollbevestiging. Met `--interrupt` valt de bevestiging van een beweging weg. De proef slaagt alleen als de onderbreking echt plaatsvond én de ontbrekende delen alsnog aan het model zijn getoond. De optie `--separate` laat het Android-signaal voor één verticale lijst weg. Het model krijgt dan elk lijstbeeld apart. Een gelijke `--seed` geeft dezelfde routes en dezelfde verwachte waarden. Vergelijk ook welke beelden het model werkelijk heeft gezien en of alle antwoorden kloppen. De gemeten tijd begint na het genereren van de afbeeldingen en omvat de modelverbinding en de beslissingen. De snelheid van Android zelf meet je hiermee niet.

De [detailproef](tools/detail_trial.py) gebruikt dezelfde benodigdheden en je eigen modelquotum. Vier fictieve tentoonstellingen wisselen na elke terugkeer van plaats. Het model moet alle detailpagina’s lezen. Een aparte berekening controleert het nummer van de winnaar, het juiste aantal schilderijen voor die tentoonstelling en de som over alle vier. De proef rapporteert zowel de tijd als het aantal modelbeslissingen en lokale keuzes. Een lokale keuze kan altijd vervallen als de lijst is veranderd.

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

Voeg op 10.2 of hoger `--recovery` toe om eerst een tijdelijke afscherming in het eigen proefvenster te testen. Het testvenster toont kort een fictief inloglabel buiten de tabel. De controle moet dit tegenhouden en daarna twee nieuwe, overeenkomende waarnemingen goedkeuren. Pas dan begint de leesopdracht. `guard_ms` meet van de eerste controle tot en met het herstel en valt binnen `total_ms`. De proef gebruikt de echte Android-schermlezer en dezelfde herstelcontrole. De tests in `TestLiveRunner` bootsen afzonderlijk de modelkeuzes en het verwerpen van een oude tik na.

## Uitvoeren op een toestel

Het ontwikkelscript maakt de indeling voor de bestaande Termux-runtime tijdelijk aan. Op het toestel staan de Android-bronnen in `~/ai-knop`, de Python-modules en `tmux.conf` in `~/.local/share/ai`, de zes `ai`-commando's in `~/.local/bin` en `termux-file-editor` in `~/bin`. Voor een werkende modelverbinding gebruikt deze installatie daarnaast de lokale Codex CLI en tmux. De gedetailleerde handleiding veronderstelt die indeling.

Een commit of pull request verandert de geïnstalleerde app niet. Het bestaande `release.py` is bestemd voor de lokale installatie met de bijbehorende ondertekening en controles. Gebruik bij ontwikkeling de tijdelijke proefbuild hierboven.
