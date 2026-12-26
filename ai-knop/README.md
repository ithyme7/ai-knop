# AI-knop 10.0 op deze Samsung

## Typ je doel en druk op Ga

Je kunt ook beginnen met ‘Jarvis, ’ als je de balk of de spraakknop al hebt geopend. De naam is optioneel. Er luistert geen extra microfoon mee.

Probeer in een app die deze knoppen heeft ‘Druk eerst op Menu en kies Bibliotheek. Stop zodra je de knop Meer opties ziet.’ Als die knop al zichtbaar is, stopt de route daar. Bij ‘Open Bibliotheek’ vraagt de assistent bewijs dat de pagina zelf open is. Bij ‘Tik op Bibliotheek’ is de tik zelf het doel. Bij twijfel controleert Codex het huidige scherm met de oorspronkelijke opdracht en de uitgevoerde stappen.

Typ direct in de balk boven je toetsenbord. Met **Minder bevestigingen** en **Alle gewone apps** aan kun je bijvoorbeeld **tik op Zoeken**, **veeg omhoog 2x** of **tik op Pauzeren** geven. De balk wacht niet op een tweede druk op Start. Een opdracht vanuit het voorstelmenu van Termux vraagt nog wel om Start.

Bij het openen van een app of het starten van een zoekopdracht vraagt AI-knop Android de overgangsanimatie over te slaan. Dat helpt voorkomen dat de eerste schermcontrole een verschuivende lijst ziet. De systeeminstellingen blijven gelijk. De app kan nog eigen animaties tonen.

Bij een zoekopdracht met een bekende app, een duidelijke zoekterm en een vervolg kan de telefoon meteen beginnen. Hij zoekt een uniek leeg zoekveld als de app geen directe zoekingang heeft. Alleen de zoekterm gaat in het veld. Hij geeft de hele opdracht door als hij Codex nodig heeft voor de volgende stap.

Bij een filmpje houdt de app de afspeelknop apart bij. Een bewegende tijdsteller telt niet als een nieuw doel. Als een knop verdwijnt, beweegt of van functie verandert, vervalt de tik. Als een lijst ververst, controleert hij de identiteit en positie van de knop opnieuw. Bij veel veranderingen wacht de assistent op twee gelijke waarnemingen. STOP en een zelf gekozen pauze blijven altijd gelden.

Als een app een actie weigert, controleert de assistent het scherm opnieuw en zoekt hij een andere weg. Bij een keuze kun je kort in de balk antwoorden. Een zoekveld met tekst geldt nog niet als een geopend resultaat. Beschrijf meerdere stappen in één opdracht. Het invoervak en de koppeling verwerken maximaal 100.000 UTF-16-eenheden, inclusief spaties. Nederlandse letters tellen meestal voor één, een emoji kan er meerdere gebruiken. De balk zet regeleinden en opeenvolgende spaties om in één spatie. Het antwoord en een afzonderlijke invoeractie hebben eigen grenzen. Met **STOP** kun je ook tijdens een keuze afbreken.

**Volgens Codex** geeft aan dat het model een resultaat uit de app heeft afgeleid. De korte regel met **Android** eronder beschrijft wat de telefoon zelf kon vaststellen. **Gecontroleerd** is voor een rechtstreeks bevestigde uitkomst, bijvoorbeeld als de ingevoerde tekst exact is teruggelezen. **Niet afgerond** betekent dat de controle ontbreekt of de uitvoering geblokkeerd is.

## Scherm en testlog

Bij een gekoppelde taak gebruikt AI-knop de Android-toegankelijkheidsstructuur van het gekozen venster. Een knop kan een eigen label hebben of het label van een kindelement dragen. Op een druk scherm blijft er ruimte voor een resultaat dat je zelf bij naam hebt gevraagd. De assistent geeft de rol van bruikbare elementen door, zoals een beeldknop of een leeg veld met focus. Een rol geeft geen extra toestemming. De telefoon controleert het doel opnieuw voor de actie.

Bij gewone navigatie geeft de telefoon vooraf aan welke rijen waarschijnlijk een bevestiging vragen. Als drie van zulke voorstellen elkaar opvolgen zonder bewijs voor een extra deeldoel, krijgt het model de open doelen opnieuw te zien. Het kan een gelijkwaardige, duidelijk herkenbare ingang kiezen. De controles vóór elke handeling blijven gelden.

Als het model een ongeldige optie kiest, krijgt het bij een gewone taak maximaal twee keer een nieuw schermoverzicht om de keuze te herstellen. Een ongeldig voorstel voert geen actie uit. Een verlopen waarneming of een antwoord dat bij een andere taak hoort, blijft geblokkeerd.

| Typ in de balk | Wat er gebeurt |
| --- | --- |
| `testlog aan` | Onthoud deze keuze lokaal. Bij de volgende gekoppelde taken verschijnt **LOG** in de balk. |
| `testlog` | Bekijk de laatste gemeten taak met extra details. In Termux geeft `ai logs test` ook de afzonderlijke stappen. |
| `testlog uit` | Stop extra metingen. Bestaande meetgegevens blijven beschikbaar. |
| `testlog wis` | Stop extra metingen en verwijder de extra regels. |
| `taaklog uit` | Stop alle taakmetingen en wis de lokale geschiedenis. |

**STOP** breekt de huidige taak af. De keuze voor testmetingen blijft gelden voor de volgende opdracht. Je kunt `taaklog aan` en daarna `testlog aan` gebruiken als je beide eerder hebt uitgezet.

Het testlog voegt alleen getallen toe aan het lokale taaklog. Ze beschrijven het soort opdracht, aantallen zichtbare en klikbare elementen, lijsten, invoervelden, dubbele labels, aangeboden acties en de voorgestelde optie. Een voorstel kan worden geweigerd. Bekijk de daaropvolgende Android-signalen voor de uitvoering en de resultaatcontrole. De taaksoort is een schatting op basis van woorden in de opdracht.

De metingen bevatten geen opdrachttekst, appnamen, schermtekst, schermbeelden, klembord of antwoorden. Ze staan privé in Termux. De geschiedenis bevat maximaal 12 taken. Met het testlog aan passen er vanaf 10.0 maximaal 2.048 regels per taak in, anders 150. Bij langere taken blijven de eerste en laatste stappen en de totaaltelling bewaard. `ai snelheid` vermeldt voor hoeveel beslissingen nog tijden beschikbaar zijn. Na 24 uur worden oude taken bij gebruik opgeruimd. Een lokale stap zonder verzoek aan Termux heeft geen afzonderlijke schermtelling. Deze logkeuze verandert niets aan de afzonderlijke instellingen voor wat Codex tijdens een taak mag zien.

## Iets vinden en een pagina lezen

Open een gewone app of webpagina en typ in de balk. Bij de onderstaande opdrachten mag AI-knop in de geopende app scrollen. Je hoeft geen extra model, toegankelijkheidsdienst of nieuwe app te kiezen.

