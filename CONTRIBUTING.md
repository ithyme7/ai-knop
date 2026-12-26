# Samenwerken aan AI-knop

Iedereen kan de openbare broncode lezen. Werk in een eigen fork of gebruik een branch als je schrijftoegang hebt. Houd persoonlijke schermen, logs en installatiebestanden buiten Git. Deel nooit een sessie, token of ondertekenbestand in een prompt.

## Kleine, controleerbare wijzigingen

Maak per taak een eigen branch op basis van de actuele `main`. Geef elke assistent een eigen werkmap of worktree. Zo kunnen modellen tegelijk werken zonder elkaars wijzigingen te overschrijven.

```sh
git fetch origin main
git switch -c fix/korte-omschrijving origin/main
python3 tools/check.py
git status --short
```

Voeg alleen de bedoelde bestanden toe. Maak een commit met de reden voor de wijziging, push je eigen branch en open daarna een pull request naar `main`. Schrijf erbij wat misging, welke test dit reproduceert, wat je hebt uitgevoerd en wat op een echt toestel nog onbekend is. Beschrijf bij snelheidsclaims het aantal proeven, de duur en het aantal modelaanvragen.

## Wat de tests moeten bewaken

- Een wisseling van app, venster of controle maakt een oude keuze ongeldig. Controleer het doel opnieuw vlak voor uitvoering.
- Houd een verzonden actie en de controle op het resultaat uit elkaar. Een geaccepteerde tik bewijst niet dat de bestemming is bereikt.
- Na STOP, pauze of verlies van toegang mogen late antwoorden geen beweging starten. Houd de keuze van de gebruiker over schermdeling en appbereik intact.
- Gebruik verzonnen documenten en beelden in tests. Meet met aantallen en tijden. Bewaar geen persoonlijke tekst, echte opnamen, koppelsleutels of lokale sessiebestanden in Git.
- De tijdelijke testmap scheidt ontwikkelbestanden van de installatie. Voer onbekende code uit in een eigen geïsoleerde omgeving. Het testscript is geen beveiligde sandbox.

Voor een wijziging in Android of het protocol is de extra proef met `--android-jar` nuttig. `ai-knop/test.sh` en optionele model- en telefoontests in de handleiding hebben aanvullende afhankelijkheden. Die vallen buiten het standaardcommando.

## Modelrondes meten zonder giswerk

Gebruik de snelle geïsoleerde controles als je aan de tekst- of modelroute werkt:

```sh
python tools/check_offline.py --list
python tools/check_offline.py --only inline shell_recovery runtime warm_model catalog_pages
python tools/check_offline.py --timings
python tools/check_offline.py --java --jobs 3 --timings
python ai-knop/tests/check_typed_numbers.py --benchmark
python ai-knop/tests/check_link_codec.py --benchmark
python tools/benchmark_model_pipeline.py --iterations 40 --repeats 3 --format json
```

Deze tests starten geen echte modelaanvraag en gebruiken geen persoonlijke schermen.
Een warm verbindingstest gebruikt wel een lokaal gesimuleerd App Server-proces. De
benchmark rapporteert geïsoleerde CPU-kosten en UTF-8-berichtgroottes, niet de tijd
die de provider nodig heeft om na te denken. Bewaar geen opdrachtteksten in metingen.

### Controle op een echt toestel vóór een release

1. Bouw de APK en installeer de bijbehorende Termux-code op een testtoestel. Gebruik
   dezelfde modelvoorkeur, account, netwerk en instellingen voor de oude en nieuwe versie.
2. Vergelijk koude en warme tekstvragen, eerst zonder hulpmiddel en daarna met dezelfde
   onschadelijke standaardcontrole. Noteer minimaal tien proeven per situatie, inclusief
   mediaan, p95, aantal mislukte antwoorden en aantal herstelpogingen.
3. Herhaal met een lange tekst met voorloopnullen, Unicode en een lang eerder bericht.
   Controleer bij een contextcompactie of de volledige oorspronkelijke inhoud weer wordt
   overgedragen. Een stabiel modelbericht mag naar eerder ontvangen inhoud verwijzen,
   maar een nieuw gesprek of gewijzigde context moet de exacte inhoud terugkrijgen.
4. Vergelijk een goedgekeurde langere schermtaak met dezelfde zichtbare resultaten.
   Test STOP tijdens opstarten, een modelbeurt en een bevestigingsvraag. Controleer dat
   geen actie wordt herhaald of voortgezet na STOP.
5. Lees de numerieke regels `modelronde` en `modeltransport` in Termux: startup, totaal,
   bytes, warme verbinding, lokale encode/decode-kosten en tijd in de pipe-wacht.
   Pipe-wacht omvat onder andere netwerk, provider en buffering; noem dit niet uitsluitend
   inferentietijd. Een lagere bytehoeveelheid is geen bewijs van gelijkblijvende intelligentie:
   vergelijk ook de juistheid en volledigheid van de resultaten.

De editorhint bevat slechts één aanwezigheidsbyte. Er wordt vóór de daadwerkelijke
vraag geen tekst, beeld, taak, modelthread of inferentie verstuurd. De tijdelijke
verbinding en eventuele voorbereide catalogus blijven aan de huidige koppeling gebonden.


### Transport en lange opdrachten

- De optionele Android-watcher luistert alleen op de al geopende, private linkdescriptor.
  Een wake-up vervangt geen enkele slotcontrole: lengte, CRC, linkkey, volgnummer,
  deadline, taak-ID en actuele schermkeuze blijven gelden. De bestaande polltimer
  blijft altijd als terugvalroute beschikbaar. Test de echte FileObserver op het
  toestel: de JVM-fixture gebruikt gecontroleerde Android-stubs, geen vendor-kernel.
- Gewone lange getallen met voorloopnullen en andere geldige afdrukbare Unicode
  worden als tekst bewaard, zonder numerieke conversie. De limiet is 100.000
  UTF-16-eenheden; bestaande normalisatie van tabs en regelafbrekingen blijft.
  Expliciete codes, sleutels en contextuele persoonlijke identificatienummers
  blijven lokaal. Geen wijziging aan modelvoorkeur, redeneerinstelling of actierechten.
- Een grote ongewijzigde Live-brief kan binnen dezelfde taak zijn UTF-8-body
  hergebruiken. Elk verzoek krijgt een nieuw volgnummer en CRC; STOP, een nieuwe
  taak of het sluiten van de koppeling verwijdert het hergebruikte materiaal.
  Nieuwe schermopties, appbereik, actiebewijs en gewijzigde invoer worden opnieuw
  gecontroleerd. De Java- en Python-benchmarks meten alleen lokale bewerkingen;
  een APK-build, echte modelroundtrips en apparaatproeven blijven vóór release vereist.
- `--jobs` gebruikt aparte tijdelijke projectbomen en HOME-mappen per suite.
  Houd het aantal gelijktijdige proeven bescheiden op een telefoon; meet
  benchmarks afzonderlijk en gebruik standaard geen timingdrempel voor correctness.
