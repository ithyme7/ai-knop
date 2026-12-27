"""Opt-in geometry check on AI-knop's own empty editor. No speech or user text."""
import argparse
import os
import re
import subprocess as sp
from table_trial import on_device, require


def tag(version):
    require(version >= 68, "Deze proef vereist AI-knop 10.8 of hoger")
    return "AICHECKR "


def parse(data, header):
    require(data.startswith(header) and len(data) <= 512)
    if not data.endswith("\n"):
        return
    rows = data[len(header):].splitlines()
    if not rows:
        return
    require(re.fullmatch(r"active \d{1,8} 0", rows[0]), "Testvenster niet beschikbaar")
    if len(rows) == 1:
        return
    require(re.fullmatch(r"dock -?\d{1,6} \d{1,3} [01] [01] \d{1,8} 0", rows[1]),
            "Geen stabiel toetsenbord of de proef is onderbroken")
    if len(rows) == 2:
        return
    require(len(rows) == 3 and re.fullmatch(r"(verified|offset) \d{1,8} 0", rows[2]))
    gap, unit, controls, edge, elapsed, _ = map(int, rows[1].split()[1:])
    ok = 0 < unit and abs(gap) <= unit and controls == 1
    require(rows[2].startswith("verified ") == ok)
    return dict(ok=ok, gap_px=gap, tolerance_px=unit, controls=bool(controls),
                edge_attached=bool(edge), elapsed_ms=elapsed)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--device', action='store_true', required=True,
                     help='Open the empty AI editor briefly on an idle, linked device')
    cli.parse_args()
    os.umask(0o077)
    try:
        result = on_device(tag, parse)
    except (OSError, ValueError, sp.SubprocessError) as exc:
        cli.exit(1, (str(exc) if isinstance(exc, ValueError) else "Toestelproef niet beschikbaar") + "\n")
    print(result)
    raise SystemExit(0 if result['ok'] else 1)
