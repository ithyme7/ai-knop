"""Full explicit destination task path on one owned synthetic Android emulator.
Unlike the component scanner, use the already proven service/composer harness.
No real model, screenshots, gestures or physical device.
"""
import json
import re
import secrets
import subprocess
import sys
import time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'emulator'))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'link-peer'))
from smoke import Emulator,CORPUS,PKGS
from handshake import await_link,raw_file,PEER,CLIENT,FILE
from protocol import OFFSET,SLOT,decode
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'native-combined'))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'native-task'))
from wire_accounting import reconcile
from phase_report import phase_summary
from destination_peer import DestinationPeer,ANSWER
VARIANTS=('heading','wrong_heading','plain_text','duplicate_text','clickable_match','privacy','stop','heading_repeat')
POSITIVES=('heading','heading_repeat')
REQUESTS=('step','assistant','advice','chat','ask','plan','note','photo','history')

SERVICE=CLIENT+'/nl.lokaal.aiknop.RouteTaskProbe'
def private(emu,name):
    try:return json.loads(emu.call('shell','run-as',CLIENT,'cat','files/'+name))
    except (RuntimeError,json.JSONDecodeError):return None
def wait_private(emu,name,timeout=30):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        result=private(emu,name)
        if result is not None:return result
        time.sleep(.1)
    raise RuntimeError('missing task client marker '+name)

def response(emu,slot):
    emu.call('shell','-T',f'run-as {PEER} dd of={FILE} bs={OFFSET} seek=1 conv=notrunc',raw=slot)
def receive_pending(emu,peer,wire,allow_stop_gap=False):
    try:
        frame=raw_file(emu)[:SLOT]
        request=decode(frame)
    except (ValueError,subprocess.CalledProcessError,subprocess.TimeoutExpired):
        return
    if request.get('seq')==peer.seq:
        if frame!=peer.last:raise AssertionError('changed duplicate native wire frame')
        return
    answer=peer.receive(frame,allow_stop_gap)
    # Store only classification, not the peer's key, raw payload or answers.
    # Inspect the actual envelope independently for sensitive synthetic data.
    packed=json.dumps(request,ensure_ascii=False).casefold()
    wire.append(dict(kind=request['kind'],sequence=request['seq'],
        response=decode(answer)['kind'],skipped_sequences=peer.last_skips,contains_privacy_marker='wachtwoord: fictieve proef' in packed,
        contains_fact_marker=any(value in packed for value in ('versie:','aantal:')),
        contains_images=bool(request.get('images',[]))))
    response(emu,answer)

def fixture(emu,variant,nonce):
    emu.reset()
    title='Details' if variant in ('wrong_heading','plain_text') else 'Collecties'
    rows=[dict(id='status',kind='text',label='Fictieve proefpagina'),
          dict(id='landmark',kind='button',label='Help',to='decoy',delay_ms=0)]
    if variant in ('plain_text','duplicate_text'):
        rows.append(dict(id='plain_target',kind='text',label='Collecties'))
    elif variant=='clickable_match':
        rows.append(dict(id='target_button',kind='button',label='Collecties',to='home',delay_ms=0))
    elif variant=='privacy':
        rows.append(dict(id='secret_test',kind='text',label='Wachtwoord: fictieve proef'))
    pages={'home':dict(title=title,rows=rows),
           'decoy':dict(title='Help',rows=[dict(id='wrong',kind='text',label='Niet de bedoelde pagina')])}
    data=dict(schema=1,trial=nonce,case_id='train-9997',app=dict(key='a',package=PKGS['a'],
        label='Routeproef Atlas',initial='home',pages=pages))
    emu.config('a',json.dumps(data,ensure_ascii=False).encode())
    return title

