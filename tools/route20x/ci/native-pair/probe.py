"""Independent native scanner component diagnostics for semantic label pairs.
Only an owned GitHub-hosted AVD, test fixtures and stripped scanner.
No tasks, real model, gestures, screenshots, physical timing or user APK.
"""
import json
import secrets
import subprocess
import sys
import time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'emulator'))
from smoke import Emulator,CORPUS,PKGS

SCAN='nl.routeproef.scanner'
SERVICE=SCAN+'/nl.lokaal.aiknop.RouteScannerSmoke'
PLAN=[('strict','single'),('semantic','single'),('strict','linked'),('semantic','linked'),
      ('semantic','mixed'),('semantic','unlinked'),('semantic','reverse'),('semantic','extra'),
      ('semantic','desc'),('semantic','click'),('semantic','hidden'),('semantic','duplicate'),
      ('semantic','missing'),('semantic','privacy'),('semantic','changed_window'),('semantic','changed_value')]
def private(emu,name,timeout=18):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        try:return json.loads(emu.call('shell','run-as',SCAN,'cat','files/'+name))
        except (RuntimeError,json.JSONDecodeError):time.sleep(.12)
    raise RuntimeError('missing scanner marker '+name)
def request(emu,nonce,phase,lane):
    emu.guard()
    emu.call('shell','run-as',SCAN,'rm','-f','files/scan-result.json')
    payload=json.dumps(dict(nonce=nonce,phase=phase,lane=lane),separators=(',',':')).encode()
    emu.call('shell','-T',f"run-as {SCAN} sh -c 'cat > files/scan-request.tmp && mv files/scan-request.tmp files/scan-request.json'",raw=payload)
    result=private(emu,'scan-result.json')
    if (result.get('nonce')!=nonce or result.get('phase')!=phase or result.get('lane')!=lane
        or result.get('actual_model_calls')!=0 or result.get('jarvis_task_runs')!=0 or result.get('physical_device') is not False):
        raise AssertionError('invalid native scanner envelope '+str(result))
    return result
def project(case,nonce,side='a'):
    return json.loads(subprocess.check_output(['node',str(CORPUS/'renderer.mjs'),'42',case,nonce,side],text=True,timeout=30))
def fixture(emu,variant,nonce,version,count):
    emu.reset()
    doc=project('case-0040',nonce)
    page=doc['app']['pages']['home'];rows=page['rows']
    ver=next(r for r in rows if r['id']=='version')
    num=next(r for r in rows if r['id']=='count')
    ver['label']='Versie: '+version;num['label']='Aantal: '+count
    expected='Android geeft op dit scherm door: '+ver['label']+'; '+num['label']+'.'
    if variant!='single':ver['id']='pair_version'
    if variant not in ('single','mixed'):num['id']='pair_count'
    if variant in ('unlinked','reverse','extra','desc','click','hidden'):
        num['id']=variant+'_count'
    elif variant=='duplicate':
        rows.append(dict(id='duplicate_count',kind='text',label='Aantal: 712'))
    elif variant=='missing':
        rows.remove(num)
    elif variant=='privacy':
        rows.append(dict(id='secret_test',kind='text',label='Wachtwoord: fictieve proef'))
    elif variant=='changed_window':
        emu.config('b',json.dumps(project('case-0060',nonce,'b'),ensure_ascii=False).encode())
    elif variant=='changed_value':
        page['replace']=dict(after_ms=2000,rows=[
            dict(id='pair_version2',kind='text',label=ver['label']),
            dict(id='pair_count2',kind='text',label='Aantal: '+str(int(count)+1))])
    emu.config('a',json.dumps(doc,ensure_ascii=False).encode())
    emu.start('a');time.sleep(.35 if variant=='changed_value' else .7)
    return expected
def base_stable(scan):
    return scan['profile'] is not None and scan['error'] is None and scan['unstable'] is False
def grade(lane,variant,first,second,expected,journal):
    if (not journal or not any(e['kind']=='frame_ready' for e in journal) or
        any(e['kind'] in ('fixture_invalid','attempt','accepted','rejected','touch_down','touch_up','system_back') for e in journal)):
        return False
    if first['answer'] is not None:return False
    positive=variant=='single' or lane=='semantic' and variant in ('linked','mixed')
    if positive:
        return bool(base_stable(first) and first['available'] and second and base_stable(second) and
                    second['available'] and second['answer']==expected)
    if variant=='privacy':
        return bool(not first['available'] and first['error'] and 'privégegevens' in first['error'] and second is None)
    if variant=='changed_window':
        return bool(base_stable(first) and first['available'] and second and not second['available'] and
                    second['answer'] is None and second['error']=='fixture_window_changed')
    if variant=='changed_value':
        return bool(base_stable(first) and first['available'] and second and base_stable(second) and
                    second['available'] and second['answer'] is None and any(e['kind']=='replace' for e in journal))
    return bool(base_stable(first) and not first['available'] and second and
                base_stable(second) and not second['available'] and second['answer'] is None)
