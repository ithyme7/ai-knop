#!/usr/bin/env python3
"""Run the portable synthetic checks without a phone or a model session."""
import argparse
from concurrent.futures import ThreadPoolExecutor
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
    parser.add_argument('--jobs',type=int,default=1,help='Run independent suites concurrently in separate temporary homes (1–8).')
    parser.add_argument('--timings',action='store_true',help='Show wall-clock time per suite, including process startup.')
    parser.add_argument('--java',action='store_true',help='Include the compiled JVM transport/input fixtures (requires a JDK, no Android SDK).')
    parser.add_argument('--list',action='store_true',help='List portable suites without starting any process.')
    parser.add_argument('--only',nargs='+',choices=CHECKS+JVM_CHECKS,help='Run these exact suites in the usual isolated workspace.')
    args=parser.parse_args()
    if not 1<=args.jobs<=8:parser.error("--jobs must be between 1 and 8")
    if args.list:
        print('\n'.join(CHECKS+(JVM_CHECKS if args.java else [])));return False
    selected=list(dict.fromkeys((args.only or CHECKS)+(JVM_CHECKS if args.java else [])))
    failures = []
    def setup(root):
        for name in ('ai-knop','termux'):
            shutil.copytree(ROOT / name,root / name,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
        (root / '.local/share').mkdir(parents=True)
        (root / '.local/share/ai').symlink_to(root / 'termux',target_is_directory=True)
        (root / '.local/bin').symlink_to(root / 'termux/bin',target_is_directory=True)
        (root / 'bin').symlink_to(root / 'termux/bin',target_is_directory=True)
    def run(name,root):
        started=time.monotonic()
        env=dict(os.environ,HOME=str(root),PYTHONDONTWRITEBYTECODE='1')
        try:
            result=subprocess.run([sys.executable,'tests/check_'+name+'.py'],cwd=root/'ai-knop',
                                  env=env,text=True,capture_output=True,timeout=30)
            error=(result.stderr or result.stdout or 'Geen uitvoer.') if result.returncode else ''
        except subprocess.TimeoutExpired:error='Tijdslimiet van 30 seconden bereikt.'
        return name,error,time.monotonic()-started
    def report(result):
        name,error,duration=result
        if error:failures.append((name,error))
        suffix=f' {duration:.3f}s' if args.timings else ''
        print('FAIL' if error else 'OK',name+suffix,flush=True)
    with tempfile.TemporaryDirectory(prefix='ai-knop-checks-') as folder:
        root=Path(folder)
        if args.jobs==1:
            setup(root)
            for name in selected:report(run(name,root))
        else:
            # Tests may write fixtures, temporary HOME state or fake device
            # commands. A separate tree per suite avoids cross-test races.
            def isolated(name):
                target=root/name;target.mkdir();setup(target)
                return run(name,target)
            with ThreadPoolExecutor(max_workers=args.jobs) as pool:
                for result in pool.map(isolated, selected):report(result)
    for name, message in failures:
        print('\n--- ' + name + ' ---\n' + message, file=sys.stderr)
    print(f'{len(selected)-len(failures)}/{len(selected)} controles geslaagd.')
    return bool(failures)


if __name__ == '__main__':
    sys.exit(main())