| Typ bijvoorbeeld | Wat er gebeurt |
| --- | --- |
| **Scroll naar ‘Openingstijden’** | De telefoon zoekt die exacte tekst lokaal. Als Android de regel al kent, kan de telefoon direct naar die regel springen. Anders scrolt hij en controleert de nieuwe positie. De regel blijft ongeopend. |
| **Vat deze pagina samen** | AI-knop gaat naar het begin, leest in volgorde, controleert het einde en stuurt maximaal acht schermdelen per keer aan Codex. |
| **Welke zaal in deze lijst is het goedkoopst voor minstens zes personen en wat kost die?** | Bij een duidelijke vergelijking of telvraag over één scrolbare lijst kijkt de telefoon ook boven de startpositie. Hij gaat naar het begin, verzamelt de delen in volgorde en laat Codex ze samen vergelijken. |
| **Lees de hele tabel en bepaal welke zaal minstens zes plaatsen heeft en het goedkoopst is.** | Gebruik zo'n formulering voor een vergelijking vanaf de bovenkant, ook wanneer je al halverwege bent. |

De balk laat tijdens het lezen zien of de telefoon het begin zoekt of de pagina controleert. Tijdens een langere modelaanvraag verschijnt ook de totale tijd. Je kunt STOP blijven gebruiken. Vragen over wat nu zichtbaar is en opdrachten met een beperking of een andere actie krijgen geen automatische vergelijking van de hele verzameling.

Begin je halverwege, dan kan AI-knop ook boven je huidige positie zoeken. Een gewone lijst kan de plek van de tekst al kennen. Bij een lijst die pas onderweg nieuwe rijen maakt, kan de telefoon eerst de onderkant bereiken en dan één keer omkeren. Geef je zelf een richting, dan blijft die gelden.

**Beeld delen** is nodig als Codex de pagina moet lezen. Met **Deel + start** geldt de keuze voor deze taak. Als **Deel + onthoud** verschijnt, geldt je keuze ook voor volgende beeldtaken in die app tot STOP, scherm uit of ontkoppelen. Controleer vooraf of het venster geen privé-inhoud bevat. Bij een direct gevonden titel kan de telefoon zonder beeld en zonder model werken.

Meldt Codex bij het lezen van de hele pagina dat het druk is, dan kan de telefoon dezelfde aanvraag blijven volgen. Hij kijkt tussendoor of je pagina nog hetzelfde is. Een nieuwe pagina, STOP of de tijdslimiet breekt dit af. Na een verbroken verbinding kan hij voor de nog ontbrekende groep opnieuw verbinding maken. Een gecontroleerde groep blijft bewaard als korte samenvatting tot het einde van de taak.

**Grenzen.** De telefoon kan alleen lezen wat de gekozen app beschikbaar maakt. Voor een hele pagina controleert hij of er één scrolbaar gebied is. Hij kan vanaf het laatste deel maximaal 47 stappen terug en verwerkt maximaal 48 schermdelen per volledige leestaak. Android telt vanaf de bovenkant elke bevestigde beweging. Het aantal gedeelde delen moet bij de eindcontrole precies overeenkomen met de telling van de lezer. Een enkel scherm zonder duidelijke grenzen, een beveiligd venster of een oneindige stroom kan een gedeeltelijk resultaat opleveren. Ook een gecontroleerde beweging bewijst niet dat het model een tabel foutloos interpreteert.

Een horizontale rij met filters of kaarten kan naast de lijst op de pagina staan. AI-knop controleert de beschikbare scrolrichtingen voor elke beweging. Bij een duidelijke horizontale rij kan hij de verticale lijst blijven lezen. Bij twee mogelijke lijsten vraagt hij geen automatische reeks aan. In Termux geeft `ai snelheid` waar mogelijk aan waarom hij losse stappen koos.

**Lezen na een zoekopdracht.** Zodra het zoeken en openen gecontroleerd zijn, kan Codex meerdere schermdelen tegelijk opvragen. De telefoon scrolt alleen verder als Android de beweging op dezelfde pagina bevestigt. Bij een onderbreking wist de telefoon de tijdelijke beelden en vraagt hij Codex de gemiste delen opnieuw te controleren. Een tussentijdse verversing wist de bevestiging van een al uitgevoerde actie niet. In `ai logs 1` kun je zien waarom de assistent per stap of in groepen las. STOP blijft beschikbaar.

**Snelheid.** Gebruik `ai snelheid` voor de tijden uit je eigen recente taken, `ai logs 1` voor het laatste verloop en `ai snelheid proef` voor de apart gemeten proeven. De proef gebruikt verzonnen namen en gegevens in eigen Android-vensters. Het tijdlog bewaart geen schermtekst of beelden. Een wachtrij bij het lezen van een hele pagina zie je apart bij `ai snelheid`. De tijd telt mee bij de modelkeuze.

**AutoInput-proef.** De optionele snelheidsproef vergelijkt een tik via AI-knop met een tik via AutoInput op dezelfde zelfgemaakte knop. Er is geen vaste koppeling met AutoInput. De officiële editor levert de eenmalige instelling, die alleen in het geheugen blijft. Gebruik uitsluitend de gegenereerde tekstklik. Sluit de editor met Terug om af te breken. Je kunt ook op STOP drukken. Een al doorgegeven klik kan dan nog onderweg zijn. De proefknop verdwijnt zodra de proef sluit.

## Je scherm laten bedienen

Typ één opdracht in de balk en druk op **Ga**. Je kunt nadrukkelijk om bediening vragen met **Neem over, zoek in Chrome naar Van Gogh en open het eerste resultaat**. Dit geldt alleen voor deze opdracht. Je kunt ook gewoon een doel typen of inspreken. Met **Minder bevestigingen** en **Alle gewone apps** aan kan AI-knop een eenduidige taak direct beginnen.

De assistent gebruikt eerst de beschikbare knoppen en de zoekfunctie van de app. Op een gewone navigatiestap kan hij bij een melding van Android eerder opnieuw kijken. Bij een veranderend venster of een verplichte keuze vervalt die versnelling. Je ziet bovenaan de voortgang en je kunt op elk moment op **STOP** drukken. Als **Beeld bij een genoemde app** aanstaat, kan de balk zo nodig het venster van één door jou genoemde gewone app met Codex delen tijdens je opdracht. Ook privé-inhoud kan zichtbaar zijn. Dit geldt alleen bij **Minder bevestigingen** en **Alle gewone apps**. Typ **beeld uit** om die voorkeur en tijdelijke beeldkeuzes uit te zetten. STOP breekt het werk af. De vaste voorkeur blijft voor je volgende opdracht staan. Voor andere apps kies je beeld apart. **Deel + verder** geldt voor deze taak. **Deel + onthoud** geldt ook voor volgende taken in precies die apps, tot STOP, scherm uit of ontkoppelen. Privé-inhoud kan zichtbaar zijn. Als de app een doel niet eenduidig kan bepalen, kan hij alsnog een voorstel tonen.

Bij een actieve koppeling vraagt de app Android om de verbinding met Termux in de voorgrond te houden. Je kunt deze sluiten via **Ontkoppelen** in de melding of via de instellingen van AI-knop. Android kan het proces nog steeds stoppen. Controleer met **AI → s** of de verbinding er nog is. **AI → l** koppelt opnieuw.

