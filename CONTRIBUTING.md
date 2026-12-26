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

### Real-model completion benchmark

From the repository root on your authenticated Termux installation:

```sh
python tools/benchmark_live.py --live --runs 3 --compare
```

This opt-in benchmark consumes model allowance. It uses synthetic app observations,
not your real apps, accounts or messages. It alternates model-only and accelerated
journeys on the same fixtures, checks the exact action and target on every turn,
and reports correct model-decision median/p95 separately from local choices. A
failed case stops immediately; it cannot inflate the successful latency figures.
A missing or incompatible Codex installation or authentication failure gives
zero completed rounds and a nonzero exit status, not a measured speedup.
Use the offline tests for protocol correctness; real-device timing and visual
evidence still require your Android device.
