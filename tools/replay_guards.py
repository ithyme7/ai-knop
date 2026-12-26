"""Run one deterministic Android replay on the current and optionally an older trusted checkout."""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def replay(source, sdk, current):
    with tempfile.TemporaryDirectory(prefix="guard-replay-") as temp:
        home = Path(temp)
        app = home / "ai-knop"
        tests = app / "tests"
        tests.mkdir(parents=True)
        (app / "classes").mkdir()
        for path in (source / "ai-knop").glob("*.java"):
            shutil.copyfile(path, app / path.name)
        shutil.copyfile(sdk, app / "android.jar")
        # Use the same stubs, clock, model replies and success checks on both builds.
        for script in ("check_live_runner.py", "check_task_runner.py"):
            shutil.copyfile(ROOT / "ai-knop" / "tests" / script, tests / script)
        shutil.copyfile(ROOT / "tools/guard_replay/TestLiveRunner.java", tests / "TestLiveRunner.java")
        env = {k: os.environ[k] for k in ("PATH", "PREFIX", "TMPDIR", "JAVA_HOME", "LANG",
               "ANDROID_ROOT", "ANDROID_DATA", "LD_LIBRARY_PATH", "LD_PRELOAD") if k in os.environ}
        env.update(HOME=str(home), PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1", PYTHONUTF8="1")
        sp.run(["javac", "-encoding", "UTF-8", "--release", "8", "-cp", "android.jar",
                "-d", "classes", *sorted(p.name for p in app.glob("*.java"))],
               cwd=app, env=env, check=True, timeout=180)
        report = sp.check_output([sys.executable, "-B", "tests/check_live_runner.py"],
                                 cwd=app, env=env, text=True, timeout=90)
        print("Current" if current else "Baseline", report.strip(), flush=True)
        match = re.fullmatch(r"Replay (\d+)/100 completed, 112/112 blocked, \d+ checks", report.strip())
        if not match or (current and int(match[1]) != 100):
            raise SystemExit("Recovery replay failed")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--android-jar", type=Path, required=True, help="Local Android SDK android.jar")
    cli.add_argument("--compare", type=Path, help="Optional trusted checkout of 10.1")
    args = cli.parse_args()
    if args.compare:
        replay(args.compare, args.android_jar, False)
    replay(ROOT, args.android_jar, True)