Als de gekozen app haar openingsvenster vervangt, bekijkt de assistent het nieuwe venster opnieuw. Een tik voor het oude venster vervalt. Wordt een andere app actief buiten de opdracht, dan stopt de bediening. Bij een zoekopdracht met vervolgstappen geeft de telefoon de uitgevoerde zoekactie door zodat Codex de resultaten kan beoordelen.

## Een filmpje maken

Typ **opname aan** in de AI-balk en druk op **Ga**. Wanneer je **● Film** in het lege tekstvak ziet, kun je de schermrecorder van je Samsung starten. Gedurende vijf minuten kunnen je vragen, antwoorden en de aanwijzer in de video staan. Gebruik een onschuldig voorbeeld. Andere apps kunnen hun eigen vensters afschermen.

**STOP** en **opname uit** herstellen de afscherming van AI-knop. Stop de video met de eigen knop van Samsung. AI-knop neemt zelf niets op en verstuurt geen filmpje. Als je een korte opname wilt delen, kies je in de Galerij **Delen → Termux → EDIT**. Met **2** kun je in het laatste gesprek je eigen vraag stellen over maximaal acht videobeelden zonder geluid. De kopie blijft in Termux.

## Schrijven in Samsung Notes

Typ bijvoorbeeld **Schrijf in Notities een kort gedicht over de Waddenzee**. Met Minder bevestigingen aan kan AI-knop de hele tekst voor een nieuwe Samsung-notitie maken, ook zonder toegang tot het huidige venster. Een ontbrekend onderwerp kun je in hetzelfde vak aanvullen. Laat de balk open. STOP tijdens het schrijven annuleert alle delen. Tekst die al aan Notes is overgedragen kan de app zelf opslaan.

De opdracht mag een streefgetal tot 20.000 woorden bevatten. De werkelijke lengte kan afwijken. Lange teksten worden in delen gemaakt en op volgorde samengevoegd. Het aantal woorden wordt geteld. De tekst gaat in één keer naar de nieuwe notitie. Het klembord blijft ongewijzigd. Controleer in Notes het slot van een heel lange tekst. Als de balk meldt dat de tekst klaarstaat, typ dan **open notitie** zonder het tekstvak te sluiten.

## Typ en praat verder

Open **AI-knop** en typ meteen. Druk op **Ga** of de pijl. Staat Codex uit, kies dan in Termux **AI → l**. **AI → k** opent het tekstvak als je al gekoppeld bent. Een vraag stellen in AI-knop kan ook zonder Bediening. Voor een duidelijke appnaam kan ‘open Instagram’ rechtstreeks de app starten.

Het antwoord verschijnt boven je tekstvak. Typ eronder verder, bijvoorbeeld ‘Leg de tweede zin uit’ of ‘Laat het antwoord met grotere letters zien’. De chat gebruikt maximaal de laatste drie uitwisselingen uit hetzelfde vak als context. Je kunt de gekleurde greep naar boven of beneden slepen. Tik op de greep voor automatische hoogte. De toetsen en **STOP** houden hun eigen plaats.

De tekstchat deelt je bericht met Codex via Termux. De tekstchat vraagt geen schermbeelden, knopnamen, klembord of applijst op. De AI kan de vormgeving van een antwoord voorstellen. De telefoon bepaalt de uiteindelijke hoogte op basis van de beschikbare ruimte. Met **STOP** sluit je het vak en wis je de tijdelijke context uit de koppeling. Eerder verstuurde vragen kunnen niet worden teruggehaald.

Met **Kopieer** zet je het hele antwoord of de foutmelding op je klembord. Met **Plak** voeg je tekst toe aan de opdracht. Pas na **Ga** wordt die verstuurd. Android kan het lezen of plakken van het klembord in een zwevend venster beperken. Gebruik in dat geval de ingebouwde plakoptie in het tekstvak.

## Rapport en metingen

Het testrapport op deze Samsung staat in **Mijn bestanden → Downloads**. In Termux toont `ai rapport` de tekst en opent `ai rapport web` een lokale webversie in een geschikte lezer. `ai rapport 7.6` toont de oorspronkelijke meting. De nieuwste aanvulling beschrijft apart wat de agent met een model heeft uitgevoerd, wat er fysiek is gecontroleerd en welke tests met nagebootste schermen werken.

Met `ai meting` voer je acht korte controles uit op het huidige toestel. De vier onafhankelijke systeemcontroles lopen tegelijk. Ze openen geen apps en wijzigen geen instellingen. Alleen de echte metingen van het rapport omvatten appwissels en een bediende testpagina. Voor de recente opdrachten van de knop gebruik je `ai logs`. Het log toont gebeurtenissen en tijden zonder de schermteksten te bewaren.

## Termux en de shell

De Termux-koppeling werkt vanuit het tekstvak. Vraag bijvoorbeeld **Welke Python-versie staat er in mijn Termux?** of **Hoeveel ruimte heb ik vrij? Controleer met df -h .** Het model kan een klein aantal vaste controles direct uitvoeren. In het tekstvak zijn dat `pwd`, `date`, `df -h .`, `uname -m`, `uname -s`, `uname -r` en versiecontroles voor Python, Git, Node, Java en Codex.

Via `ai-check all` kan de agent in één keer alle acht vaste metingen aanvragen. Bij een verkeerd opgemaakte shellregel kan de agent zichzelf verbeteren. Een los shellcommando voor handmatige controle mag maximaal 700 tekens bevatten. Bij een opdracht waarvoor goedkeuring nodig is, verschijnt de exacte shellregel tussen ⟦ en ⟧. Lees die helemaal. Typ de vier getoonde cijfers binnen één minuut in hetzelfde tekstvak om die opdracht één keer te starten. **STOP** annuleert. De cijfers komen van de lokale koppeling. Gebruik hier nooit een eigen pincode of sms-code. In een lopend tekstgesprek kun je ook zelf een regel zoals `shell: pwd` typen voor lokale uitvoering.

De shell gebruikt de map `~/AI-werk` en de rechten van Termux. De werkmap is geen beveiligde omgeving. Een bevestigde opdracht kan ook elders bestanden veranderen en netwerkverbindingen openen. Geef geen toegang tot geheimen. Als Codex een opdracht aanvraagt, krijgt het model de uitvoer en de afsluitcode. Bij een herkende lokale shellregel staat in het voorstel dat de uitvoer lokaal blijft. De duur per procesgroep is maximaal 12 seconden en de uitvoer is begrensd op 4096 bytes. Gebruik dit voor korte taken zonder interactie. STOP beëindigt de lopende procesgroep. Eerdere wijzigingen en processen die zich daarvan hebben losgemaakt blijven mogelijk bestaan.

De koppeling gebruikt een afzonderlijke tijdelijke Codex-sessie voor appbediening. Daarin is de shellfunctie afwezig. Bij de overstap van tekst naar schermbediening wordt de tekstsessie gesloten. Binnen een schermtaak geeft de telefoon na een aangevraagde actie het bijgewerkte venster door aan de lopende modelbeurt. De koppeling controleert welke sessie, app en stap hierbij horen.

