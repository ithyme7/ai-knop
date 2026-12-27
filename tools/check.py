#!/usr/bin/env python3
"""Stage a disposable Termux layout and run offline checks on the worktree.

No release, installed package, account, agent connection or real screen is used.
This is a convenience harness, not a sandbox for executing untrusted code.
"""
from pathlib import Path
import argparse
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
# Use explicit tests. Some other tests are intentionally device- or network-based.
OFFLINE = (
    "availability", "live", "readout", "route", "supervisor", "model_plan", "objectives", "limits",
    "rank", "return", "view_path", "replan", "completion", "pages", "scan", "scan_after", "trace", "opening", "search_read", "jarvis", "visual_itinerary", "phone", "prompt_pipe", "server_stream", "runtime", "valid_text", "long_input",
    "reliability_recovery", "reliability_cross_app", "reliability_evidence", "reliability_preference",
    "brief_cache", "verified", "goal_checks", "text_hint_source", "preparation", "idle", "shell", "shell_recovery",
)


def copy(source, dest):
    if source.is_symlink() or not source.resolve().is_relative_to(ROOT):
        raise SystemExit(f"Unexpected source path {source.name}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, dest)


def stage(home):
    app = home / "ai-knop"
    lib = home / ".local/share/ai"
    scripts = home / ".local/bin"
    src = ROOT / "ai-knop"
    for pattern in ("*.java", "*.sh", "*.py", "AndroidManifest.xml", "media-v1",
                    "tests/*.py", "tests/*.java", "res/*/*.xml"):
        for path in src.glob(pattern):
            copy(path, app / path.relative_to(src))
    for path in (ROOT / "termux").glob("*.py"):
        copy(path, lib / path.name)
    copy(ROOT / "termux/tmux.conf", lib / "tmux.conf")
    for path in (ROOT / "termux/bin").glob("ai*"):
        copy(path, scripts / path.name)
    copy(ROOT / "termux/bin/termux-file-editor", home / "bin/termux-file-editor")
    (app / "classes").mkdir()
    return app


def check(args):
    with tempfile.TemporaryDirectory(prefix="ai-knop-dev-") as temp:
        home = Path(temp)
        app = stage(home)
        env = {k: os.environ[k] for k in ("PATH", "PREFIX", "TMPDIR", "JAVA_HOME",
               "LANG", "LC_ALL", "ANDROID_ROOT", "ANDROID_DATA", "LD_LIBRARY_PATH",
               "LD_PRELOAD", "TERMUX_VERSION", "TERMUX__PREFIX") if k in os.environ}
        env.update(HOME=str(home), CODEX_HOME=str(home / ".codex"), PYTHONDONTWRITEBYTECODE="1",
                   PYTHONUTF8="1", PYTHONNOUSERSITE="1")

        def run(*cmd):
            print("+", *cmd[:4], flush=True)
            subprocess.run(cmd, check=True, env=env, cwd=app, timeout=180)

        run(sys.executable, "-B", "make_aliases.py")
        if (app / "Aliases.java").read_bytes() != (ROOT / "ai-knop/Aliases.java").read_bytes():
            raise SystemExit("Aliases.java is out of sync with termux/phone.py")
        run(sys.executable, "-B", str(ROOT / "tools" / "test_table_trial.py"))
        run(sys.executable, "-B", str(ROOT / "tools" / "test_reading_trial.py"))
        run(sys.executable, "-B", str(ROOT / "tools" / "test_widget_trial.py"))
        run(sys.executable, "-B", str(ROOT / "tools" / "test_draft_trial.py"))
        run(sys.executable, "-B", str(ROOT / "tools" / "test_browser_choices_trial.py"))
        run(sys.executable, "-B", str(ROOT / "tools" / "test_benchmark_live.py"))
        run(sys.executable, "-B", str(ROOT / "tools" / "test_benchmark_verified.py"))
        run(sys.executable, "-B", str(ROOT / "tools" / "test_benchmark_horizon.py"))
        run(sys.executable, "-B", str(ROOT / "tools" / "test_menus.py"))
        for test in OFFLINE:
            run(sys.executable, "-B", f"tests/check_{test}.py")
        if args.benchmark:
            run(sys.executable, '-B', str(ROOT / 'tools' / 'benchmark.py'))
        if args.android_jar:
            shutil.copyfile(args.android_jar, app / "android.jar")
            run("javac", "-encoding", "UTF-8", "--release", "8", "-cp", "android.jar",
                "-d", "classes", *sorted(p.name for p in app.glob("*.java")))
            run("javac", "-cp", "classes", "-d", "classes", "tests/TestSignals.java", "tests/TestReadingPuzzle.java")
            run("java", "-ea", "-cp", "classes", "nl.lokaal.aiknop.TestReadingPuzzle")
            run("java", "-ea", "-cp", "classes", "nl.lokaal.aiknop.TestSignals")
            run("javac", "-cp", "classes", "-d", "classes", "tests/TestPerception.java",
                "tests/TestRecoveryWake.java", "tests/TestRecoveryJourney.java")
            for test in ("TestPerception", "TestRecoveryWake", "TestRecoveryJourney"):
                run("java", "-ea", "-cp", "classes", "nl.lokaal.aiknop."+test)
            run(sys.executable, "-B", "tests/check_live_runner.py")
            run(sys.executable, "-B", "tests/check_live_runner.py", "--itinerary")
            if args.apk:
                # The build script creates an ephemeral test key only in our own tmpdir.
                run("sh", "build.sh")
                with args.apk.open("xb") as dest:
                    with (app / "AI-knop.apk").open("rb") as source:
                        shutil.copyfileobj(source, dest)
                print("Verified test APK with disposable signature", args.apk)
        print(f"OK | {len(OFFLINE)} offline suites | Android fixtures {bool(args.android_jar)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark", action="store_true", help="Time 100 offline three-app replays")
    parser.add_argument("--android-jar", type=Path, help="Local SDK android.jar for Java checks")
    parser.add_argument("--apk", type=Path, help="Build a separate test APK with Android build tools")
    args = parser.parse_args()
    if args.android_jar and not args.android_jar.is_file():
        parser.error("Provide the path to an existing android.jar")
    if args.apk and (not args.android_jar or args.apk.exists() or args.apk.suffix != ".apk"):
        parser.error("--apk requires --android-jar and a new filename ending in .apk")
    os.umask(0o077)
    check(args)


if __name__ == "__main__":
    main()
