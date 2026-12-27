# Onafhankelijke eindcontrole (11.9, experimenteel)

Deze PR levert een **passieve, losse verifier**. Geen productieaanroep, nieuwe
modelronde, gewijzigde prompt, Android-handeling, APK-wijziging of nieuwe opslag.
De bestaande uitvoering blijft de referentie. De code zegt alleen wat de
beschikbare bewijzen wel/niet aantonen.

## Wat de bestaande gegevens werkelijk betekenen

| Bron op 11.9 | Wel beschikbaar | Niet bewezen |
| --- | --- | --- |
| `LiveAgent.java`, `LiveScreen.java`, `live_brain.observation()` | Een na `sameWindow` gecontroleerde geselecteerde app, run-ID en beurt op de wire, toegestane opties, beperkt letterlijk zichtbaar doelwoord, optionele koppen, laadstatus, zoektermstatus en vorige ontvangstmelding | Stabiele algemene pagina-/tabidentiteit, volledige tekst, aanbieders met hun prijzen, de semantische betekenis van elke knop |
| `live_progress.Progress` | Verschil tussen voorgestelde stap en Android-ontvangstmelding; korte trail, geweigerde/stale keuze, doelwoorden | Een geaccepteerde tik is geen gegarandeerd eindresultaat; beeldhashes zijn geen inhoudsbewijs |
| `live_supervisor.Task`, `live_objectives.Objectives` | Deelvragen en bewijsverwijzingen, app-/zoek-/invoerveldsignalen, technische plausibiliteitscontrole | Modelselectie van deeldoelen, bewijsbeurt of eindantwoord is geen onafhankelijke inhoudscontrole; een zichtbaar woord bewijst geen prijs |
| `live_trace.outcome()`, `RunSignals.java` | Privacyvriendelijke numerieke meting met status, bron, gaten en bv. EXACT (33), ACTIVE (36), PROVEN (39), INFER (38); anonieme appslots | Geen run-ID, appnaam, veld-ID, gelezen tekst, prijzen of inhoud van het antwoord in de bewaarde trace |
| `LiveAgent.verifyWrite()` | Android leest tweemaal exact dezelfde tekst terug in het originele veld/venster, controleert pakket, hints, target en geen hinttekst | Geen algemeen gekoppeld veld-ID of tekstvergelijking in de bestaande Termux-waarneming; de numerieke eindmelding alleen kan de gevraagde exacte tekst niet onafhankelijk koppelen |

`adapt_android_observation(run_id, request)` leest alleen een **reeds
gevalideerde** genormaliseerde request uit `live_brain.observation()`. Het
gebruikt de actieve geselecteerde app en beurt, behandelt een stale receipt als
vervallen vorige waarneming en maakt van labels, snapshots of zoektext geen
semantische feiten. Een voorgrondbewijs betekent dat de app ten tijde van die
waarneming vooraan stond, niet dat een nieuwe startactie noodzakelijk was.

`adapt_direct_app_receipt(run_id, selected_apps, trace)` gebruikt bij een
directe start uitsluitend de bestaande numerieke ACTIVE → PROVEN-eindmelding:
directe run, succesvolle status, toestelbron, bekende meting, geen meetgaten,
positief aantal stappen, één geselecteerde app en bijbehorende slot 0. De
ontvangst vormt één zelfstandige waarneming. **De caller moet in het live
geheugen de receipt werkelijk aan dezelfde taak verbinden.** Een willekeurig
geopend oud tracebestand kan die verbinding niet leveren en mag niet gebruikt
worden. De adapter opent zelf geen enkel bestand.

## Contract en vertrouwen

`verify(criteria, observations, task_id=..., allowed_apps=..., presented=...,
end_app=..., ordered=...)` geeft `deeldoelen` (in inputvolgorde) en `taak`.
Elke uitkomst heeft alleen `oordeel` (bevestigd/weerlegd/onbekend), een korte
vaste reden en `bewijs` met stap en herkomst. Geen schermtekst, prijs,
appnaam, veld-ID, doeltekst, pixels of coördinaten in het resultaat. Een
ongeldig antwoord kan structureel weerlegd zijn (bijv. dubbele aanbieder,
prijsgrens/sortering); dan is geen Android-bewijs nodig, omdat de structuur van
het te controleren antwoord zelf onjuist is. Geen bewijs voor een verder
plausibel antwoord betekent onbekend.

