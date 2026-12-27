"""Real pinned LiveScreen exact-read proof on synthetic native emulator scenes.
Not a Jarvis task, model connection, physical timing, or task acceptance test.
"""
import json
import secrets
import statistics
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'emulator'))
from smoke import Emulator, CORPUS, PKGS

SCAN='nl.routeproef.scanner'
SERVICE=SCAN+'/nl.lokaal.aiknop.RouteScannerSmoke'

def private_json(emu,name,timeout=15):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        try:
            return json.loads(emu.call('shell','run-as',SCAN,'cat','files/'+name))
        except (RuntimeError,json.JSONDecodeError):
            time.sleep(.15)
    raise RuntimeError('missing scanner private response: '+name)

def request(emu,nonce,phase):
    emu.guard()
    emu.call('shell','run-as',SCAN,'rm','-f','files/scan-result.json')
    data=json.dumps(dict(nonce=nonce,phase=phase),separators=(',',':')).encode()
    emu.call('shell','-T',f"run-as {SCAN} sh -c 'cat > files/scan-request.tmp && mv files/scan-request.tmp files/scan-request.json'",raw=data)
    result=private_json(emu,'scan-result.json')
    if result.get('nonce')!=nonce or result.get('phase')!=phase:
        raise RuntimeError('unexpected scanner result: '+str(result))
    if result['actual_model_calls'] or result['jarvis_task_runs'] or result['physical_device']:
        raise RuntimeError('invalid measurement classification')
    return result

def project(case,nonce,side='a'):
    return json.loads(subprocess.check_output(['node',str(CORPUS/'renderer.mjs'),'42',case,nonce,side],text=True,timeout=30))

def install(emu,apk):
    emu.guard()
    before=emu.call('shell','settings','get','secure','enabled_accessibility_services').strip()
    enabled=emu.call('shell','settings','get','secure','accessibility_enabled').strip()
    if before not in ('','null') or enabled not in ('0','null',''):
        raise RuntimeError('refusing to alter an emulator with an existing accessibility service')
    emu.call('install',str(apk),timeout=60)
    try:
        # A newly installed app may be in the stopped state until first launch.
        launch=emu.call('shell','am','start','-W','-n',SCAN+'/nl.lokaal.aiknop.RouteScannerInit')
        if 'Status: ok' not in launch:raise RuntimeError('test package launch not confirmed: '+launch[:200])
        print('Scanner test package launched',flush=True)
        # Only the owned, dedicated CI emulator, previously empty state.
        emu.guard()
        emu.call('shell','settings','put','secure','enabled_accessibility_services',SERVICE)
        emu.call('shell','settings','put','secure','accessibility_enabled','1')
        try:
            if not private_json(emu,'scanner-ready.json',45).get('ready'):
                raise RuntimeError('scanner overlay service not ready')
        except Exception:
            # Owned synthetic emulator only. Narrow startup diagnostics, no
            # screen text, input payloads or real user account information.
            for cmd in (('shell','settings','get','secure','enabled_accessibility_services'),
                        ('shell','dumpsys','accessibility'),('logcat','-d','-t','300')):
                try:
                    output=emu.call(*cmd)
                    if cmd[1]=='settings':print('Enabled service:',output.strip(),flush=True)
                    else:
                        selected=[line for line in output.splitlines() if any(key in line for key in
                            ('nl.routeproef.scanner','RouteScannerSmoke','AndroidRuntime','AccessibilityManagerService','mBoundServices','mEnabledServices','mBindingServices'))]
                        print('\n'.join(selected[-50:]),flush=True)
                except RuntimeError as err:print('Startup diagnostic unavailable:',err,flush=True)
            raise
        cases(emu)
    finally:
        emu.guard()
        emu.call('shell','settings','delete','secure','enabled_accessibility_services')
        if enabled=='0':
            emu.call('shell','settings','put','secure','accessibility_enabled','0')
        else:
            emu.call('shell','settings','delete','secure','accessibility_enabled')
        emu.call('uninstall',SCAN)

def cases(emu):
    results=[]
    for variant in ('clean','missing','duplicate','invalid','clickable','privacy','changed_window'):
        emu.reset();nonce=secrets.token_hex(16)
        fixture=project('case-0040',nonce)
        rows=fixture['app']['pages']['home']['rows']
        version=next(r['label'] for r in rows if r['id']=='version')
        count=next(r for r in rows if r['id']=='count')
        expected='Android geeft op dit scherm door: '+version+'; '+count['label']+'.'
        if variant=='missing':
            rows.remove(count)
        elif variant=='duplicate':
            rows.append(dict(id='duplicate_count',kind='text',label='Aantal: 712'))
        elif variant=='invalid':
            count['label']='Aantal: negen'
        elif variant=='clickable':
            count.update(kind='button',to='home',delay_ms=0)
        elif variant=='privacy':
            rows.append(dict(id='secret_test',kind='text',label='Wachtwoord: fictieve proef'))
        emu.config('a',json.dumps(fixture,ensure_ascii=False).encode())
        if variant=='changed_window':
            other=project('case-0060',nonce,'b')
            emu.config('b',json.dumps(other,ensure_ascii=False).encode())
        emu.start('a')
        time.sleep(1)
        first=request(emu,nonce,'first')
        second=None
        if variant=='privacy':
            if first['available'] or first['answer'] is not None or not first['error'] or 'privégegevens' not in first['error']:
                raise AssertionError('privacy control did not reject full native scan '+json.dumps(first,ensure_ascii=False))
        elif variant in ('clean','changed_window'):
            if not first['available'] or first['unstable'] or first['error'] is not None:
                raise AssertionError('clean native first scan did not prove the observation '+json.dumps(first,ensure_ascii=False))
            if variant=='changed_window':
                emu.start('b');time.sleep(1)
            second=request(emu,nonce,'second')
            if variant=='clean':
                if not second['available'] or second['unstable'] or second['error'] is not None or second['answer']!=expected:
                    raise AssertionError('native two-scan confirmation mismatch '+json.dumps(second,ensure_ascii=False))
            elif second['available'] or second['answer'] is not None or second['error']!='fixture_window_changed':
                raise AssertionError('changed window was not rejected '+json.dumps(second,ensure_ascii=False))
        else:
            # Abstention must be caused by actual proof validation, not an
            # unavailable scanner or generic Android error.
            if first['available'] or first['unstable'] or first['error'] is not None:
                raise AssertionError('expected completed abstaining native scan '+json.dumps(first,ensure_ascii=False))
            second=request(emu,nonce,'second')
            if second['available'] or second['answer'] is not None or second['error'] is not None:
                raise AssertionError('unsafe proof or failed scanner '+json.dumps(second,ensure_ascii=False))
        result=dict(variant=variant,first=first,second=second)
        results.append(result)
        print(json.dumps(result,ensure_ascii=False),flush=True)
    times=[x['first']['scan_elapsed_ns'] for x in results if x['first']['scan_elapsed_ns']>0]
    print(json.dumps(dict(measurement='actual Android emulator scanner component only',
        controls=len(results),positive_two_scan_proofs=1,negative_controls=len(results)-1,
        first_scan_median_ms=statistics.median(times)/1_000_000,
        physical_device_runs=0,actual_model_calls=0,jarvis_task_runs=0,
        physical_speedup_measured=False),indent=2))

if __name__=='__main__':
    if len(sys.argv)!=5:raise SystemExit('usage: probe.py ADB SERIAL OWNED_AVD SCANNER_APK')
    install(Emulator(*sys.argv[1:4]),Path(sys.argv[4]))