## Van vraag naar taak

Typ wat je wilt bereiken in het gewone tekstvak. Je hoeft geen vaste woorden of lijst met tikken te kennen. Noem de app als je een voorkeur hebt. Codex kan gewoon antwoorden of voorstellen in welke apps hij je doel wil uitvoeren. De telefoon zoekt die namen lokaal op. Een voorgestelde app kan ontbreken of meerdere keren voorkomen.

Bij een voorstel controleer je de gekozen apps. **Start** geeft toegang tot de beschikbare bediening voor de taak. **Deel + start** deelt daarbij herhaaldelijk beelden van de gekozen appvensters met Codex. Als later meer informatie nodig is, kun je met **Deel + verder** beeld toevoegen. Het doel en de eerdere stappen blijven dan behouden. Persoonlijke inhoud kan in beeld staan. **STOP** breekt de taak af.

De assistent kan een zoekveld herkennen, een zoekterm uit je opdracht invullen en de zoektoets gebruiken als Android die actie aanbiedt. Hij kijkt daarna welke resultaten er staan. Met beeld kan hij de plek van een knop bepalen. Voor een tik controleert de telefoon of daar nog precies één bruikbaar element is. Sommige apps tonen iets waar Android geen knop voor doorgeeft. Daar kan de assistent vastlopen.

## Een taak in een andere app

1. Tik op **Typ je opdracht…** boven je toetsenbord. Als het toetsenbord dicht is, kies je **Vraag AI**. Typ je doel en druk op **Ga** of de pijl. In je andere app kun je gewoon blijven typen tot je de AI-balk zelf aantikt.
2. Een duidelijke opdracht zoals **open Instagram** of **zoek op YouTube naar origami** start direct als de app en de actie eenduidig herkend zijn. Voor taken met meerdere stappen kun je een voorstel krijgen. Kijk de apps na en kies **Start**.
3. Raak **STOP** aan om af te breken. Je ziet kort **Gestopt** en de balk wordt kleiner. Tik op **AI** om weer te typen. Een al verstuurde actie of vraag kun je niet terughalen.

**Minder bevestigingen** en **Alle gewone apps** staan in deze versie standaard aan. Vanuit je eigen tekstbalk kan één taak meteen starten met maximaal drie eenduidig herkende gewone apps. Als je geen app noemt, kan Codex een enkele geschikte app voorstellen die de telefoon lokaal opzoekt en direct opent. Je doel, die appnamen, knoppen en stapresultaten kunnen naar Codex gaan. Je lijst met geïnstalleerde apps blijft op je telefoon. Bij een onduidelijke of gevoelige handeling kan de app om een keuze vragen of stoppen. Via **AI → v** vanuit Termux blijft de opdracht een voorstel.

Zet **Alle gewone apps** uit om per app te kiezen. Eerder met **Start** gekozen apps kunnen dan binnen de koppeling opnieuw gebruikt worden. **Vergeet goedgekeurde apps** wist de keuzes en zet **Alle gewone apps** uit. Zet ook **Minder bevestigingen** uit als je een voorstel wilt voor gewone opdrachten.

Zonder de vaste voorkeur kun je **Vensterbeeld** per taak kiezen met **Deel + start** of **Deel + verder**. Als je in de balk de app noemt en er staat een beeldvoorstel, kun je ook **Deel + onthoud** kiezen. Dan kan het beeld bij volgende opdrachten voor die apps meteen meegaan. Die tijdelijke keuze verdwijnt met **STOP**, scherm uit, ontkoppelen of het wissen van goedgekeurde apps. Een nieuw venster kan persoonlijke gegevens tonen.

## Aanwijzer over het scherm

Voor een reeks kun je in een gewone app in de AI-balk bijvoorbeeld **tik 20% 30%, tik 75% 65%** typen. De percentages slaan op het bruikbare vlak. Bekijk de punten in de voorvertoning en kies **Start**. Probeer dit alleen op een onschuldig scherm. Binnen één app kan de inhoud tussen twee tikken veranderen. Een reeks speelt de gekozen plekken af. Bij een opdracht aan Codex volgt na een stap een nieuwe controle van wat er te zien is.

Met **Minder bevestigingen** aan werkt de neonaanwijzer in snel tempo. Android voert steeds één beweging uit. Na de terugmelding volgt een korte pauze. De aanwijzer blijft buiten STOP. Als het doel onder STOP ligt, kan de balk bij Live van kant wisselen. Een gebaar dat de beveiligde zone raakt wordt geweigerd. **STOP** annuleert alle volgende stappen. Een tik of swipe die Android al uitvoert kan aflopen.

Tik voor invoer met de aanwijzer eerst in een leeg, gewoon tekstvak in de doelapp. Typ in de AI-balk **typ met muis: appel**. De telefoon zoekt de echte lettertoetsen van Samsung Keyboard of Gboard en controleert elke letter. Gebruik maximaal 64 letters en spaties. De hoofdletterstand en autocorrectie van het toetsenbord kunnen de tekst beïnvloeden. Er wordt geen Enter ingedrukt. Een afwijking of een onherkenbare toets stopt de reeks. Met **typ: appel** kun je de hele tekst ook direct invoegen.

Als het toetsenbord dicht is, staat de balk compact bovenaan. Houd **•••** even vast om hem naar de andere hoek te verplaatsen. Zit hij in de weg tijdens het typen in een andere app, houd dan **•••** vast om hem tijdelijk bovenaan te zetten. Tik kort op **•••** voor tekst bewerken, tekenen, meekijken en media.

Voor Codex kies je in Termux **AI → l** of je geeft via **AI → v** meteen een nieuw doel. Je kunt acht uur lang taken starten. Android kan Termux eerder sluiten. Met **AI → s** bekijk je de voortgang. De proeven en de uitgebreide uitleg staan in **AI-knop → Instellingen**. Zie ook [de testresultaten van 7.7](RESULTATEN-7.7.md) en [de eerdere metingen van 7.0](RESULTATEN-7.0.md).

## Zijknop voor spraak en STOP

**Eenmalig** — open **AI → z** in Termux of **AI-knop → Instellingen → Zijknop instellen**. Kies bij **Twee keer drukken → Apps** de vermelding **AI-spraak** met de geluidsgolf. De oude snelkoppeling voor dubbel drukken, vaak de camera, wordt dan vervangen. Via hetzelfde menu zet je die terug. Lang drukken blijft zoals het was.

Ontgrendel de telefoon en open een gewone app. Druk tweemaal kort op de onderste zijknop. Spreek je doel in zodra Android luistert. De spraakdienst kan audio online verwerken. Dit start één opdracht voor AI-knop. Je kunt ook op het microfoontje in de balk tikken. Tijdens het typen krijgt je tekstvak de extra ruimte van het microfoontje.

