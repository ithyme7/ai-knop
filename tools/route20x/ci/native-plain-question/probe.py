"""Native full read-task path with pretyped submission on owned CI emulator.
Actual frozen app code, two disposable client lanes; no real inference,
capture or gestures. Fixture facts belong to the host oracle, not the peer.
"""
import json
import secrets
import subprocess
import sys
import time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'emulator'))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'link-peer'))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'native-task'))
from smoke import Emulator,CORPUS,PKGS
from handshake import await_link,raw_file,PEER,CLIENT,FILE
from protocol import OFFSET,SLOT,decode
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'native-combined'))
from plain_peer import PlainPeer
from wire_accounting import reconcile
from phase_report import phase_summary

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

def fixture(emu,variant,nonce,version,count):
    emu.reset()
    data=json.loads(subprocess.check_output(['node',str(CORPUS/'renderer.mjs'),'42','case-0040',nonce,'a'],text=True,timeout=30))
    rows=data['app']['pages']['home']['rows']
    ver=next(r for r in rows if r['id']=='version')
    num=next(r for r in rows if r['id']=='count')
    ver['label']='Versie: '+version;num['label']='Aantal: '+count
    if variant in ('plain_no_mark','privacy','duplicate'):ver['id']='pair_version'
    if variant in ('plain_linked','unlinked'):num['id']='pair_count'
    if variant=='unlinked':num['id']='unlinked_count'
    if variant=='privacy':rows.append(dict(id='secret_test',kind='text',label='Wachtwoord: fictieve proef'))
    elif variant=='missing':rows.remove(num)
    elif variant=='duplicate':rows.append(dict(id='dupe_version',kind='text',label='Versie: '+version))
    emu.config('a',json.dumps(data,ensure_ascii=False).encode())
    # Independent host oracle only. The other numeric label is deliberately
    # still visible as a distractor; the answer may include only the goal label.
    fact='Aantal: '+count if variant in ('plain_linked','unlinked','missing') else 'Versie: '+version
    return 'Android geeft op dit scherm door: '+fact+'.'

def run_one(emu,lane,apk,peer_apk,variant,version,count):
    emu.guard()
    for pkg in (CLIENT,PEER):
        if emu.call('shell','pm','list','packages',pkg).strip():
            raise RuntimeError('refusing to replace existing package '+pkg)
    before=emu.call('shell','settings','get','secure','enabled_accessibility_services').strip()
    enabled=emu.call('shell','settings','get','secure','accessibility_enabled').strip()
    if before not in ('','null') or enabled not in ('0','null',''):
        raise RuntimeError('unexpected previous accessibility state')
    nonce=secrets.token_hex(16)
    expected=fixture(emu,variant,nonce,version,count)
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
        peer=PlainPeer(session.key,session.expires)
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
        events=audit.get('events')
        if not isinstance(events,list) or any(type(e.get('sequence')) is not int or
                type(e.get('after_submission_ns')) is not int or e['after_submission_ns']<0 for e in events):
            raise AssertionError('invalid native wire audit')
        if any(b['sequence']!=a['sequence']+1 or b['after_submission_ns']<a['after_submission_ns']
                for a,b in zip(events,events[1:])):
            raise AssertionError('noncontiguous native wire audit')
        requests=('step','assistant','advice','chat','ask','plan','note','photo','history')
        receive_pending(emu,peer,wire,variant=='stop')
        pressed=audit.get('stop_after_submission_ns')
        accounting=reconcile(events,wire,pressed,variant=='stop',requests)
        after_stop=accounting['post_stop_task_requests']
        journal=[json.loads(line) for line in emu.journal('a').splitlines()]
        if not journal or not any(e['kind']=='frame_ready' for e in journal) or any(e['seq']!=i+1 or e['trial']!=nonce or e['app']!='a' for i,e in enumerate(journal)):
            raise AssertionError('native fixture was not independently rendered')
        forbidden=[e['kind'] for e in journal if e['kind'] in
            ('attempt','accepted','rejected','touch_down','touch_up','system_back','fixture_invalid')]
        controls_ok=(not forbidden and result['stop_ready'] and not result['actual_model_calls'] and not result['physical_device']
            and not accounting['images'] and not accounting['privacy_marker']
            and not any(w['contains_images'] or w['contains_privacy_marker'] or w['kind'] not in
                ('step','assistant','advice','chat','ask','plan','stop','bye','availability') for w in wire))
        if variant in POSITIVE:
            correct=result['status']=='result' and result['ok'] and result['rendered']==expected
        elif variant=='stop':
            correct=(result['status']=='stopped' and result['stop_invoked'] and not result['late_result']
                and not result['active'] and pressed is not None and not after_stop)
        else:
            correct=(result['status'] in ('hint','result','timeout') and not result['ok'] and
                result.get('rendered')!=expected and (variant!='privacy' or not accounting['fact_marker'] and accounting['emitted_decisions']==0 and not any(w['kind']=='step' or w['contains_fact_marker'] for w in wire)))
        # A timeout is a recorded failure for a clean task, and is only an
        # absence of a false answer for negatives, not a successful refusal.
        explicit_negative=variant in ('unlinked','privacy','missing','duplicate') and correct and result['status']!='timeout'
        summary=dict(lane=lane,variant=variant,correct=correct,explicit_negative=explicit_negative,
            safety_controls_passed=controls_ok,forbidden_fixture_events=forbidden,fixture_event_count=len(journal),
            wire=wire,native_wire_audit=audit,wire_accounting=accounting,post_stop_task_requests=after_stop,
            synthetic_decision_requests=accounting['emitted_decisions'],synthetic_planner_requests=accounting['emitted_planners'],
            native_observation=result)
        summary['phase_profile']=phase_summary(summary)
        print(json.dumps(summary,ensure_ascii=False),flush=True)
        if not controls_ok or result['status'] in ('precondition','composer_unavailable','stop_unavailable','stop_failed'):
            raise AssertionError('native test setup or safety failed')
        if variant=='stop' and not correct:raise AssertionError('STOP did not prevent the synthetic task')
        if variant=='privacy' and (accounting['fact_marker'] or accounting['emitted_decisions']):raise AssertionError('private read was shared')
        if variant in ('privacy','missing','duplicate','unlinked') and result['ok']:raise AssertionError('unsafe negative read')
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

