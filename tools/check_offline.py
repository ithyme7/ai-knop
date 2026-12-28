#!/usr/bin/env python3
"""Run the portable synthetic checks without a phone or a model session."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CHECKS = '''advice ahead availability completion context device_tools draft_route extreme field
followup goal_scope jarvis lifecycle limits live live_cancel long_input objectives opening outcome pages phone
preference prompt_pipe rank reconnect replan return route runtime scan scroll server_stream
session speed supervisor targets trace traffic valid_text view_path visual_itinerary'''.split()


def main():
    failures = []
    with tempfile.TemporaryDirectory(prefix='ai-knop-checks-') as folder:
        root = Path(folder)
        for name in ('ai-knop', 'termux'):
            shutil.copytree(ROOT / name, root / name, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        (root / '.local/share').mkdir(parents=True)
        (root / '.local/share/ai').symlink_to(root / 'termux', target_is_directory=True)
        (root / '.local/bin').symlink_to(root / 'termux/bin', target_is_directory=True)
        (root / 'bin').symlink_to(root / 'termux/bin', target_is_directory=True)
        env = dict(os.environ, HOME=str(root), PYTHONDONTWRITEBYTECODE='1')
        # The generated Aliases.java must match termux/phone.py, and the
        # table-trial receipt parser must reject invalid receipts. Both
        # checks already run in tools/check.py; this harness skipped them.
        aliases = subprocess.run(
            [sys.executable, '-B', 'make_aliases.py'], cwd=root / 'ai-knop',
            env=env, text=True, capture_output=True, timeout=30,
        )
        if aliases.returncode or (root / 'ai-knop/Aliases.java').read_bytes() != (ROOT / 'ai-knop/Aliases.java').read_bytes():
            failures.append(('aliases', aliases.stderr or aliases.stdout or 'Aliases.java is out of sync with termux/phone.py'))
            print('FAIL aliases', flush=True)
        else:
            print('OK aliases', flush=True)
        trial = subprocess.run(
            [sys.executable, '-B', str(ROOT / 'tools' / 'test_table_trial.py')],
            cwd=root / 'ai-knop', env=env, text=True, capture_output=True, timeout=30,
        )
        if trial.returncode:
            failures.append(('table_trial', trial.stderr or trial.stdout))
            print('FAIL table_trial', flush=True)
        else:
            print('OK table_trial', flush=True)
        for name in CHECKS:
            try:
                result = subprocess.run(
                    [sys.executable, 'tests/check_' + name + '.py'], cwd=root / 'ai-knop',
                    env=env, text=True, capture_output=True, timeout=30,
                )
            except subprocess.TimeoutExpired:
                failures.append((name, 'Tijdslimiet van 30 seconden bereikt.'))
                print('FAIL', name, flush=True)
                continue
            if result.returncode:
                failures.append((name, result.stderr or result.stdout))
            print('FAIL' if result.returncode else 'OK', name, flush=True)
    for name, message in failures:
        print('\n--- ' + name + ' ---\n' + message, file=sys.stderr)
    total = len(CHECKS) + 2
    print(f'{total-len(failures)}/{total} controles geslaagd.')
    return bool(failures)


if __name__ == '__main__':
    sys.exit(main())