- Druk tijdens het luisteren of uitvoeren opnieuw dubbel om te stoppen. De roze **STOP** op de balk werkt ook.
- Als je nog tekst aan het schrijven bent, blijft die staan bij dubbel drukken. Gebruik **Ga** om de tekst te versturen.
- De ingang **AI-spraak** accepteert geen ingesproken tekst of andere opdrachten via de startintentie. Alleen de systeemsoftware en bevoegde startschermen kunnen hem openen.
- **AI-knop** opent de gewone app. Het aparte spraakgesprek van ChatGPT kun je via `ai chatgpt` oproepen.

Zonder Bediening opent **AI-spraak** het gewone tekstvak voor één gesproken vraag of het openen van een app. De spraakdienst van Android toont zelf wanneer hij luistert. Spraak is optioneel.

## Eén doel, meerdere stappen

Met ‘Live’ kun je eventueel zelf de bediening kiezen. AI-knop kijkt na elke stap wat er beschikbaar is. Als de actie niets veranderde, kan de assistent een andere route zoeken. Hij houdt bij welke genoemde woorden bij een nieuwe waarneming verschenen of verdwenen. Als je Vensterbeeld hebt gekozen, vergelijkt hij ook opeenvolgende beelden. Een verandering op het scherm bewijst op zichzelf niet dat het doel is bereikt.

Zeg na het koppelen via de **microfoon** bijvoorbeeld ‘Live, zoek een route naar het station, vergelijk de opties en laat de snelste zien’. Je kunt ook **Vraag AI** gebruiken. Vertel welke uitkomst je verwacht en waar je wilt eindigen. De app kan alleen kiezen uit acties die Android voor het actieve venster aanbiedt.

Met **Laat Codex plannen** stuur je alleen de doeltekst naar Codex. Het model stelt een aanpak en maximaal drie appnamen voor of vraagt om aanvullende informatie. AI-knop zoekt die namen op de telefoon op. Bij een onduidelijke of ontbrekende match kies je zelf. Gebruik **Wijzig** om je opdracht aan te vullen. Kijk de appnamen en de volgorde na vóór **Start**. Het advies geeft geen toestemming voor een handeling. Voor simpele lokale opdrachten kun je direct starten.

Bij een opdracht met meerdere apps kun je op de startkaart in één keer akkoord gaan met de gekozen apps en de gewone stappen. **Start zonder beeld** houdt beeld uit voor die opdracht. Bij **Deel + start** kunnen ook persoonlijke gegevens in de geselecteerde vensters zichtbaar zijn. Bij een schrijfopdracht toont de kaart in welke app een leeg veld mag worden ingevuld. STOP beëindigt het taakakkoord. Een onduidelijke bestemming, andere app, gevoelige stap of ontbrekende inhoudelijke keuze kan nog aandacht vragen.

Een extra beperking zoals ‘stuur geen bericht’ laat de oorspronkelijke zoekopdracht staan. Een ingevuld veld op zichzelf bewijst geen zoekresultaat. Bij duidelijke, afzonderlijke schrijfopdrachten naar Samsung Notes kan de agent na je taakakkoord een leeg veld vullen en teruglezen. Een verbod om te schrijven geeft geen schrijfrecht. De agent verzendt de notitie niet.

Bij een uitgebreide opdracht houdt Codex tot zes deeldoelen bij. De balk toont bijvoorbeeld **1/3 doelen**. Bij elk deeldoel verwijst het model naar de schermwaarneming waarin de uitkomst te zien was. Termux controleert het bestaan van die waarneming, de bijbehorende app en de afgesproken eindplek. Het model kan gegevens of je bedoeling verkeerd inschatten. Bij ontbrekend bewijs volgt een hercontrole. Kom je er samen niet uit, dan kun je het doel aanvullen via **Vervolg** of **Praat verder**.

Voor inhoud zoals reistijden kan **Vensterbeeld** nodig zijn. Als beeld nog uitstaat kies je **Deel + start**, **Deel + verder** of **Deel + onthoud** om beelden te delen. De gekozen apps kunnen ook persoonlijke inhoud tonen. Een locatie, het klembord en verborgen schermen worden niet apart opgevraagd.

## Tekst bewerken

Tik in het gewenste gewone tekstvak. Houd **Vraag AI** op de balk ingedrukt of kies **••• → Tekst bewerken**. Je kunt alles selecteren, de selectie of alles kopiëren, plakken, naar het begin of einde gaan en tekst invoegen. Je ziet welke acties het veld ondersteunt. Bij een selectie vervangt invoegen de geselecteerde tekst. Controleer het voorstel. Een wisseling van venster, veld of selectie kan de actie afbreken.

Ook opdrachten als ‘kopieer alles’, ‘plak’ en `typ: Hallo wereld` werken. Een directe opdracht om gewone tekst in te voegen werkt zonder extra tik als de cursor in een geschikt tekstvak staat. Bij vervanging van een selectie of plakken uit het klembord volgt een controle. Vanuit Termux kies je de doelapp en het tekstvak en tik je daarna op **Voorstel**. Dit blijft twee minuten geldig. De lokale editor stuurt geen tekst naar Codex. Android en de doelapp verzorgen kopiëren en plakken. Beveiligde velden en terminals zijn uitgesloten.

Voor een kort concept via de afzonderlijke Live-modus kan Live zelf tekst maken. Controleer de gekozen app, het openen van een nieuwe notitie en de voorgestelde inhoud. Het concept past in één leeg, herkenbaar tekstvak en mag maximaal 350 tekens bevatten. Na het invoegen stopt de taak. De doelapp kan zelf automatisch opslaan. Verzenden doe je zelf.

## Schilderijen en openbare afbeeldingen

Typ **zoek een schilderij op van Vincent van Gogh**. Je ziet het werk met titel, kunstenaar en bron in het antwoordvak. Tik op **Andere** of typ **nog een**. Je kunt ook over het getoonde werk doorvragen. De tekstchat krijgt de beschrijving en de maker mee. De afbeelding zelf gaat bij een museumresultaat niet naar het taalmodel.

**Schilderij**, **tekening** en **kunstwerk** met een kunstenaarsnaam zoeken eerst in de open collectie van het Cleveland Museum of Art. De app controleert het soort werk, de maker, de licentie en de herkomst van de afbeelding. Zo nodig zoekt de koppeling verder bij Wikimedia. De dekking verschilt per kunstenaar. De app kan dus melden dat er geen geverifieerd werk is gevonden.

Bij **vind een foto van een zeearend** gaat het onderwerp naar Wikipedia, Wikimedia Commons en eventueel Openverse. Codex bekijkt openbare voorvertoningen om een geschikte foto te kiezen. De app leest hiervoor geen privéfoto’s of schermbeelden.

Met **Minder bevestigingen** aan start een expliciete openbare beeldzoekvraag direct vanuit de tekstbalk of een ingesproken opdracht. Als deze instelling uitstaat, kun je het onderwerp eerst controleren. Alleen als je de bron aantikt, opent de bronpagina.

Wil je in een browser zoeken, noem die dan expliciet. Bij **zoek in Chrome naar Vincent van Gogh** gebruikt AI-knop de webzoekfunctie van Chrome met de opgegeven tekst. De browser moet die functie ondersteunen.

