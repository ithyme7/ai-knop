"""Actual Android study-scope component controls on one owned synthetic AVD.
No model/peer, app automation, real user data, physical device, or speed score.
"""
import json
import re
import secrets
import subprocess
import sys
import time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'emulator'))
from smoke import Emulator,CORPUS,PKGS

CLIENT='nl.lokaal.aiknop'
SERVICE=CLIENT+'/nl.lokaal.aiknop.StudyScopeProbe'
STUDY='f1941bb90e05594f2a5f3cc8e960d0c6b9c6330e'
SCHEDULE=('bind_a','stale_a','bind_b','same_a','stop_a','wrong_sign_a','restored_a','other_b','fresh_a')
POSITIVE={'bind_a','bind_b','same_a','stop_a','other_b','fresh_a'}
NEGATIVE={'wrong_sign_a','restored_a'}
FORBIDDEN={'attempt','accepted','rejected','touch_down','touch_up','system_back','fixture_invalid'}

def users(emu):
    output=emu.call('shell','pm','list','users')
    ids=re.findall(r'UserInfo\{(\d+):',output)
    if ids!=['0'] or emu.call('shell','am','get-current-user').strip()!='0':
        raise RuntimeError('not the isolated single-user emulator')
    if emu.call('shell','pm','list','packages','com.termux').strip():
        raise RuntimeError('unexpected model peer or real Termux')

def private(emu,name):
    try:return json.loads(emu.call('shell','run-as',CLIENT,'cat','files/'+name))
    except (RuntimeError,json.JSONDecodeError):return None

def wait_private(emu,name,timeout=25):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        result=private(emu,name)
        if result is not None:return result
        time.sleep(.1)
    raise RuntimeError('missing isolated scope marker '+name)

def start_service(emu):
    emu.guard();users(emu)
    out=emu.call('shell','am','start','-W','-n',CLIENT+'/nl.lokaal.aiknop.Main')
    if 'Status: ok' not in out:raise RuntimeError('test client did not start')
    emu.call('shell','settings','put','secure','enabled_accessibility_services',SERVICE)
    emu.call('shell','settings','put','secure','accessibility_enabled','1')
    ready=wait_private(emu,'scope-ready.json',45)
    if not ready.get('ready') or not isinstance(ready.get('process'),str):raise RuntimeError('test service unavailable')
    return ready['process']

def restart_service(emu):
    emu.guard()
    emu.call('shell','settings','delete','secure','enabled_accessibility_services')
    emu.call('shell','settings','put','secure','accessibility_enabled','0')
    emu.call('shell','am','force-stop',CLIENT)
    emu.call('shell','run-as',CLIENT,'rm','-f','files/scope-ready.json','files/scope-result.json','files/scope-request.json')
    return start_service(emu)

def fixture(emu,side,nonce):
    pkg=PKGS[side]
    emu.call('shell','am','force-stop',pkg)
    if 'Success' not in emu.call('shell','pm','clear',pkg):
        raise RuntimeError('controlled fixture reset failed')
    data=subprocess.check_output(['node',str(CORPUS/'renderer.mjs'),'42','case-0060',nonce,side],timeout=30)
    emu.config(side,data);emu.start(side)
    # Independent renderer focus/ready journal, not the study scope's result.
    end=time.monotonic()+15
    while time.monotonic()<end:
        try:
            events=[json.loads(line) for line in emu.journal(side).splitlines()]
            if any(e.get('kind')=='frame_ready' for e in events) and any(
                e.get('kind') in ('frame_ready','window_focus') and e.get('focused') is True for e in events):
                return
        except (RuntimeError,json.JSONDecodeError):pass
        time.sleep(.1)
    raise RuntimeError('fixture never became independently ready and focused')

def one(emu,variant,process):
    emu.guard();users(emu)
    side='b' if variant in ('stale_a','bind_b','other_b') else 'a'
    nonce=secrets.token_hex(16)
    fixture(emu,side,nonce)
    emu.call('shell','run-as',CLIENT,'rm','-f','files/scope-result.json')
    data=json.dumps(dict(nonce=nonce,variant=variant),separators=(',',':')).encode()
    emu.call('shell','-T',f"run-as {CLIENT} sh -c 'cat > files/scope-request.tmp && mv files/scope-request.tmp files/scope-request.json'",raw=data)
    result=wait_private(emu,'scope-result.json')
    if result.get('nonce')!=nonce or result.get('variant')!=variant or result.get('process')!=process:
        raise AssertionError('stale or unexpected scope response')
    events=[json.loads(line) for line in emu.journal(side).splitlines()]
    if not events or any(e['seq']!=i+1 or e['trial']!=nonce or e['app']!=side for i,e in enumerate(events)):
        raise AssertionError('unbound fixture observation')
    result['independent_fixture_ready']=any(e['kind']=='frame_ready' for e in events)
    result['independent_fixture_focused']=any(e.get('kind') in ('frame_ready','window_focus') and e.get('focused') is True for e in events)
    result['forbidden_fixture_events']=[e['kind'] for e in events if e['kind'] in FORBIDDEN]
    result['fixture_event_count']=len(events)
    print(json.dumps(result,sort_keys=True),flush=True)
    return result