De criteria moeten uit het **oorspronkelijke gebruikersdoel** komen, niet uit
een vervangend modelplan. De caller stelt ze bij aanvang vast. Er is bewust
geen natuurlijke-taalparser, individuele opdrachtenwoordenlijst of automatische
modelcriteria-generatie toegevoegd. Ondersteunde structuren:

- `offers`: app (optioneel), count, currency, unit, max_price (decimale
  tekenreeks), optioneel inclusive en sort (ascending/none). `presented` is een
  mapping van criteriumindex naar het daadwerkelijk getoonde antwoord;
  het antwoord levert zelf geen bewijs. De evaluator vergelijkt de rijen met
  onafhankelijk geobserveerde prijzen en controleert uniekheid, maximumprijs
  en volgorde. Eén bronpagina mag alle drie de aanbieders bevatten.
- `destination`: app en exacte bestemmingsidentiteit.
- `exact_text`: app, veldidentiteit en exacte gevraagde tekst.
- `app_start`: app die aantoonbaar vooraan staat.
- Optioneel eindapp en strikt oplopende bewijsvolgorde. Als de waarnemingen
  die volgorde niet aantonen blijft de hele taak onbekend; bewijsvolgorde
  bewijst niet automatisch uitvoeringsvolgorde.

Waarnemingen zijn taakgebonden enveloppen met `task_id`, positieve unieke
`step`, `source`, `kind`. Alleen de geauthenticeerde observatiecaller mag
`android` leveren; `structured` is een **synthetisch/toekomstig** vertrouwd
extractiekanaal, niet een bestaand Android-veld en niet een modeluitvoer.
Vertrouwen wordt aan de transportgrens bepaald, nooit aan de string `source`
in willekeurige schermtekst of een modelantwoord. De functie zelf is geen
authenticatielaag.

Een `screen`-waarneming heeft app, fresh, view, loading; alleen een
expliciete resultatenweergave die niet laadt kan prijsbewijs geven. In de
synthetische testvorm bevat die tevens een stabiele `page_key`, `offers`
(rijen provider, price, currency, unit) en eventueel `complete_snapshot`.
Eenzelfde bron kan een eerdere prijs vervangen. Een complete snapshot
vervangt de eerdere paginarijen; een gedeeltelijk scrollsegment niet.
Tegenspraak tussen verschillende bronnen is onbekend; herhaalde aanbieders
worden niet dubbel geteld. De caller moet betrouwbare aanbiederidentiteiten
en bronidentiteiten aanleveren; enkel hoofdletters/witruimte/NFC worden
genormaliseerd, geen gok over aliassen of wisselkoersen.

Een bestemming vereist een als bestemming geclassificeerde verse waarneming,
niet een menulabel. Tekst vereist expliciete volledige en geverifieerde
teruglezing van het exacte veld; accent-/spatieverschillen zijn echte
verschillen. Het voorbeeldschema `destination` en `readbacks` (field, text,
complete, verified) is **niet** reeds beschikbaar op de wire van 11.9.

De replay bewaart geldig historisch bewijs binnen dezelfde run. Identieke
retransmissies tellen niet dubbel, botsingen of gaten maken verdere bevestiging
onzeker, een stale melding kan de vorige waarneming intrekken. STOP is
definitief voor dezelfde taak, pauze/verbindingsverlies vereist een expliciete
hervatting en trekt actuele voorgrond-/bestemmingskennis in. Een ingetrokken
toestemming wist eerdere bewijzen; opnieuw toestemming geven herstelt ze
niet. Een beeld buiten gekozen apps bewijst niets. Andere taak-ID's tellen
nooit mee. Lifecycle-events zijn in deze vorm adapterinput, niet extra
bestaande wirevelden; nummering moet bij integratie de hele relevante
geauthenticeerde gebeurtenisstroom omvatten, niet alleen modelbeslisbeurten.

## Testresultaten

Vanaf de root:

```sh
python -B ai-knop/tests/check_outcome_verifier.py
python -B tools/check_offline.py
```

De nieuwe suite draait ook automatisch mee in `check_offline.py`.
74 inhoudelijk verschillende deterministische synthetische gevallen (de
gevraagde 50, plus 24 regressies). Geen model, account, privélog, telefoon of
netwerk nodig. Tabel per **deeldoel**; de runner geeft dezelfde tabel voor
hele taken en controleert de exacte bewijsrefs per deeldoel, plus specifieke
STOP-, gap- en intrekkingsbewijzen op taakniveau.

| Groep | Gevallen | Onterecht bevestigd | Gemist bevestigd | Terecht onbekend | Onterecht onbekend | Overige fout |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Prijzen | 12 | 0 | 0 | 4 | 0 | 0 |
| Navigatie | 10 | 0 | 0 | 7 | 0 | 0 |
| Verandering | 8 | 0 | 0 | 3 | 0 | 0 |
| Tekst/app | 8 | 0 | 0 | 3 | 0 | 0 |
| Lifecycle | 7 | 0 | 0 | 4 | 0 | 0 |
| Onvertrouwde bron | 5 | 0 | 0 | 4 | 0 | 0 |
| Extra | 24 | 0 | 0 | 17 | 0 | 0 |

De negatieve controle die altijd onbekend antwoordt mist 21 bevestigingen
en maakt 34 onterecht onbekende deeldoeloordelen. 74/74 gevallen slagen.
De offline-suite telt 59 controles. Op deze host faalt de bestaande
`shell`-test met de standaard runtime doordat `sh` niet naast Python staat;
systeem-Python alleen mist op diezelfde plek `python`. Met een tijdelijke
bin-map die `python`, `python3`, `sh` en `sleep` naar de systeemtools linkt,
slagen alle 59 zonder repositorywijziging aan de shellcode. Reproduceerbaar:

```sh
tmp=$(mktemp -d)
mkdir "$tmp/bin"
ln -s /usr/bin/python3 "$tmp/bin/python"
ln -s /usr/bin/python3 "$tmp/bin/python3"
ln -s /usr/bin/sh "$tmp/bin/sh"
ln -s /usr/bin/sleep "$tmp/bin/sleep"
PATH="$tmp/bin:$PATH" python -B tools/check_offline.py
rc=$?
rm -rf "$tmp"
exit "$rc"
```

## Integratievoorstel (niet uitgevoerd)

1. Maak bij taakstart criteria expliciet vanuit het oorspronkelijke doel,
   laat onduidelijke criteria onbekend; accepteer geen hergeschreven doel
   of door de huidige planner zelf toegekende bewijzen als waarheid.
2. Sluit een schaduw-observer aan **na** bestaande Android-validatie, bind
   run-ID/step/slot aan het actieve taakgeheugen en bewaar niets op schijf.
   Vergelijk passief en lokaal de onafhankelijke uitkomst met de huidige
   eindmelding. Geef de planner geen feedback; voer of blokkeer niets.
3. Breid later, na expliciet privacyontwerp en review, het vertrouwde
   observatiekanaal uit met stabiele bron-/veldidentiteit, verse
   resultaatrijen met eenheden, volledige/onvolledige status, ingetrokken
   toestemming en geauthenticeerde lifecyclevolgorde. Onderzoek of een
   lokale, taakgebonden vergelijkingsreceipt in plaats van ruwe tekst kan
   volstaan. Laat onbekende bronkwaliteit, gemiste waarnemingen en
   dynamische pagina's expliciet onbekend.
4. Meet op een toestel met synthetische apps/webpagina's of de bestaande
   signalen en de nieuwe extractor daadwerkelijk de aannames dragen.

Niet bewezen: end-to-end werking op een S24 Ultra, herkenning van echte
prijzen uit pixels/DOM, identiteit van echte aanbieders, volledige
dekking van dynamische websites, correcte natuurlijke-taalcriteriakeuze,
of daadwerkelijk verbeterde voltooiingspercentages/snelheid. De 74 tests
bewijzen alleen de beschreven beslislogica en de beperkte adapters.