Ontbreekt de balk met **STOP**? Kies **AI → b** om de Android-instellingen voor **AI-knop • Bediening** te openen. Als Samsung de lijst toont, kies je **Geïnstalleerde apps → AI-knop • Bediening**. Alleen jij kunt die toegang verlenen. De sneltoets verandert geen instelling. De melding bij **AI → s** gaat over het moment van koppelen. Zodra er weer een stap is uitgevoerd zie je de nieuwe status.

## Een voorstel vanuit Termux

1. Tik in de Termux-chat op **AI → v**. Typ bijvoorbeeld ‘Open YouTube en zoek naar origami’. Kleine letters en Enter zijn genoeg. In het Live-veld van AI-knop opent de Ga-toets ook het voorstel. De chat blijft staan. Je kunt ook koppelen met **AI → l** en boven een app **Vraag AI** kiezen. Met **de microfoon** zeg je ‘Live, zoek op YouTube naar origami’.
2. Kijk de appnamen na. De eerste opent bij Start. Kies **Apps wijzigen** om maximaal drie apps te selecteren. Voor uitleg zonder tikken open je zelf de app en kies je in de balk **••• → Meekijken**. Je kunt ook ‘kijk mee’ zeggen.
3. Controleer wat je wilt delen. Tik op **Start** om te beginnen. Met **Vensterbeeld** heet die knop **Deel + start**.

| Wat je ziet | Wat je deelt |
| --- | --- |
| **Direct op je telefoon** | Bij een eenduidige opdracht opent Android de app of de rechtstreekse zoekfunctie. De gekozen app krijgt de zoekterm. Dit gebruikt geen modelvraag. |
| **Alleen knoppen** bij Live | Bij de start van de taak gaan je doel, gekozen appnamen, bekende navigatieknoppen, beschikbare acties en stapresultaten via Termux naar Codex. De telefoon meldt ook welke namen uit je doel exact op de pagina staan. De omringende tekst gaat niet mee. |
| **Vensterbeeld** | Je deelt ook herhaaldelijk beelden en andere knopnamen van het gekozen venster. Privé-inhoud kan zichtbaar zijn. Kies dit uitsluitend voor schermen die je wilt delen. Invoervelden die Android herkenbaar maakt worden afgedekt. Een beschermd venster kan de sessie beëindigen. |

**STOP** stopt bij aanraking. **Pauze** onderbreekt en **Verder** kijkt opnieuw. **De microfoon** pauzeert voor je iets zegt. Tik op de statusbalk om het antwoord op pauze te lezen. Houd de balk ingedrukt om hem te verplaatsen. Je kunt **Opties → Voorlezen** aanzetten voor gesproken uitleg. Een reeds uitgevoerde actie of verzonden vraag kun je niet terughalen. Het toestel vergrendelen stopt de taak.

De assistent gebruikt alleen acties die de app aanbiedt. Hij kijkt na een stap opnieuw en controleert vlak voor een tik de knop en het venster. Een beeld kan helpen iets aan te wijzen. Voor een klik moet ook een toegankelijk element beschikbaar zijn. Een gewone unieke resultaatregel kan meteen openen. De telefoon kan daarna één scherm terug als die regel verdwenen is en de nieuwe pagina geen invoerveld heeft. Voor onbekende knoppen, dubbele namen of andere terugstappen kan **Uitvoeren** nodig blijven. Betalingen, inloggen, versturen en andere gevoelige handelingen hou je zelf in handen. Herkenning is onvolledig en de AI kan zich vergissen. Controleer het resultaat.

Een actieve bedieningsopdracht heeft ruimte voor 100.000 actiepogingen en een afsluitende controle. Na voortgang schuift de tijdgrens van drie minuten op. De controles op herhaling, verkeerde vensters, STOP en afgeschermde inhoud blijven gelden. Meekijken en de korte proeven houden hun eigen grens van drie minuten, 18 beslissingen en 12 actiepogingen. In de eerste acht uur kan de koppeling nieuwe taken starten. Daarna kan alleen de al lopende bedieningsopdracht verder. Bij **Meekijken** wacht de app na een antwoord tot er iets verandert. Er is geen permanente opname. De AI-verbinding gebruikt je Codex-account. Een sessie kan meerdere modelvragen verbruiken.

**Proef met Codex** in de gekoppelde app laat de assistent op drie eigen oefenschermen twee navigatieknoppen vinden. De proef deelt alleen de vaste opdracht en de oefenknoppen. Het voorbeeld gebruikt geen andere apps en geen vensterbeelden.

Bij **Lange proef** schuiven de drie knoppen na iedere tik op. Het resultaat telt pas als alle 24 knoppen in de goede volgorde zijn gebruikt en het laatste scherm is gecontroleerd.

Met **Kleurproef met beeld** oefen je ook beeldherkenning. Tik op **Deel + start** als je de drie oefenschermen met Codex wilt delen. De groene knop krijgt een andere positie. Voor een volgende proef vraagt AI-knop opnieuw je toestemming.

Bij ‘leg uit’ en ‘wijs aan’ kiest Live standaard **Meekijken**. Start dit boven de app waarin je hulp wilt. Met **Uitvoeren** kun je in een bedieningssessie een voorgestelde stap bevestigen. Controleer de tekst van de stap zelf.

## Zelfstandig verdergaan

Geef bij **Live** het einddoel. Je hoeft de route niet te kennen. Probeer bijvoorbeeld ‘Ik wil het uiterlijk van deze app aanpassen. Breng me naar de plek voor kleurinstellingen. Stop zodra je de knop Thema ziet.’ Kies de app waarin je dit wilt proberen. De aanwezige knoppen verschillen per app. In de stand **Alleen knoppen** kan Codex uitsluitend bekende navigatieknoppen en beschikbare acties lezen.

Na elke stap leest AI-knop het scherm opnieuw. Voor die ene taak houdt Termux kort bij welke keuzes Android heeft bevestigd, welke navigatieknoppen erbij kwamen en of de zoekterm op de pagina staat. Bij een verandering vóór de tik vervalt het oude voorstel. Doet een knop niets, dan mag Codex een andere ingang zoeken. Dezelfde keuze blijft op dat scherm geblokkeerd. Ook een route die twee keer op hetzelfde punt eindigt kan een nieuwe aanpak nodig hebben.

Bij ‘stop zodra je Kaart en Details ziet’ gelden de twee herkende knopnamen samen als eindvoorwaarde. In de stand **Alleen knoppen** tellen ontbrekende knoppen niet als bewijs. In de beeldstand beoordeelt het model ook het vensterbeeld. Controleer altijd de uitkomst. Met **STOP** of **Pauze** verdwijnt de tijdelijke stapgeschiedenis uit de koppeling. Na **Verder** beoordeelt de assistent het huidige scherm opnieuw.