def reinstall_a(emu,apk):
    emu.guard();users(emu)
    if 'Success' not in emu.call('uninstall',PKGS['a'],timeout=60):
        raise RuntimeError('owned fixture uninstall failed')
    if emu.call('shell','pm','list','packages',PKGS['a']).strip():
        raise RuntimeError('fixture was not removed')
    if 'Success' not in emu.call('install','--no-incremental',str(apk),timeout=60):
        raise RuntimeError('owned fixture install failed')

def correct(r):
    v=r['variant']
    if (r.get('setup_ok') is not True or r.get('model_link_inactive') is not True or
        r.get('physical_device') is not False or r.get('actual_model_calls')!=0 or
        r.get('independent_fixture_ready') is not True or r.get('independent_fixture_focused') is not True or
        r.get('forbidden_fixture_events')!=[]):return False
    if v=='stale_a':
        # The admission helper alone is NOT an exact read proof; current
        # root and original exact source checks are still required.
        return all(r.get(k) is True for k in ('original_pin_retained','stale_root_refused','stale_route_refused'))
    if (r.get('native_scan_ok') is not True or r.get('no_run_or_model') is not True or
        any(type(r.get(k)) is not int or r[k]<0 for k in ('narrow_scope_ns','route_scope_ns'))):return False
    expected=v in POSITIVE
    if r.get('exact_narrow_eligible') is not expected or r.get('route_scope_verified') is not expected:return False
    controls={'bind_a':('wrong_approved_refused','changed_bounds_refused','direct_off_refused'),
        'bind_b':('distinct_fixture_keys',),'same_a':('same_fixture_key',),
        'stop_a':('same_fixture_key','actual_stop_clicked','stop_epoch_changed','stop_cleared_target','stop_scope_refused'),
        'other_b':('unrelated_fixture_unaffected',)}
    return all(r.get(k) is True for k in controls.get(v,()))

def validate(rows):
    if [r['variant'] for r in rows]!=list(SCHEDULE) or len({r['nonce'] for r in rows})!=len(SCHEDULE):
        raise AssertionError('missing, duplicate or reordered trial')
    first=rows[0]['process']
    if not first or any(r['process']!=first for r in rows[:-1]) or rows[-1]['process']==first:
        raise AssertionError('scope session unexpectedly restarted or failed to restart')
    if not all(correct(r) for r in rows):raise AssertionError('native study scope control failed')

def main(emu,client,original,alternate):
    emu.guard();users(emu)
    if emu.call('shell','pm','list','packages',CLIENT).strip():
        raise RuntimeError('never replace an existing AI-knop package')
    before=emu.call('shell','settings','get','secure','enabled_accessibility_services').strip()
    enabled=emu.call('shell','settings','get','secure','accessibility_enabled').strip()
    if before not in ('','null') or enabled not in ('0','null',''):raise RuntimeError('unexpected accessibility state')
    installed=False;changed=False;rows=[]
    try:
        if 'Success' not in emu.call('install','--no-incremental',str(client),timeout=60):
            raise RuntimeError('isolated scope client install failed')
        installed=True;changed=True
        process=start_service(emu)
        for variant in SCHEDULE:
            if variant=='wrong_sign_a':reinstall_a(emu,alternate)
            if variant=='restored_a':reinstall_a(emu,original)
            if variant=='fresh_a':
                new=restart_service(emu)
                if new==process:raise AssertionError('process restart missing')
                process=new
            rows.append(one(emu,variant,process))
        print(json.dumps(dict(measurement='actual Android study scope component, two fixture packages, no agent task',
            study_recipe=STUDY,trials=len(rows),correct_controls=sum(correct(r) for r in rows),
            actual_model_calls=0,physical_device_runs=0,speedup_ratio=None),indent=2))
        validate(rows)
    finally:
        had_error=sys.exc_info()[0] is not None
        try:
            emu.guard()
            if changed:
                emu.call('shell','settings','delete','secure','enabled_accessibility_services')
                if enabled=='0':emu.call('shell','settings','put','secure','accessibility_enabled','0')
                else:emu.call('shell','settings','delete','secure','accessibility_enabled')
            if installed:emu.call('uninstall',CLIENT,timeout=60)
        except RuntimeError as err:
            print('Owned emulator cleanup unavailable:',err,flush=True)
            if not had_error:raise

if __name__=='__main__':
    if len(sys.argv)!=7:raise SystemExit('usage: probe.py ADB SERIAL OWNED_AVD CLIENT SAME_SIGNED_A OTHER_SIGNED_A')
    main(Emulator(*sys.argv[1:4]),*map(Path,sys.argv[4:]))