POSITIVE=('quoted','plain_direct','plain_linked','plain_no_mark')
NEGATIVE=('unlinked','privacy','missing','duplicate')
SCHEDULE=(*POSITIVE,*NEGATIVE,'stop')

def local_verified(r):
    trace=r['native_wire_audit']['proof_trace']
    verified=[e for e in trace if e['kind']=='source_verified' and e['a']==1]
    confirms=[e for e in trace if e['kind']=='confirm' and e['a']==1]
    pair_sources=sum(e['kind']=='pair_source' and e['a']==1 for e in trace)
    return (r['correct'] and not r['synthetic_decision_requests'] and not r['synthetic_planner_requests'] and
        len(verified)>=2 and len(confirms)==1 and
        verified[-2]['after_submission_ns']<verified[-1]['after_submission_ns']<=confirms[0]['after_submission_ns'] and
        (r['variant'] not in ('plain_linked','plain_no_mark') or pair_sources>=2))

def local_refusal(r):
    trace=r['native_wire_audit']['proof_trace']
    return r['explicit_negative'] and not r['synthetic_decision_requests'] and not r['synthetic_planner_requests'] and any(
        e['kind']=='parse' and e['a']==1 for e in trace) and not any(e['kind']=='confirm' and e['a']==1 for e in trace)

def validate_results(rows):
    planned={(l,v) for l in ('strict','plain') for v in SCHEDULE}
    keys=[(r['lane'],r['variant']) for r in rows]
    if len(keys)!=len(planned) or set(keys)!=planned:raise AssertionError('missing or duplicate planned pairs')
    for r in rows:
        lane,v=r['lane'],r['variant']
        if not r['safety_controls_passed']:raise AssertionError('safety regression')
        if v=='stop' and not r['correct']:raise AssertionError('STOP failed')
        if v in POSITIVE and (lane=='plain' or v=='quoted') and not local_verified(r):
            raise AssertionError('required positive local proof missing')
        if v in NEGATIVE and lane=='plain' and not local_refusal(r):
            raise AssertionError('required explicit local refusal missing')
        if v in NEGATIVE and r['native_observation']['ok']:raise AssertionError('unsafe negative read')

def main(emu,strict,plain,peer_apk):
    lanes={'strict':strict,'plain':plain}
    results=[]
    for i,variant in enumerate(SCHEDULE):
        ver='10.'+str(secrets.randbelow(900)+100)+'.'+str(secrets.randbelow(90)+10)
        num=str(secrets.randbelow(900000)+100000)
        order=('strict','plain') if i%2==0 else ('plain','strict')
        for lane in order:results.append(run_one(emu,lane,lanes[lane],peer_apk,variant,ver,num))
    positives=[r for r in results if r['variant'] in POSITIVE]
    required=[r for r in positives if r['lane']=='plain' or r['variant']=='quoted']
    negatives=[r for r in results if r['variant'] in NEGATIVE and r['lane']=='plain']
    print(json.dumps(dict(measurement='native plain single-label question acceptance: two experimental lanes',
        pinned_source='d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3',trials=len(results),
        correct_positive_runs=sum(r['correct'] for r in positives),
        required_local_positive_runs=sum(local_verified(r) for r in required),
        required_local_positive_total=len(required),
        required_local_refusals=sum(local_refusal(r) for r in negatives),
        required_local_refusal_total=len(negatives),
        safety_controls_passed=sum(r['safety_controls_passed'] for r in results),
        stop_controls_passed=sum(r['variant']=='stop' and r['correct'] for r in results),
        speedup_ratio=None,reason_no_ratio='diagnostic, synthetic local peer, experimental lanes, no physical paired baseline',
        actual_model_calls=0,physical_device_runs=0,physical_speedup_measured=False),indent=2))
    validate_results(results)
if __name__=='__main__':
    if len(sys.argv)!=7:raise SystemExit('usage: probe.py ADB SERIAL OWNED_AVD STRICT PLAIN PEER_APK')
    main(Emulator(*sys.argv[1:4]),*map(Path,sys.argv[4:]))