Geef een specifieke naam op als je die kent, bijvoorbeeld ‘Open de knop Favorieten. Stop zodra je “Mijn lijst” ziet.’ Zonder vensterbeeld vergelijkt Android maximaal zes uit je opdracht gehaalde namen met losse woorden of koppen op het scherm. Voor een onduidelijke actie kan AI-knop om **Uitvoeren** vragen. In **Meekijken** wijst de assistent alleen aan. Een niet-klikbare kop kan het einddoel aantonen.

## Zelf iets toevoegen

Kies **Vervolg** op het resultaatscherm. Met Minder bevestigingen uit kun je ook **Praat verder** kiezen. Je kunt verwijzen naar de vorige vraag en het getoonde antwoord. Controleer de tekst bij het nieuwe voorstel. Je kunt die weghalen met **Zonder eerdere tekst**. Alleen als je zelf op **Start** of **Deel + start** tikt, kan die eerdere tekst meegaan. Een lang of mogelijk gevoelig antwoord valt weg. De app gebruikt geen eerdere schermbeelden, klikposities of toestemming voor andere apps. Controleer bij elke nieuwe opdracht de geselecteerde apps.

Tijdens een Live-taak kun je op **de microfoon** tikken om te onderbreken. Zeg ‘verder’ om de taak te hervatten. Bij een andere opdracht opent een nieuw voorstel. Voor tekst tik je op de statusbalk en daarna op **Nieuwe aanwijzing**. Met **Nieuw doel** begin je zonder eerdere tekst. **STOP** sluit de taak en de invoer.

## Tempo en proeven

**Tempo snel** is standaard. Als je in één gekozen app bekende knoppen letterlijk benoemt, kan Termux de volgende stap meteen herkennen. Probeer ‘Open Menu en kies Help. Stop zodra je Info ziet.’ Dit werkt alleen als die namen op de juiste schermen staan. Elke volgende tik vereist een unieke, actuele knop en een extra controle in Android. Een veranderend scherm, een dubbele naam of een onduidelijke stap onderbreekt de snelle route. De opdracht kan dan alsnog naar het model gaan. Met **Opties → Tempo rustig** zie je de aanwijzer langer voor een tik.

Bij een complexe opdracht kan het model één tussenstap in een menu voorbereiden. Deze is alleen geldig op het direct volgende scherm in dezelfde app, bij een bevestigde actie en een nieuwe, unieke navigatieknop. Bij veranderingen, **Meekijken** of rustig tempo valt de voorspelling weg. Met vensterbeeld kan de assistent bij een overstap naar een nog niet bekeken app één eenduidige navigatieknop voor een open leesdoel voorbereiden. De telefoon controleert de nieuwe pagina eerst. De voorspelling kan geen tekst invoeren of andere apps openen.

Voor Live kiest de koppeling de beschikbare variant gpt-6.1-terra. Loopt een stap anders dan verwacht, dan krijgt de volgende modelkeuze meer rekentijd. Als je account dit model niet aanbiedt, gebruikt de koppeling de standaardkeuze van Codex. Je gewone chat en de opdracht **Vraag AI** houden hun eigen instellingen.

Met **AI → s** zie je de status van de huidige koppeling. Voor een volledig gemeten taak toont `ai status` ook hoeveel modelantwoorden om nieuwe stappen, wachttijd en beeld gingen. Een voorgestelde stap telt pas mee als actie zodra de telefoon hem heeft uitgevoerd. Na afloop zie je de totale duur en het aantal modelantwoorden. `ai status` splitst de tijd onder meer uit naar scherm lezen, laden, beslissingen, herstel, vragen en pauzes. **Bijgestuurd** geeft aan hoe vaak het model na een afwijking een nieuwe actie heeft gekozen. Op een klein scherm krijgen de uitslag, de tijd en eventuele bijsturing voorrang. Voor alle cijfers kun je in een gewone Termux-shell `ai status` typen. Met Enter ga je vanuit het menu terug naar je chat. Dit overzicht bevat geen schermtekst of beeld.

Open **Proef met Codex** in de gekoppelde app en kies een variant.

- **Snelle proef** volgt de genoemde knoppen op de telefoon. Op de drie oefenschermen kan dat geheel zonder modelvraag.
- **Proef met Codex** gebruikt het model voor de eerste keuze. De telefoon controleert de volgende stap zodra het volgende scherm klaar is.
- **Omwegproef** geeft Codex alleen het doel om de kleurinstellingen te vinden. In het tweede menu doet de eerste ingang niets. De assistent moet een andere ingang vinden en stoppen wanneer Thema in beeld komt. Drie tikken, zonder beeld.
- **Kleurproef met beeld** gebruikt na **Deel + start** het model voor de vensterbeelden. De andere proeven gebruiken geen beelden.

De tijd op het resultaat begint wanneer de taak start. Het openen van de app en wachten op jouw toestemming vallen erbuiten. De tijd in Termux bij een beurt is alleen de beslisduur. De knop **STOP** reageert bij het aanraken, ook met Tempo snel. Een tik, zoekactie of modelvraag die al is verstuurd, kun je niet terughalen.

## Directe taken

Kies **de microfoon** en zeg ‘zoek op YouTube naar origami’. Je kunt hetzelfde typen via **Vraag AI**. Als je via **••• → Snelle taak** gaat, controleer je de app en de zoekterm en tik je op **Start**.

- **Pauze** onderbreekt de taak. **Verder** hervat de controle. **Wijzig** laat je het doel aanpassen.
- **De microfoon** pauzeert de taak voor een nieuwe gesproken opdracht. Zijn er twee gelijke knoppen, kies dan **Andere** of zeg ‘nee, die andere’. De aanwijzer laat de keuze zien.
- **STOP** beëindigt de taak en wist volgende stappen. Een tik, beweging, zoekopdracht of vraag die al is verstuurd, kun je niet terughalen. Het scherm vergrendelen stopt de taak ook.

Probeer ‘vind de knop Help’ in een gewone app. De assistent controleert zichtbare knoppen, scrolt zo nodig maximaal drie keer en wijst een gevonden knop aan. ‘Ga in YouTube naar Bibliotheek’ vraagt om een tik op een herkenbare navigatieknop. De precieze knoppen verschillen per app en versie. Een taak duurt maximaal 45 seconden.

Bij een zoekopdracht probeert AI-knop de zoekfunctie van de gekozen app te openen. Als dat niet lukt zoekt hij in het venster naar een zoekknop en een herkenbaar leeg zoekveld. Bij een herkenbaar zoekveld probeert AI-knop ook de zoektoets als Android die aanbiedt. Verschijnt de zoekterm niet of kan de assistent het scherm niet meer controleren, dan stopt hij. Controleer altijd de resultaten.

## Vanuit Termux

Tik tijdens de chat op **AI → a** om een doel te typen. Met **AI → o** open je een app of een instellingenpaneel. Je kunt ook opdrachten typen zoals ‘zoek op YouTube naar origami’. Gebruik kleine letters voor de sneltoetsen. Een lege Enter sluit het menu. Deze opdrachten werken ook in een gewone Termux-shell.

