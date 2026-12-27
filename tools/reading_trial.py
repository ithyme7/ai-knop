"""One requested generated Android ScrollView task, independently graded in Termux."""
import argparse
import json
import os
import re
import subprocess as sp
from table_trial import on_device, require

TOPICS = (("routes", "reistijd in minuten", "afstand in km"),
          ("werkplaatsen", "huurtarief in euro", "aantal werkbanken"),
          ("tochten", "aantal hoogtemeters", "duur in minuten"),
          ("pakketten", "aantal onderdelen", "gewicht in kg"),
          ("cursussen", "lesduur in minuten", "groepsgrootte"),
          ("optredens", "speelduur in minuten", "zaalnummer"),
          ("opslagsystemen", "capaciteit in GB", "gewicht in kg"),
          ("ateliers", "oppervlakte in m2", "aantal ramen"))


def tag(version):
    require(version >= 73, "AI-knop 11.3 vereist")
    return "AICHECKT "


def parse(data, header):
    require(data.startswith(header) and len(data) <= 17408)
    if not data.endswith("\n"):
        return
    lines = data[len(header):].splitlines()
    if not lines or lines[-1].partition(" ")[0] in ("active", "task", "layout", "row", "turn", "moved", "score"):
        return
    records = []
    previous_ms = 0
    for ln in lines:
        require(re.fullmatch(r"[a-z_]{1,14}(?: [0-9]{1,8}){1,15} 0", ln))
        kind, *numbers = ln.split()
        ms = int(numbers[-2])
        require(previous_ms <= ms <= 90000)
        previous_ms = ms
        records.append((kind, list(map(int, numbers[:-2]))))
    end = records.pop()
    require(end[0] in ("verified", "failed", "power", "busy", "unavailable", "io", "stop",
                       "motion", "bad_layout", "limit", "timeout", "invalid", "stale", "incomplete") and not end[1])
    summary = dict(channel="android-detached", status=end[0], success=False, elapsed_ms=ms)
    if not records:
        require(end[0] in ("busy", "stop", "io"))
        return summary
    require(records.pop(0) == ("active", []))
    if not records:
        require(end[0] in ("stop", "unavailable", "io"))
        return summary
    kind, task = records.pop(0)
    require(kind == "task" and len(task) == 11)
    domain, bound, rank, high, floor, n, style, screen, battery, plugged, thermal = task
    require(domain < len(TOPICS) and 10 <= bound <= 44 and rank in (1, 2) and 3 <= n <= 6)
    require(max(high, floor, style, plugged) <= 1 and screen <= 2 and battery <= 101 and thermal <= 6)
    name, metric, constraint = TOPICS[domain]
    summary.update(task=task[:6], topic=name, metric=metric, constraint=constraint,
                   screen=("off", "locked", "interactive")[screen], battery=battery, plugged=plugged, thermal=thermal)
    height = 0
    if records and records[0][0] == "layout":
        layout = records.pop(0)[1]
        require(len(layout) == 3 and layout[0:2] == [840, 840*n] and layout[2] <= 1)
        height = layout[0]
        summary.update(height=height, compact=bool(layout[2]))
    require(height or end[0] in ("bad_layout", "io", "stop"))
    if end[0] in ("power", "bad_layout"):
        require(not records)
        return summary
    rows = []
    while records and records[0][0] == "row":
        row = records.pop(0)[1]
        require(len(row) == 3 and 100 <= row[0] <= 999 and 25 <= row[1] < 190 and abs(row[2]-bound) <= 8)
        rows.append(row)
    require(len(rows) == 4*n == len({row[0] for row in rows}) == len({row[1] for row in rows}))
    options = [row for row in rows if (row[2] >= bound if floor else row[2] <= bound)]
    require(len(options) >= rank)
    ordered = sorted(options, key=lambda row: row[1], reverse=bool(high))
    expected = ordered[rank-1][:2] + [len(options)]
    summary.update(expected=expected, rows=rows)
    turns = []
    translated = []
    page = visited = 0
    moves = []
    while records and records[0][0] == "turn":
        turn = records.pop(0)[1]
        if len(turn) == 8:
            flag = turn.pop()
            require(flag in (0, 1))
            translated.append(flag)
        require(len(turn) == 7)
        tick, current, action, local, elapsed, reached, total = turn
        require(current == page and 0 <= page < n and tick == len(turns)+1 <= n*2+3)
        require(1 <= action <= 6 and local <= 1 and reached <= total <= 6 and elapsed <= ms)
        require(not turns or turns[-1][2] in (1, 2, 4))
        turns.append(turn)
        visited |= 1 << page
        if action in (1, 2):
            page += 1 if action == 1 else -1
            require(0 <= page < n)
            if height:
                if not records and end[0] in ("motion", "stop", "io", "stale"):
                    break
                require(records and records.pop(0) == ("moved", [current, page, height*page]))
                moves.append(height*page)
    if translated:
        require(len(translated) == len(turns))
        summary.update(pixels_verified=len(translated), translations=sum(translated))
    summary.update(moves=moves, turns=turns, model=sum(1-t[3] for t in turns), local=sum(t[3] for t in turns),
                   wait_ms=sum(t[4] for t in turns if not t[3]), coverage=visited)
    require(sum(t[4] for t in turns) <= ms)
    if end[0] not in ("verified", "failed"):
        require(not records)
        return summary
    require(len(records) == 1 and records[0][0] == "score" and len(records[0][1]) == 5)
    coverage, *observed, shape = records[0][1]
    require(turns and coverage == visited and turns[-1][2] == 3 and shape in (0, 1))
    checked = (visited == (1 << n)-1 and not turns[-1][3] and 0 < turns[-1][5] == turns[-1][6])
    passed = checked and observed == expected and bool(shape)
    require(passed == (end[0] == "verified"), "Java en Python verschillen over de uitslag")
    return dict(summary, actual=observed, correct=observed == expected, format=bool(shape), success=passed)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--device", action="store_true", required=True, help="Use this linked Android installation")
    cli.add_argument("--model", action="store_true", required=True, help="Use Codex quota for generated pages")
    cli.parse_args()
    os.umask(0o077)
    try:
        result = on_device(tag, parse)
        print(json.dumps(result, ensure_ascii=False))
        raise SystemExit(0 if result["success"] else 1)
    except (OSError, ValueError, sp.SubprocessError) as exc:
        cli.exit(1, (str(exc) if isinstance(exc, ValueError) else "Toestelproef niet beschikbaar") + "\n")
