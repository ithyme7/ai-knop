"""Fifty local Android ACTION_CLICK receipts. No model or external screen."""
import argparse
import os
import re
import statistics
import subprocess as sp
from table_trial import on_device, require


def tag(version):
    require(version >= 69, "Deze proef vereist AI-knop 10.9 of hoger")
    return "AICHECKS "


def parse(data, header):
    require(data.startswith(header) and len(data) <= 17408)
    if not data.endswith("\n"):
        return
    lines = data[len(header):].splitlines()
    if not lines:
        return
    require(re.fullmatch(r"active \d{1,8} 0", lines[0]), "Testvenster niet beschikbaar")
    if len(lines) == 1:
        return
    # The sample batch and the final acknowledgement are separate writes.
    if lines[-1].startswith("sample "):
        require(len(lines) <= 51)
        return
    status = re.fullmatch(r"([a-z_]{1,24}) (\d{1,8}) (\d{1,3})", lines[-1])
    require(status)
    if status[1] != "verified":
        raise ValueError(f"Proef gestopt ({status[1]}), ontvangen tikken {int(status[3])}")
    require(len(lines) == 52 and int(status[3]) == 50)
    rows = []
    for line in lines[1:-1]:
        require(re.fullmatch(r"sample(?: \d{1,12}){13}", line))
        row = tuple(map(int, line.split()[1:]))
        require(row[6] >= row[5] > 0 and row[6] >= row[11] > 0 and row[12] in (0, 1))
        rows.append(row)
    times = sorted(row[6] / 1e6 for row in rows)
    require(sum(times) <= int(status[2]) + 1)
    return dict(verified=len(rows), elapsed_ms=int(status[2]), cycles_ms=round(sum(times), 2),
                median_ms=round(statistics.median(times), 2), p95_ms=round(times[47], 2),
                rereads=sum(row[7] for row in rows), early=sum(row[12] for row in rows))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--device", action="store_true", required=True,
                     help="Only on an idle, linked device with the exercise window in front")
    cli.parse_args()
    os.umask(0o077)
    try:
        print(on_device(tag, parse))
    except (OSError, ValueError, sp.SubprocessError) as exc:
        cli.exit(1, (str(exc) if isinstance(exc, ValueError) else "Toestelproef niet beschikbaar") + "\n")