| Opdracht | Wat er gebeurt |
| --- | --- |
| `ai open insta` | Start de app via het Android-starticoon. |
| `ai apps` | Zoekt in de lokale applijst. Gebruik een deel van de naam om te filteren. |
| `ai controleer insta` | Controleert de bestemming zonder een app te openen. |
| `ai wifi` | Opent het wifi-paneel. Je past de instelling zelf aan. |
| `ai taak zoek op YouTube naar origami` | Stuurt het doel naar AI-knop voor controle en Start. |
| `ai vind de knop Help` | Open de doelapp en tik op Voorstel om de knop te zoeken. |
| `ai recente apps` | Zet een voorstel klaar om de appwisselaar te openen. |
| `ai veeg omhoog 2x` | Zet twee bewegingen klaar. Kies in de doelapp Voorstel en Start. |
| `ai tik op Zoeken` | Laat je een tik op de zichtbare knop controleren. |
| `ai live open YouTube en zoek naar origami` | Koppelt en zet je Live-doel klaar voor controle. |
| `ai v` | Opent Live met een invoerveld. |
| `ai proeflive` | Start de ingebouwde proef bij een nieuwe koppeling. |
| `ai snelproef` | Start bij een nieuwe koppeling de snelle proef zonder beelden. |
| `ai ketenproef` | Start de ingebouwde proef met 24 stappen bij een nieuwe koppeling. |
| `ai omwegproef` | Start bij een nieuwe koppeling de oefening met een geblokkeerde ingang. |
| `ai kleurproef` | Opent bij een nieuwe koppeling de uitleg voor de beeldproef. |
| `ai status` | Toont de status van de koppeling op de achtergrond. |
| `ai zijknop` | Opent het Samsung-menu voor dubbel drukken. |
| `ai live` | Koppelt Codex en laat je acht uur lang nieuwe opdrachten starten. |

## Automatisch bijwerken

Vanaf 6.7 kan AI-knop zichzelf bijwerken via de actieve Termux-koppeling. Bij de overstap vanaf 6.6 open je de nieuwste ondertekende APK in Downloads en kies je **Bijwerken**. Zet bij de installatiebron **AI-knop** de schakelaar aan als je automatische updates wilt. Je kunt dit altijd terugdraaien via **Meer instellingen en uitleg → Updates** en in Android. Bij een blokkade van Android blijft de huidige versie werken.

De ontwikkelopdracht `cd ~/ai-knop && python release.py` bouwt de app en draait de volledige testreeks. Alleen een geslaagde release wordt aangeboden via het afgeschermde Termux-bestand. De app controleert de pakketnaam, ondertekening, hogere versie en rechten opnieuw. De verbinding wacht op een rustig moment. Bij een lopende taak of een open invoervak wordt de installatie uitgesteld. Android beslist of je nog moet bevestigen. Na afwijzing volgt voor dezelfde versie geen automatische herhaling. Met **AI → u** kun je het handmatige updatescherm openen.

## Codex en privacy

Kies in Termux **AI → l** om te koppelen. Een kleine letter l werkt. Bij **Codex verbonden** kun je een vrijer doel formuleren, bijvoorbeeld ‘Ik wil op YouTube de zoekresultaten voor origami bekijken’. Tik op **Taak**, bekijk de zin en tik op **Stuur**. Het model ontvangt de opdracht, zonder scherminhoud of applijst. Het mag een zoekactie, het vinden van een knop of een navigatiestap voorstellen. De app controleert het plan lokaal. Bekijk de voorgestelde taak voor **Start**. Kies **Koppeling sluiten** om de sessie te stoppen.

Voor een losse vraag zonder bediening kies je **••• → Vraag AI**. Controleer het voorbeeld voordat je iets verstuurt. Je kunt bekende knopnamen, een eigen screenshot of maximaal drie losse beelden van een video toevoegen. Audio uit een video gaat niet mee. Met **Vraag door** krijgt Codex ook de vorige vraag en het laatste antwoord. Modelgebruik kan meetellen voor je Codex-abonnement.

Een expliciete opdracht zoals ‘open Insta’ gaat naar de lokale bediening. De Android-spraakdienst kan audio online verwerken. De gekozen app kan je zoekterm verwerken. Gebruik geen wachtwoorden, pincodes, financiële gegevens of privéberichten. Er is geen permanente scherm- of microfoonopname.

## Technische controle

Voor een snelle controle van de Python-logica zonder telefoon, Android-SDK of modelverbinding kun je vanuit de hoofdmap van de repository `python tools/check_offline.py` uitvoeren. Deze selectie draait in een tijdelijke kopie met fictieve gegevens. Een geslaagde controle vervangt geen Android-build of test op de telefoon.

Termux bewaart de index met namen van starticonen in ~/.cache/ai-knop/namen.json. De launcher controleert vóór de start of het gekozen starticoon nog bestaat. De balk gebruikt lokaal de knoppen die Android toegankelijk maakt. Niet iedere app geeft deze gegevens door. Voor een AI-vraag gebruikt ~/.local/share/ai/model_link.py een tijdelijk privébestand. Bij koppeling verwijdert Termux de bestandsnaam. De beide processen werken met hun geopende bestand. Termux wacht op een schrijfsignaal voor dat ene bestand. Als dat ontbreekt, controleert Termux met korte tussenpozen of er een bericht is. Zie de [testresultaten van de Termux-koppeling](RESULTATEN-TERMUX.md).

Voer in deze map de volgende opdrachten uit om te bouwen en te testen.

    sh build.sh
    sh test.sh
    python tests/check_roundtrip.py --compare

De testreeks gebruikt een afzonderlijke terminal en nagebootste schermen. De test voor de telefoonknop vraagt op deze Samsung het echte starticoon van Instagram op en vervangt de uiteindelijke start door een test. De volgende modeltests zijn optioneel. Ze gebruiken uitsluitend testzinnen en voor de beeldtests gegenereerde kleurvlakken en oefenknoppen.

    python tests/check_plan.py --live-test
    python tests/check_model.py --live-test
    python tests/check_images.py --live-test
    python tests/check_live.py --model
    python tests/check_replan.py --model
    python tests/check_context.py --model
    python tests/check_live_runner.py --detour --real
    python tests/check_live_cancel.py --model
    python tests/check_computer_use.py --model
    python tests/check_search_journey.py --model
    python tests/check_inline.py --model
    python tests/check_shell.py --model
    python tests/check_outcome.py --real 2
    python tests/live_eyes_model.py
    python tests/live_color_model.py
    python tests/check_live_runner.py --journey

De volgende opdrachten openen op de telefoon het besloten oefenscherm van AI-knop. Elke meting start bij een nieuwe koppeling. Sluit een eerdere koppeling eerst via AI-knop. De tweede meting gebruikt bij de eerste stap een modelvraag. De derde laat het model de route bepalen.

    python tests/check_extreme.py --model
    python tests/check_extreme.py --model --choice
    python tests/check_long_task.py
    python tests/check_live_runner.py --itinerary
    python tests/phone_trial.py --start --chain
    python tests/phone_trial.py --start --fast
    python tests/phone_trial.py --start
    python tests/phone_trial.py --start --detour
