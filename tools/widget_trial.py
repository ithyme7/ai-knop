"""Verify event receipts from an opt-in detached Android Button trial."""
import argparse
import json
import os
import re
import subprocess as sp
from table_trial import on_device, require

NAMES = ("Menu", "Overzicht", "Ontdekken", "Bibliotheek", "Verkennen", "Kaart",
         "Collecties", "Informatie", "Bekijk alles", "Help", "Meer opties", "Eén scherm terug", "Wacht")
WORDS = ("Taal", "Thema", "Weergave")


def tag(version):
    require(version >= 75, "AI-knop 11.5 vereist")
    return "AICHECKU "


def transition(route, detour, state, button):
    # Independent verifier. Only a native button event can produce a receipt.
    if button == 12:
        return state
    if state >= 5:
        require(button == 11)
        return state-5
    depth = detour if state == 4 else state
    if button == 11:
        require(state > 0)
        return detour if state == 4 else state-1
    require(depth < 3)
    if detour and state == detour:
        require(button in (9, 10))
        return 4 if button == 10 else state+5
    require(button == 9 or 3*depth <= button < 3*depth+3)
    return depth+1 if button == route[depth] else state+5


def parse(data, header):
    require(data.startswith(header) and len(data) <= 17408)
    if not data.endswith("\n"):
        return
    lines = data[len(header):].splitlines()
    if not lines or lines[-1].split(" ")[0] in ("active", "route", "press", "finish"):
        return
    records = []
    end = 0
    for line in lines:
        require(re.fullmatch(r"[a-z]{2,14}(?: [0-9]{1,8}){1,11} 0", line))
        kind, *numbers = line.split()
        ms = int(numbers[-2])
        require(end <= ms <= 90000)
        end = ms
        records.append((kind, list(map(int, numbers[:-2]))))
    status, empty = records.pop()
    require(not empty and status in ("verified", "failed", "busy", "unavailable", "power", "stale",
                                     "io", "stop", "incomplete", "invalid", "motion", "timeout", "limit"))
    result = dict(channel="android-buttons", status=status, elapsed_ms=end, success=False)
    if not records:
        require(status in ("busy", "stop", "io"))
        return result
    require(records.pop(0) == ("active", []))
    if not records:
        require(status in ("unavailable", "stop", "io"))
        return result
    kind, task = records.pop(0)
    require(kind == "route" and len(task) == 10)
    route = task[:3]
    word, detour, screen, battery, plugged, thermal, edition = task[3:]
    require(100 <= edition <= 999)
    require(all(i*3 <= v < i*3+3 for i, v in enumerate(route)))
    require(max(word, detour, screen) <= 2 and battery <= 101 and plugged <= 1 and thermal <= 6)
    result.update(task=task[:5]+[edition], route=[NAMES[i] for i in route], expected=WORDS[word], detour=detour,
                  screen=("off", "locked", "interactive")[screen], battery=battery, plugged=plugged, thermal=thermal)
    state = moves = local = verified = wait = all_ms = 0
    turns = []
    while records and records[0][0] == "press":
        press = records.pop(0)[1]
        require(len(press) == 7)
        tick, here, button, after, via, proof, ms = press
        require(len(turns)+1 == tick <= 12 and here == state and proof <= via <= 1 and button <= 12)
        state = transition(route, detour, state, button)
        require(state == after and (button == 12 or here != state))
        turns.append(press)
        moves += int(button != 12)
        verified += proof
        local += via
        wait += 0 if via else ms
        all_ms += ms
    require(all_ms <= end)
    result.update(moves=moves, turns=turns, presses=[NAMES[row[2]] for row in turns], local=local,
                  checked=verified, model=len(turns)-local, wait_ms=wait)
    if status not in ("verified", "failed"):
        require(not records)
        return result
    require(len(records) == 1 and records[0][0] == "finish" and len(records[0][1]) == 8)
    tick, here, answer, observed, via, reached, total, ms = records[0][1]
    require(len(turns)+1 == tick <= 12 and here == state and all_ms+ms <= end and reached <= total <= 6)
    require(answer <= 3 and via <= 1 and observed == (word+1 if here == 3 else 0))
    passed = here == 3 and answer == observed and reached == total > 0 and not via
    require(passed == (status == "verified"), "Java en Python verschillen over de uitslag")
    return dict(result, actual=WORDS[answer-1] if answer else "", success=passed,
                model=result["model"]+1-via, local=local+via, wait_ms=wait+(0 if via else ms))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--device", action="store_true", required=True)
    cli.add_argument("--model", action="store_true", required=True)
    cli.parse_args()
    os.umask(0o077)
    try:
        graded = on_device(tag, parse)
        print(json.dumps(graded, ensure_ascii=False))
        raise SystemExit(0 if graded["success"] else 1)
    except (OSError, ValueError, sp.SubprocessError) as exc:
        cli.exit(1, (str(exc) if isinstance(exc, ValueError) else "Toestelproef niet beschikbaar") + "\n")
