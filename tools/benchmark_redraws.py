"""Replay 1,200 synthetic redraw schedules against two fixed revisions and this checkout.

Requires a trusted local checkout with PR 12 history, a JDK and android.jar.
Uses the actual controllers under a simulated clock. No device or network.
"""
import argparse
import io
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BASES = ("9485ef7e18da37c70c36090e424b7dc755bb061b",
         "0aa40ad06237a7133ec7cc1a55e84dcec152104f")
RUNNER = Path("tests/TestLiveRunner.java")


def source_copy(app, revision):
    app.mkdir()
    tests = app / "tests"
    tests.mkdir()
    if revision:
        data = sp.check_output(["git", "archive", revision, "ai-knop"], cwd=ROOT, timeout=30)
        with tarfile.open(fileobj=io.BytesIO(data)) as archive:
            for entry in archive:
                path = Path(entry.name)
                if entry.isfile() and path.parent == Path("ai-knop") and path.suffix == ".java":
                    (app / path.name).write_bytes(archive.extractfile(entry).read())
    else:
        for java in (ROOT / "ai-knop").glob("*.java"):
            shutil.copyfile(java, app / java.name)
    # Identical fixture and stub types for every arm. Run only the burst
    # matrix. Historic versions can fail the new target, so print their
    # totals for comparison. The current version must meet the assertion.
    for name in ("check_task_runner.py", "check_live_runner.py"):
        shutil.copyfile(ROOT / "ai-knop/tests" / name, tests / name)
    text = (ROOT / "ai-knop" / RUNNER).read_text()
    helpers = text[:text.index(" static void redrawTests()")]
    events = text[text.index(" static void pageEvent("):text.index(" static void loadTests()")]
    matrix = text[text.index(" static void burstRecoveryTests()"):text.index(" static void burstBoundaryTests()")]
    if revision:
        matrix = matrix.replace("expect(passed==n);", "")
    main = " public static void main(String[] args){burstRecoveryTests();}\n}\n"
    (app / RUNNER).write_text(helpers + events + matrix + main)


def compare(sdk):
    for revision in (*BASES, None):
        with tempfile.TemporaryDirectory(prefix="redraws-") as home:
            app = Path(home) / "app"
            source_copy(app, revision)
            shutil.copyfile(sdk, app / "android.jar")
            (app / "classes").mkdir()
            env = {k: os.environ[k] for k in ("PATH", "PREFIX", "JAVA_HOME", "TMPDIR", "LANG",
                   "ANDROID_ROOT", "ANDROID_DATA", "LD_LIBRARY_PATH", "LD_PRELOAD") if k in os.environ}
            env.update(HOME=home, PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1")
            print(revision or "working tree", flush=True)
            sp.run(["javac", "--release", "8", "-encoding", "UTF-8", "-cp", "android.jar",
                    "-d", "classes", *sorted(p.name for p in app.glob("*.java"))],
                   cwd=app, env=env, check=True, timeout=120)
            sp.run([sys.executable, "-B", "tests/check_live_runner.py"],
                   cwd=app, env=env, check=True, timeout=120)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--android-jar", required=True, type=Path)
    compare(cli.parse_args().android_jar)
