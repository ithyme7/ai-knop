"""External UI smoke on complete unsigned-study APKs, signed only for one owned
CI emulator. No app instrumentation, model peer, task submission or real device.
"""
import json
import re
import secrets
import sys
import time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'emulator'))
from smoke import Emulator,PKGS
import importlib.util
scope_path=Path(__file__).resolve().parents[1]/'native-study-scope'/'probe.py'
spec=importlib.util.spec_from_file_location('study_scope_fixture',scope_path)
scope=importlib.util.module_from_spec(spec);spec.loader.exec_module(scope)
fixture,users,FORBIDDEN=scope.fixture,scope.users,scope.FORBIDDEN
CLIENT='nl.lokaal.aiknop'
OBSERVER='nl.routeproef.observer'
SERVICE=CLIENT+'/.Controls'
INSTRUMENT=OBSERVER+'/nl.routeproef.observer.StudyObserver'
RECIPE='e5a468f42417fe57c8a0094a47a43920ec05a06b'

def assert_absent(emu,pkg):
    if emu.call('shell','pm','list','packages',pkg).strip():
        raise RuntimeError('refuse existing package '+pkg)

def decode_report(text):
    lines=[line.removeprefix('INSTRUMENTATION_RESULT: json=') for line in text.splitlines()
           if line.startswith('INSTRUMENTATION_RESULT: json=')]
    if len(lines)!=1:raise RuntimeError('missing independent instrumentation result')
    return json.loads(lines[0]),text.count('INSTRUMENTATION_CODE: -1')==1

def parse_report(text):
    report,finished=decode_report(text)
    required=('initial_overlay','editor_open','text_verified','stop_clicked','editor_closed','idle_restored')
    passed=(finished and all(report.get(k) is True for k in required) and
        report.get('actual_task_submitted') is False and report.get('actual_model_calls')==0 and
        report.get('physical_device') is False and all(type(report.get(k)) is int and report[k]>=0
        for k in ('open_to_editor_observed_ns','stop_to_idle_observed_ns')))
    return report,passed

def enabled(emu):
    value=emu.call('shell','settings','get','secure','enabled_accessibility_services').strip().split(':')
    return SERVICE in value or CLIENT+'/nl.lokaal.aiknop.Controls' in value

def enable(emu):
    emu.call('shell','settings','put','secure','enabled_accessibility_services',SERVICE)
    emu.call('shell','settings','put','secure','accessibility_enabled','1')
    end=time.monotonic()+6
    while time.monotonic()<end:
        bound='ServiceRecord' in emu.call('shell','dumpsys','activity','services',SERVICE)
        if enabled(emu) and bound:
            time.sleep(.8);return
        time.sleep(.25)

def readiness(emu):
    # Startup is separately visible and cannot become a task timing.
    # Retry only once before composer input, retaining both observations.
    attempts=[]
    for number in range(2):
        emu.guard();enable(emu)
        out=emu.call('shell','am','instrument','-w','-e','mode','ready',INSTRUMENT,timeout=40)
        report,finished=decode_report(out)
        report['setting_retained']=enabled(emu)
        report['ready']=bool(finished and report.get('initial_overlay') is True and
            report.get('ready_only') is True and report['setting_retained'])
        attempts.append(report)
        if report['ready']:break
        if number==0:
            emu.call('shell','settings','delete','secure','enabled_accessibility_services')
            emu.call('shell','settings','put','secure','accessibility_enabled','0')
            time.sleep(1)
    return attempts

def lane(emu,name,apk):
    emu.guard();users(emu);assert_absent(emu,CLIENT)
    installed=False;changed=False
    try:
        if 'Success' not in emu.call('install','--no-incremental',str(apk),timeout=60):
            raise RuntimeError('isolated full application install failed')
        installed=True
        out=emu.call('shell','am','start','-W','-n',CLIENT+'/nl.lokaal.aiknop.Main')
        if 'Status: ok' not in out:raise RuntimeError('full application launch failed')
        nonce=secrets.token_hex(16)
        fixture(emu,'a',nonce)
        changed=True
        attempts=readiness(emu)
        if attempts[-1]['ready']:
            out=emu.call('shell','am','instrument','-w',INSTRUMENT,timeout=40)
            report,passed=parse_report(out)
        else:
            report,passed={'failed_stage':'observer_startup'},False
        report['startup_attempts']=attempts
        journal=[json.loads(line) for line in emu.journal('a').splitlines()]
        bound=bool(journal) and all(e['trial']==nonce and e['app']=='a' and e['seq']==i+1 for i,e in enumerate(journal))
        forbidden=[e['kind'] for e in journal if e['kind'] in FORBIDDEN]
        retained=enabled(emu)
        report.update(lane=name,fixture_bound=bound,fixture_events=len(journal),forbidden_fixture_events=forbidden,
            accessibility_setting_retained=retained,passed=bool(passed and bound and not forbidden and retained))
        print(json.dumps(report,sort_keys=True),flush=True)
        return report
    finally:
        emu.guard()
        if changed:
            emu.call('shell','settings','delete','secure','enabled_accessibility_services')
            emu.call('shell','settings','put','secure','accessibility_enabled','0')
        if installed:emu.call('uninstall',CLIENT,timeout=60)

def main(emu,baseline,candidate,observer):
    emu.guard();users(emu)
    for pkg in (CLIENT,OBSERVER):assert_absent(emu,pkg)
    if emu.call('shell','settings','get','secure','enabled_accessibility_services').strip() not in ('','null'):
        raise RuntimeError('unexpected preexisting accessibility service')
    installed=False;rows=[]
    try:
        if 'Success' not in emu.call('install','--no-incremental',str(observer),timeout=60):
            raise RuntimeError('independent observer install failed')
        installed=True
        for name,apk in (('candidate',candidate),('baseline',baseline)):
            rows.append(lane(emu,name,apk))
        print(json.dumps(dict(measurement='complete paired study APK independent composer/STOP UI smoke; not a task',
            recipe=RECIPE,controls_passed=sum(r['passed'] for r in rows),trials=len(rows),actual_model_calls=0,
            physical_device_runs=0,speedup_ratio=None),indent=2))
        if not all(r['passed'] for r in rows):raise AssertionError('external UI smoke failed')
    finally:
        emu.guard()
        if installed:emu.call('uninstall',OBSERVER,timeout=60)

if __name__=='__main__':
    if len(sys.argv)!=7:raise SystemExit('usage: probe.py ADB SERIAL OWNED_AVD BASELINE CANDIDATE OBSERVER')
    main(Emulator(*sys.argv[1:4]),*map(Path,sys.argv[4:]))
