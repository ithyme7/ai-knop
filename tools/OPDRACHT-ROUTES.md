# Jarvis leert menuroutes vanaf een lege kaart

Maak een eigen branch `feat/learned-menu-routes` vanaf `origin/experiment/menu-index` in [ithyme7/ai-knop](https://github.com/ithyme7/ai-knop). Noteer de begincommit. Werk toe naar een concept-PR tegen `experiment/menu-index`. Richt op circa 50 inhoudelijke, afzonderlijk controleerbare commits. Hoeveel je echt nodig hebt hangt af van de implementatie. Splits geen wijzigingen op om het aantal te halen.

## Doel

Kan Jarvis na succesvolle taken zelf een bruikbare omweg leren en bij een volgende opdracht modelbeslissingen besparen? [De huidige proef](MENU-INDEX.md) krijgt twee bekende voorbeeldroutes cadeau. Vervang die aanname in een nieuwe vergelijking door echte leermomenten in een simulator. De bestaande proef blijft als referentie intact.

Je hebt alleen Git nodig. Bouw eerst een los te testen kandidaat in `tools/` met een pure Java 8-component voor de Android-kant als dat zinvol is. Beschrijf de koppeling met Android en Termux. De beheerder van het toestel doet de integratie en echte toestelmetingen. Laat de actieve uitvoerder, APK, modelinstellingen, rechten, appversie en `main` ongemoeid. Geen test op echte accounts of telefoon nodig.

## Werkverdeling voor ongeveer 50 commits

1. **10 voor waarneming en herkomst.** Bestudeer `ai-knop/MenuMemory.java`, `MenuStore.java`, `LiveScreen.java`, `termux/live_verified.py` en `tools/menu_index.py`. Haal per stap alleen herkende navigatieknoppen uit de waarneming. De vertrouwde Android-kant bepaalt de app en het profiel. Gebruik een lokale scheiding per app en profiel, ook bij identieke appnamen. Een vensternummer is alleen tijdens een taak bruikbaar. Weiger hergebruik bij ontbrekende herkomst of een onbekende versie. Geen app-ID naar het model.
2. **12 voor leren en bewaren.** Begin leeg. Verwerk gebeurtenissen in tijdsvolgorde. Vereis een uitgevoerde stap, een aantoonbaar veranderd scherm en een afzonderlijk bevestigde einduitkomst voordat kennis beschikbaar wordt voor een latere taak. Controleer of de stap daadwerkelijk bijdroeg. Verwerp omwegen die tijdens herstel zijn teruggedraaid. Maak opslaan atomair en bestand tegen dubbele ontvangst, herstart, verlopen gegevens en beschadiging. Respecteer de bestaande grens van zeven dagen, wissen en uitschakelen. Bewaar alleen lokale codes uit een gesloten woordenlijst, zonder vrije tekst, opdrachten, screenshots, coördinaten of inhoud van apps.
3. **10 voor selectie en herstel.** Geef hoogstens twee passende routes met maximaal twee voorwaardelijke vervolgstappen en een samenvatting van maximaal 384 UTF-8-bytes. Meet ook de extra ruimte van instructie en schema. Codex kiest expliciet of een route bij het doel past. Controleer op elk echt waargenomen scherm de app, het venster, de vorige actie, de unieke bestemming en een tweede uniek herkenningspunt. Bij twijfel vervalt het pad en krijgt de planner het actuele scherm. Geen automatische schrijfacties, bevestigingen, nieuwe gebruikerskeuzes of bewezenverklaring op basis van geheugen.
4. **10 voor tegenproeven.** Wissel volgorde, labels en applicatieversies. Test gelijke schermen met een ander doel, twee apps met dezelfde naam, twee profielen, ontbrekende herkenningspunten, onverwachte inhoud, vroeg zichtbaar resultaat, vertraagde ontvangst, ingetrokken toestemming, wissen tijdens een taak en STOP op ieder onderbrekingspunt. Eis nul extra acties na STOP, nul gebruik in de verkeerde app en nul onterecht afgeronde taken. Controleer ook wat er op schijf, in logs en in de modelvraag terechtkomt.
5. **8 voor onafhankelijke metingen en oplevering.** Vergelijk dezelfde taken zonder kaart, met een lege kaart, na geslaagde oefentaken en bij onbekende of gewijzigde routes. Gebruik een vaste seed en apart gehouden testgevallen. Houd de beoordelaar en toekomstige schermen buiten de planner én de opslag. Gebruik meerdere menu's en minstens 100 reproduceerbare scenario's. Meet succes, onjuiste tikken, terugval, aantal plannerverzoeken, lokale p50 en p95, opslag en bytes naar de planner. Toon de leerkosten en regressies per soort taak. Herhaal de schaalproef met 100.000 ongerelateerde overgangen.

## Oplevering

Lever één offline testcommando voor alle nieuwe controles, reproduceerbare testdata zonder privégegevens, een voor/na-tabel en een korte uitleg van de resterende integratiestappen. Voer ook onderstaande controles uit vanuit de projectmap.

```sh
python tools/test_menu_index.py
python tools/test_menu_index.py --scale
python tools/test_menus.py
python tools/check_offline.py
```

Houd gesimuleerde plannerverzoeken, echte modelaanroepen en Android-metingen gescheiden. Meld ontbrekende afhankelijkheden en niet uitgevoerde proeven. Push je eigen branch, vermeld de commit-ID en lever de link naar de concept-PR als je die kunt aanmaken. Laat de integratie en release aan de beheerder.