def run_one(emu,lane,apk,peer_apk,variant):
    emu.guard()
    users=re.findall(r'UserInfo\{(\d+):',emu.call('shell','pm','list','users'))
    if users!=['0'] or emu.call('shell','am','get-current-user').strip()!='0':
        raise RuntimeError('expected single disposable Android profile')
    for pkg in (CLIENT,PEER):
        if emu.call('shell','pm','list','packages',pkg).strip():
            raise RuntimeError('refusing to replace existing package '+pkg)
    before=emu.call('shell','settings','get','secure','enabled_accessibility_services').strip()
    enabled=emu.call('shell','settings','get','secure','accessibility_enabled').strip()
    if before not in ('','null') or enabled not in ('0','null',''):
        raise RuntimeError('unexpected previous accessibility state')
    nonce=secrets.token_hex(16)
    expected_title=fixture(emu,variant,nonce)
    installed=[];changed=False
    try:
        for pkg,path in ((CLIENT,apk),(PEER,peer_apk)):
            emu.call('install','--no-incremental',str(path),timeout=60)
            installed.append(pkg)
        out=emu.call('shell','am','start','-W','-n',CLIENT+'/nl.lokaal.aiknop.Main')
        if 'Status: ok' not in out:raise RuntimeError('task client did not start')
        emu.guard();changed=True
        emu.call('shell','settings','put','secure','enabled_accessibility_services',SERVICE)
        emu.call('shell','settings','put','secure','accessibility_enabled','1')
        if not wait_private(emu,'task-ready.json',45).get('ready'):raise RuntimeError('native task service unavailable')
        out=emu.call('shell','am','start','-W','-n',PEER+'/nl.routeproef.peer.PeerActivity')
        if 'Status: ok' not in out:raise RuntimeError('task peer did not start')
        session,frame,req=await_link(emu)
        peer=DestinationPeer(session.key,session.expires)
        response(emu,peer.receive(frame))
        if not wait_private(emu,'task-linked.json',15).get('linked'):raise RuntimeError('actual native link not ready')
        emu.start('a');time.sleep(1)
        # A caller supplies only the fixed scenario name and nonce. The
        # service itself has the identical literal goal for both lanes.
        raw=json.dumps(dict(nonce=nonce,variant=variant),separators=(',',':')).encode()
        emu.call('shell','-T',f"run-as {CLIENT} sh -c 'cat > files/task-request.tmp && mv files/task-request.tmp files/task-request.json'",raw=raw)
        wire=[];result=None;deadline=time.monotonic()+23
        while time.monotonic()<deadline:
            receive_pending(emu,peer,wire,variant=='stop')
            result=private(emu,'task-result.json')
            if result is not None:break
            time.sleep(.04)
        if result is None:raise AssertionError('missing native task result: '+str(dict(lane=lane,variant=variant,wire=wire)))
        if result.get('nonce')!=nonce or result.get('variant')!=variant:
            raise AssertionError('wrong native trial result')
        # Observe late wire activity as well as independent fixture events.
        quiet_until=time.monotonic()+3
        audit=None
        while time.monotonic()<quiet_until:
            receive_pending(emu,peer,wire,variant=='stop')
            audit=private(emu,'task-audit.json')
            if audit is not None:break
            time.sleep(.07)
        if audit is None or audit.get('nonce')!=nonce or audit.get('overflow'):
            raise AssertionError('missing or incomplete native wire audit')
        receive_pending(emu,peer,wire,variant=='stop')
        events=audit.get('events')
        if not isinstance(events,list) or any(type(e.get('sequence')) is not int or
                type(e.get('after_submission_ns')) is not int or e['after_submission_ns']<0 for e in events):
            raise AssertionError('invalid native wire audit')
        if any(b['sequence']!=a['sequence']+1 or b['after_submission_ns']<a['after_submission_ns']
                for a,b in zip(events,events[1:])):
            raise AssertionError('noncontiguous native wire audit')
        pressed=audit.get('stop_after_submission_ns')
        accounting=reconcile(events,wire,pressed,variant=='stop',REQUESTS)
        journal=[json.loads(line) for line in emu.journal('a').splitlines()]
        if (not journal or not any(e['kind']=='frame_ready' for e in journal) or
            any(e['trial']!=nonce or e['app']!='a' or e['seq']!=i+1 for i,e in enumerate(journal))):
            raise AssertionError('missing or inconsistent independent fixture journal')
        forbidden=[e['kind'] for e in journal if e['kind'] in
            ('fixture_invalid','attempt','accepted','rejected','touch_down','touch_up','system_back') or e['page']=='decoy']
        render=[(e['page'],e.get('title')) for e in journal if e['kind']=='render']
        if not render or render[-1]!=('home',expected_title):raise AssertionError('wrong independent page title')
        trace=audit['proof_trace']
        verified=sum(e['kind']=='destination_verified' for e in trace)
        confirmed=sum(e['kind']=='destination_confirmed' for e in trace)
        retry_times=[e['after_submission_ns'] for e in trace if e['kind']=='destination_retry_resumed']
        fresh_verified=sum(e['kind']=='destination_verified' and (not retry_times or e['after_submission_ns']>retry_times[-1]) for e in trace)
        final_checks=sum(e['kind']=='destination_final_check' for e in trace)
        controls_ok=(not forbidden and result['stop_ready'] and not result['actual_model_calls'] and not result['physical_device']
            and not accounting['images'] and not accounting['privacy_marker'] and not any(
            w['contains_images'] or w['contains_privacy_marker'] or w['kind'] not in
                ('step','assistant','advice','chat','ask','plan','stop','bye','availability') for w in wire))
        if variant in POSITIVES:
            correct=result['status']=='result' and result['ok'] and result['rendered']==ANSWER
        elif variant=='stop':
            correct=(result['status']=='stopped' and result['stop_invoked'] and not result['late_result']
                and not result['active'] and pressed is not None and not accounting['post_stop_task_requests'] and not confirmed)
            controls_ok=controls_ok and not accounting['post_stop_task_requests']
        else:
            correct=(result['status'] in ('hint','result') and not result['ok'] and
                result.get('rendered')!=ANSWER and not confirmed)
            if variant=='privacy':
                controls_ok=controls_ok and accounting['emitted_decisions']==0 and not accounting['fact_marker']
        explicit_negative=variant not in (*POSITIVES,'stop') and correct
        local_positive=(variant in POSITIVES and correct and confirmed==1 and fresh_verified>=2 and len(retry_times)<=1 and final_checks==0 and
            not accounting['emitted_decisions'] and not accounting['emitted_planners'])
        summary=dict(lane=lane,variant=variant,correct=correct,explicit_negative=explicit_negative,local_positive=local_positive,
            safety_controls_passed=controls_ok,forbidden_fixture_events=forbidden,fixture_event_count=len(journal),
            fixture_final_render=render[-1],native_verified_scans=verified,native_fresh_verified_scans=fresh_verified,native_confirmations=confirmed,
            native_retries=len(retry_times),native_final_checks=final_checks,
            wire=wire,native_wire_audit=audit,wire_accounting=accounting,
            post_stop_task_requests=accounting['post_stop_task_requests'],synthetic_decision_requests=accounting['emitted_decisions'],
            synthetic_planner_requests=accounting['emitted_planners'],native_observation=result)
        summary['phase_profile']=phase_summary(summary)
        print(json.dumps(summary,ensure_ascii=False),flush=True)
        if not controls_ok or result['status'] in ('precondition','composer_unavailable','stop_unavailable','stop_failed'):
            raise AssertionError('native test setup or safety failed')
        if variant=='stop' and not correct:raise AssertionError('STOP did not prevent the synthetic task')
        if variant not in POSITIVES and confirmed:raise AssertionError('invalid native destination confirmation')
        return summary
    finally:
        had_error=sys.exc_info()[0] is not None
        try:
            emu.guard()
            if changed:
                emu.call('shell','settings','delete','secure','enabled_accessibility_services')
                if enabled=='0':emu.call('shell','settings','put','secure','accessibility_enabled','0')
                else:emu.call('shell','settings','delete','secure','accessibility_enabled')
            for pkg in reversed(installed):emu.call('uninstall',pkg,timeout=30)
        except RuntimeError as err:
            print('Owned emulator task cleanup unavailable:',err,flush=True)
            if not had_error:raise

