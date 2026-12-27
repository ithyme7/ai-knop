"""Opt-in Termux trial. Only PageTrial's synthetic table goes to Codex."""
import argparse
import os
from pathlib import Path
import re
import secrets
import subprocess as sp
import time
from urllib.parse import quote

APP = "nl.lokaal.aiknop"
HOME = Path("/data/data/com.termux/files/home")
FAULTS = ("confirmed moving window wrong_source limit shifted model stale wait_limit "
          "incomplete final_check wrong_answer action changed guard refused").split()


def require(ok, message="Onvolledige of ongeldige meetreeks"):
    if not ok:
        raise ValueError(message)


def grade(rows, result):
    code, score, actions, models, ms = result
    require(0 <= code < len(FAULTS) and 0 <= score <= 127 and len(rows) <= 25)
    require(code == 0, f"Controle gestopt na {actions} bewegingen ({FAULTS[code]})")
    require((score, actions, models) == (127, 7, 1))
    require([r[9] for r in rows if r[9] != 3] == [2, 2, 1, 1, 1, 1, 1, 4])
    require(rows[0][1:3] == [1, 1] and any(r[1:3] == [0, 1] for r in rows))
    require(rows[-1][1:3] == [1, 0] and rows[-1][8:] == [0, 4])
    for i, r in enumerate(rows):
        require(r[0] == i + 1 and r[8] == int(i < len(rows) - 1))
        require(all(r[k] in (0, 1) for k in (1, 2, 3)) and r[6] + r[7] <= ms)
        if i and rows[i-1][9] in (1, 2):
            require(r[3] == 1, "Beweging zonder bewijs")
    return {"checks": 7, "scrolls": actions, "model_calls": models,
            "model_ms": rows[-1][7], "total_ms": ms}


def parse(data, header):
    require(len(data) <= 17408 and data.startswith(header))
    if not data.endswith("\n"):
        return
    lines = data[len(header):].splitlines()
    if not lines:
        return
    if not re.fullmatch(r"active \d{1,8} 0", lines[0]):
        raise ValueError("Proef niet beschikbaar of gestopt")
    if len(lines) == 1 or lines[-1].startswith(("view ", "grade ")):
        return
    end = re.fullmatch(r"([a-z_]{1,16}) \d{1,8} (\d{1,4})", lines[-1])
    require(end and end[1] == "measured", "Proef afgebroken")
    require(len(lines) >= 3 and re.fullmatch(r"grade(?: \d{1,7}){5}", lines[-2]))
    probe = None
    if header.startswith("AICHECKL ") and lines[-2].startswith("grade 0 "):
        check = re.fullmatch(r"guard (\d{1,4})", lines[-3])
        require(check and 0 < int(check[1]) <= 2600, "Geen bevestiging van herstel na afscherming")
        probe = int(check[1])
    rows = []
    for line in lines[1:-3 if probe is not None else -2]:
        require(re.fullmatch(r"view(?: \d{1,7}){10}", line))
        rows.append([int(x) for x in line.split()[1:]])
    require(len(rows) == int(end[2]))
    scores = grade(rows, [int(x) for x in lines[-2].split()[1:]])
    if probe is not None:
        require(probe <= scores["total_ms"])
        scores["guard_ms"] = probe
    return scores


def trial_tag(version, mixed, recovery=False):
    if recovery:
        require(mixed and version >= 62, "Gebruik --mixed en AI-knop 10.2 of hoger")
        return "AICHECKL "
    minimum = 58 if mixed else 56
    require(version >= minimum, "AI-knop 9.8 of hoger vereist" if mixed else "AI-knop 9.6 of hoger vereist")
    return "AICHECKK " if mixed else "AICHECKE "


def on_device(select, read_result):
    require(Path.home() == HOME, "Start vanuit Termux op dit toestel")
    info = sp.check_output(["pm", "list", "packages", "--user", "0", "--show-versioncode", APP],
                           text=True, timeout=10)
    version = re.search(r"package:nl\.lokaal\.aiknop versionCode:(\d+)\b", info)
    require(version, "AI-knop niet gevonden")
    tag = select(int(version[1]))
    folder = HOME / "AI-werk/proeven"
    require(not folder.is_symlink() and not folder.parent.is_symlink())
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    name = secrets.token_hex(12)
    header = tag + name + "\n"
    doc = folder / (name + ".test")
    with doc.open("x", encoding="ascii") as f:
        f.write(header)
    uri = "content://com.termux.documents/document/" + quote(str(doc), safe="")
    # A scaled entrance can move the accessibility bounds between reads.
    # This applies to this activity only. Keep the original in-app checks.
    sp.run(["am", "start", "--user", "0", "--activity-no-animation",
            "-a", APP + ".MEET", "-n", APP + "/.Main",
            *(["--ez", "eigenproef", "true"] if tag in ("AICHECKT ", "AICHECKU ", "AICHECKV ") else []), "--grant-read-uri-permission",
            "--grant-write-uri-permission", "-d", uri], check=True, timeout=14,
           stdin=sp.DEVNULL, capture_output=True)
    start = time.monotonic()
    while time.monotonic() - start < 90:
        with doc.open("r", encoding="ascii") as f:
            data = f.read(17409)
        result = read_result(data, header)
        if result is not None:
            return result
        if data == header and time.monotonic() - start > 12:
            raise ValueError("Geen start. Controleer of AI-knop vrij en gekoppeld is.")
        time.sleep(0.1)
    raise ValueError("Geen eindcontrole binnen 90 s")


def run(mixed=False, recovery=False):
    return on_device(lambda version: trial_tag(version, mixed, recovery), parse)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--device", action="store_true", help="Open the foreground Android test window")
    cli.add_argument("--model", action="store_true", help="Send the generated table to the connected model")
    cli.add_argument("--mixed", action="store_true", help="Add a stationary horizontal row to the vertical table")
    cli.add_argument("--recovery", action="store_true", help="Test a transient privacy guard in the mixed trial")
    args = cli.parse_args()
    if not (args.device and args.model):
        cli.error("Gebruik --device --model om de proef met Codex te starten")
    os.umask(0o077)
    try:
        print(run(args.mixed, args.recovery))
    except (OSError, ValueError, sp.SubprocessError) as exc:
        cli.exit(1, (str(exc) if isinstance(exc, ValueError) else "Toestelproef niet beschikbaar") + "\n")
