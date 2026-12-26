#!/usr/bin/env python3
"""Run the portable synthetic checks without a phone or a model session."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
CHECKS = '''advice ahead availability completion context device_tools draft_route extreme field
followup goal_scope jarvis lifecycle limits live live_cancel long_input model_rounds objectives opening outcome pages phone
preference prompt_pipe rank reconnect replan return route runtime scan scroll server_stream
session speed supervisor targets trace traffic valid_text view_path visual_itinerary warm_model cancel_poll brief_cache goal_checks
shell_recovery screen_changes idle text_hint_source nested_output catalog_pages inline plan shell'''.split()


JVM_CHECKS = ['reply_wake','slot_memo','typed_numbers','link_codec']


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--timings',action='store_true',help='Show wall-clock time per suite, including process startup.')
    parser.add_argument('--java',action='store_true',help='Include the compiled JVM transport/input fixtures (requires a JDK, no Android SDK).')
    parser.add_argument('--list',action='store_true',help='List portable suites without starting any process.')
    parser.add_argument('--only',nargs='+',choices=CHECKS+JVM_CHECKS,help='Run these exact suites in the usual isolated workspace.')
    args=parser.parse_args()
    if args.list:
        print('\n'.join(CHECKS+(JVM_CHECKS if args.java else [])));return False
    selected=list(dict.fromkeys((args.only or CHECKS)+(JVM_CHECKS if args.java else [])))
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
        for name in selected:
            started=time.monotonic()
            try:
                result = subprocess.run(
                    [sys.executable, 'tests/check_' + name + '.py'], cwd=root / 'ai-knop',
                    env=env, text=True, capture_output=True, timeout=30,
                )
            except subprocess.TimeoutExpired:
                failures.append((name, 'Tijdslimiet van 30 seconden bereikt.'))
                print('FAIL', name, 'timeout', flush=True)
                continue
            if result.returncode:
                failures.append((name, result.stderr or result.stdout))
            duration=f' {time.monotonic()-started:.3f}s' if args.timings else ''
            print('FAIL' if result.returncode else 'OK',name+duration,flush=True)
    for name, message in failures:
        print('\n--- ' + name + ' ---\n' + message, file=sys.stderr)
    print(f'{len(selected)-len(failures)}/{len(selected)} controles geslaagd.')
    return bool(failures)


if __name__ == '__main__':
    sys.exit(main())
