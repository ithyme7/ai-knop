"""Independently grade an opt-in visual reading and detached EditText action."""
import argparse
import json
import os
import re
import subprocess as sp
import zlib
from table_trial import on_device, require

NAMES = ("Koraal", "Vonk", "Matinée", "Roos", "Café", "Bos", "Ideeën", "Water",
         "Azië", "Dauw", "Mozaïek", "Zon", "Sneeuw", "Thee", "Zee", "Citroen")
THEMES = ("minuten", "bladzijden", "bezoekers", "onderdelen", "plaatsen", "punten")
SEPS = (" ", " - ", " / ")


def tag(version):
    require(version >= 77, "AI-knop 11.7 vereist")
    return "AICHECKV "


def parse(data, header):
    require(data.startswith(header) and len(data) <= 17408)
    if not data.endswith("\n"):
        return
    lines = data[len(header):].splitlines()
    if not lines or lines[-1].split(" ")[0] in ("active", "draft", "entry", "do", "readback"):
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
    result = dict(channel="android-draft", status=status, elapsed_ms=end, success=False)
    if not records:
        require(status in ("busy", "stop", "io"))
        return result
    require(records.pop(0) == ("active", []))
    if not records:
        require(status in ("unavailable", "stop", "io"))
        return result
    kind, task = records.pop(0)
    require(kind == "draft" and len(task) == 8)
    theme, high, sep, edition, screen, battery, plugged, thermal = task
    require(theme < len(THEMES) and high <= 1 and sep < len(SEPS) and 100 <= edition <= 999)
    require(screen <= 2 and battery <= 101 and plugged <= 1 and thermal <= 6)
    result.update(task=task[:4], topic=THEMES[theme], screen=("off", "locked", "interactive")[screen],
                  battery=battery, plugged=plugged, thermal=thermal)
    entries = {}
    while records and records[0][0] == "entry":
        name, number = records.pop(0)[1]
        require(name < len(NAMES) and 10 <= number < 280 and name not in entries and number not in entries.values())
        entries[name] = number
    if len(entries) < 4:
        require(not records and status in ("stop", "io", "power"))
        return result
    require(len(entries) == 4)
    winner = (max if high else min)(entries, key=entries.get)
    expected = NAMES[winner]+SEPS[sep]+str(entries[winner])
    turns = []
    state = wait = local = 0
    while records and records[0][0] == "do":
        turn = records.pop(0)[1]
        tick, here, kind, via, reached, total, ms = turn
        require(len(turns)+1 == tick <= 10 and state == here < 4 and kind <= 2 and via <= 1 and reached <= total <= 6)
        require(not via or kind == 1 and here in (2, 3))
        if kind == 2:
            require(not records and status == "incomplete")
        state += int(kind == 1)
        local += via
        wait += 0 if via else ms
        turns.append(turn)
    require(sum(t[-1] for t in turns) <= end)
    result.update(turns=turns, entries=list(entries.items()), expected=expected, model=len(turns)-local,
                  local=local, wait_ms=wait)
    if not records:
        require(status not in ("verified", "failed"))
        return result
    require(len(records) == 1 and records[0][0] == "readback" and state == 4)
    stable, length, upper, lower, us = records[0][1]
    require(stable <= 1 and length <= 350 and max(upper, lower) <= 65535)
    digest = (upper << 16) | lower
    passed = bool(stable and length == len(expected) and zlib.crc32(expected.encode()) == digest)
    require(status == ("verified" if passed else "failed"), "Android en de onafhankelijke tekstcontrole verschillen")
    return dict(result, stable=bool(stable), length=length, input_us=us, moves=4, success=passed)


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
