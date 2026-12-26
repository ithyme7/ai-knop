"""Opt-in foreground check of one generated three-button path and a random answer."""
import argparse
import os
import re
import subprocess as sp
from table_trial import on_device, require

MODES = {"control": "O", "stable": "M", "detour": "N", "handoff": "P", "discard": "Q"}


def tag(version, mode):
    require(version >= 66, "Deze proef vereist AI-knop 10.6 of hoger")
    if mode in ("handoff", "discard"):
        require(version >= 67, "Voor deze overdrachtsproef is 10.7 nodig")
    return "AICHECK" + MODES[mode] + " "


def parse(data, header):
    require(len(data) <= 1024 and data.startswith(header))
    if not data.endswith("\n"):
        return
    lines = data[len(header):].splitlines()
    if not lines:
        return
    require(re.fullmatch(r"active \d{1,8} 0", lines[0]), "Geen actief proefvenster")
    if len(lines) == 1:
        return
    require(re.fullmatch(r"menu(?: \d{1,8}){9}", lines[1]), "Menuproef onderbroken")
    if len(lines) == 2:
        return
    code, taps, local, verified, calls, elapsed, waiting, recorded, polls = map(int, lines[1].split()[1:])
    require(code == 0, f"Controle {code} is gestopt. Aantal tikken {taps}. Aantal modelbeslissingen {calls}.")
    require(len(lines) == 3 and re.fullmatch(r"verified \d{1,8} 0", lines[2]))
    require(taps == 3 and 0 <= verified <= local <= 2 and calls + local == 4)
    require(not header.startswith("AICHECKO ") or verified == 0)
    require(polls == 0 and 0 < waiting <= elapsed <= recorded <= int(lines[2].split()[1]) <= 70000)
    return dict(taps=taps, local=local, verified=verified, model_calls=calls,
                decision_ms=waiting, total_ms=elapsed)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--device", action="store_true", required=True, help="Open the private test dialog")
    cli.add_argument("--model", action="store_true", required=True, help="Send fictional menu labels to Codex")
    cli.add_argument("--mode", choices=MODES, required=True)
    args = cli.parse_args()
    os.umask(0o077)
    try:
        print(args.mode, on_device(lambda v: tag(v, args.mode), parse))
    except (OSError, ValueError, sp.SubprocessError) as exc:
        cli.exit(1, (str(exc) if isinstance(exc, ValueError) else "Toestelproef niet beschikbaar") + "\n")