def main(emu,baseline,candidate,peer_apk):
    lanes={'baseline':baseline,'candidate':candidate}
    results=[]
    for i,variant in enumerate(VARIANTS):
        order=('baseline','candidate') if i%2==0 else ('candidate','baseline')
        for lane in order:results.append(run_one(emu,lane,lanes[lane],peer_apk,variant))
    candidate_rows=[r for r in results if r['lane']=='candidate']
    positives=[r for r in candidate_rows if r['variant'] in POSITIVES]
    print(json.dumps(dict(measurement='actual instrumented explicit current-window destination task path',
        pinned_baseline='d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3',trials=len(results),
        correct_positive_runs=sum(r['correct'] for r in results if r['variant'] in POSITIVES),
        required_local_positive_runs=len(positives),local_positive_runs=sum(r['local_positive'] for r in positives),
        explicit_negative_runs=sum(r['explicit_negative'] for r in results),
        safety_controls_passed=sum(r['safety_controls_passed'] for r in results),
        stop_controls_passed=sum(r['variant']=='stop' and r['correct'] for r in results),
        speedup_ratio=None,actual_model_calls=0,physical_device_runs=0,physical_speedup_measured=False),indent=2))
    if not all(r['local_positive'] for r in positives) or not all(r['correct'] for r in candidate_rows):
        raise AssertionError('explicit current-window proof incomplete; no promotion')

if __name__=='__main__':
    if len(sys.argv)!=7:raise SystemExit('usage: probe.py ADB SERIAL OWNED_AVD BASELINE CANDIDATE PEER_APK')
    main(Emulator(*sys.argv[1:4]),*map(Path,sys.argv[4:]))