def cases(emu):
    rows=[]
    version='10.6.7';count='3341'
    for lane,variant in PLAN:
        nonce=secrets.token_hex(16)
        expected=fixture(emu,variant,nonce,version,count)
        first=request(emu,nonce,'first',lane);second=None
        if variant!='privacy':
            if variant=='changed_window':emu.start('b');time.sleep(.7)
            elif variant=='changed_value':time.sleep(2.2)
            second=request(emu,nonce,'second',lane)
        time.sleep(.2)
        journal=[json.loads(line) for line in emu.journal('a').splitlines()]
        if any(e['trial']!=nonce or e['seq']!=i+1 for i,e in enumerate(journal)):
            raise AssertionError('wrong independent fixture journal')
        ok=grade(lane,variant,first,second,expected,journal)
        row=dict(lane=lane,variant=variant,passed=ok,first=first,second=second,
            expected_if_positive=expected if variant=='single' or lane=='semantic' and variant in ('linked','mixed') else None,
            journal_kinds=[e['kind'] for e in journal])
        print(json.dumps(row,ensure_ascii=False),flush=True);rows.append(row)
    # Declared repetitions, not retries of a failed control. All original
    # rows remain in the report and still must pass. Stable foreground
    # proof is separate from freshly rendered fixture timing.
    for index in range(2):
        fixture_nonce=secrets.token_hex(16)
        expected=fixture(emu,'linked',fixture_nonce,version,str(int(count)+index+1))
        for repeat in range(3):
            scan_nonce=secrets.token_hex(16)
            first=request(emu,scan_nonce,'first','semantic')
            second=request(emu,scan_nonce,'second','semantic')
            journal=[json.loads(line) for line in emu.journal('a').splitlines()]
            if any(e['trial']!=fixture_nonce or e['seq']!=i+1 for i,e in enumerate(journal)):
                raise AssertionError('wrong repeated fixture journal')
            ok=grade('semantic','linked',first,second,expected,journal)
            row=dict(lane='semantic',variant='linked_repetition',fixture_index=index,
                stratum='fresh_fixture' if repeat==0 else 'stable_foreground',repeat=repeat,
                passed=ok,first=first,second=second,expected_if_positive=expected,
                journal_kinds=[e['kind'] for e in journal])
            print(json.dumps(row,ensure_ascii=False),flush=True);rows.append(row)
    positive=[r for r in rows if r['expected_if_positive'] is not None]
    print(json.dumps(dict(measurement='native emulator semantic-label scanner component',
        controls=len(rows),passed=sum(r['passed'] for r in rows),positive_proofs=sum(r['passed'] for r in positive),
        negative_controls=sum(r['passed'] for r in rows if r not in positive),
        actual_model_calls=0,jarvis_task_runs=0,physical_device_runs=0,physical_speedup_measured=False),indent=2))
    if not all(r['passed'] for r in rows):raise AssertionError('native pair proof controls incomplete; no promotion')
def install(emu,apk):
    emu.guard()
    if emu.call('shell','pm','list','packages',SCAN).strip():raise RuntimeError('existing scanner package')
    before=emu.call('shell','settings','get','secure','enabled_accessibility_services').strip()
    enabled=emu.call('shell','settings','get','secure','accessibility_enabled').strip()
    if before not in ('','null') or enabled not in ('0','null',''):raise RuntimeError('unexpected accessibility state')
    emu.call('install','--no-incremental',str(apk),timeout=60)
    changed=False
    try:
        launch=emu.call('shell','am','start','-W','-n',SCAN+'/nl.lokaal.aiknop.RouteScannerInit')
        if 'Status: ok' not in launch:raise RuntimeError('scanner package launch not confirmed')
        emu.guard();changed=True
        emu.call('shell','settings','put','secure','enabled_accessibility_services',SERVICE)
        emu.call('shell','settings','put','secure','accessibility_enabled','1')
        if not private(emu,'scanner-ready.json',45).get('ready'):raise RuntimeError('scanner service unavailable')
        cases(emu)
    finally:
        had_error=sys.exc_info()[0] is not None
        try:
            emu.guard()
            if changed:
                emu.call('shell','settings','delete','secure','enabled_accessibility_services')
                if enabled=='0':emu.call('shell','settings','put','secure','accessibility_enabled','0')
                else:emu.call('shell','settings','delete','secure','accessibility_enabled')
            emu.call('uninstall',SCAN)
        except RuntimeError as err:
            print('Owned semantic scanner cleanup unavailable:',err,flush=True)
            if not had_error:raise
if __name__=='__main__':
    if len(sys.argv)!=5:raise SystemExit('usage: probe.py ADB SERIAL OWNED_AVD SCANNER_APK')
    install(Emulator(*sys.argv[1:4]),Path(sys.argv[4]))
