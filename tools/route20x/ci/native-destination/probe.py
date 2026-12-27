"""Independent native scanner component diagnostics for already-visible destination headings.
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
VARIANTS=('heading','wrong_heading','plain_text','duplicate_text','clickable_match','changed_window','changed_content','privacy','heading_repeat_one','heading_repeat_two')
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
def fixture(emu,variant,nonce):
    emu.reset()
    doc=project('case-0040',nonce)
    page=doc['app']['pages']['home'];rows=page['rows']
    page['title']='Details' if variant in ('wrong_heading','plain_text') else 'Collecties'
    if variant in ('plain_text','duplicate_text'):
        rows.append(dict(id='plain_target',kind='text',label='Collecties'))
    elif variant=='clickable_match':
        rows.append(dict(id='target_button',kind='button',label='Collecties',to='home',delay_ms=0))
    elif variant=='changed_window':
        emu.config('b',json.dumps(project('case-0060',nonce,'b'),ensure_ascii=False).encode())
    elif variant=='changed_content':
        page['replace']=dict(after_ms=2000,rows=[dict(id='new_duplicate',kind='text',label='Collecties')])
    elif variant=='privacy':
        rows.append(dict(id='secret_test',kind='text',label='Wachtwoord: fictieve proef'))
    emu.config('a',json.dumps(doc,ensure_ascii=False).encode())
    emu.start('a');time.sleep(.35 if variant=='changed_content' else .7)
def stable(scan):return scan is not None and scan['profile'] is not None and scan['error'] is None
def grade(variant,first,second,journal):
    if (not journal or not any(e['kind']=='frame_ready' for e in journal) or
        any(e['kind'] in ('fixture_invalid','attempt','accepted','rejected','touch_down','touch_up','system_back') for e in journal)):
        return False
    if first['answer'] is not None:return False
    if variant.startswith('heading'):
        return bool(stable(first) and first['available'] and stable(second) and second['available'] and second['answer']=='Collecties')
    if variant=='privacy':
        return bool(not first['available'] and first['error'] and 'privégegevens' in first['error'] and second is None)
    if variant=='changed_window':
        return bool(stable(first) and first['available'] and second and not second['available'] and
                    second['answer'] is None and second['error']=='fixture_window_changed')
    if variant=='changed_content':
        return bool(stable(first) and first['available'] and stable(second) and not second['available'] and
                    second['answer'] is None and any(e['kind']=='replace' for e in journal))
    return bool(stable(first) and not first['available'] and stable(second) and not second['available'] and second['answer'] is None)
def cases(emu):
    rows=[]
    for variant in VARIANTS:
        nonce=secrets.token_hex(16)
        fixture(emu,variant,nonce)
        first=request(emu,nonce,'first','destination');second=None
        if variant!='privacy':
            if variant=='changed_window':emu.start('b');time.sleep(.7)
            elif variant=='changed_content':time.sleep(2.4)
            second=request(emu,nonce,'second','destination')
        time.sleep(.2)
        journal=[json.loads(line) for line in emu.journal('a').splitlines()]
        if any(e['trial']!=nonce or e['seq']!=i+1 for i,e in enumerate(journal)):
            raise AssertionError('wrong independent fixture journal')
        ok=grade(variant,first,second,journal)
        row=dict(variant=variant,passed=ok,first=first,second=second,journal_kinds=[e['kind'] for e in journal])
        print(json.dumps(row,ensure_ascii=False),flush=True);rows.append(row)
    print(json.dumps(dict(measurement='native emulator current-destination scanner component',
        controls=len(rows),passed=sum(r['passed'] for r in rows),
        actual_model_calls=0,jarvis_task_runs=0,physical_device_runs=0,physical_speedup_measured=False),indent=2))
    if not all(r['passed'] for r in rows):raise AssertionError('native destination proof controls incomplete; no promotion')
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
    except Exception:
        # Owned synthetic emulator only. Capture only the scanner/runtime
        # error tags before cleanup, not general logcat or user information.
        try:
            emu.guard()
            print('Scanner service startup/runtime diagnostics:',flush=True)
            print(emu.call('logcat','-d','-t','150','-s','RouteScannerSmoke:V','AndroidRuntime:E')[-12000:],flush=True)
            print('Enabled service:',emu.call('shell','settings','get','secure','enabled_accessibility_services').strip(),flush=True)
        except RuntimeError as err:print('Owned diagnostic unavailable:',err,flush=True)
        raise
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
            print('Owned destination scanner cleanup unavailable:',err,flush=True)
            if not had_error:raise
if __name__=='__main__':
    if len(sys.argv)!=5:raise SystemExit('usage: probe.py ADB SERIAL OWNED_AVD SCANNER_APK')
    install(Emulator(*sys.argv[1:4]),Path(sys.argv[4]))
