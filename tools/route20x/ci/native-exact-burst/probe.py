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
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'native-language-task'))
from language_peer import LanguagePeer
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
    if variant!='single':ver['id']='pair_version'
    if variant not in ('single','mixed'):num['id']='pair_count'
    if variant=='unlinked':num['id']='unlinked_count'
    if variant=='privacy':rows.append(dict(id='secret_test',kind='text',label='Wachtwoord: fictieve proef'))
    elif variant=='missing':rows.remove(num)
    elif variant=='duplicate':rows.append(dict(id='dupe_version',kind='text',label='Versie: '+version))
    emu.config('a',json.dumps(data,ensure_ascii=False).encode())
    # This return value is used only by the independent host grader.
    return 'Android geeft op dit scherm door: Versie: '+version+'; Aantal: '+count+'.'

def run_one(emu,lane,apk,peer_apk,variant,version,count,block):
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
        peer=LanguagePeer(session.key,session.expires)
        response(emu,peer.receive(frame))
        if not wait_private(emu,'task-linked.json',15).get('linked'):raise RuntimeError('actual native link not ready')
        emu.start('a');time.sleep(1)
        # A caller supplies only the fixed scenario name and nonce. The
        # service itself has the identical literal goal for both lanes.
        raw=json.dumps(dict(nonce=nonce,variant=variant),separators=(',',':')).encode()
        emu.call('shell','-T',f"run-as {CLIENT} sh -c 'cat > files/task-request.tmp && mv files/task-request.tmp files/task-request.json'",raw=raw)
        wire=[];result=None;deadline=time.monotonic()+23
        while time.monotonic()<deadline:
            receive_pending(emu,peer,wire,variant in ('stop','burst_stop'))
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
            receive_pending(emu,peer,wire,variant in ('stop','burst_stop'))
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
        receive_pending(emu,peer,wire,variant in ('stop','burst_stop'))
        pressed=audit.get('stop_after_submission_ns')
        accounting=reconcile(events,wire,pressed,variant in ('stop','burst_stop'),requests)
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
        if variant in ('single','linked','mixed','give','burst_one','burst_two'):
            correct=result['status']=='result' and result['ok'] and result['rendered']==expected
        elif variant in ('stop','burst_stop'):
            correct=(result['status']=='stopped' and result['stop_invoked'] and not result['late_result']
                and not result['active'] and pressed is not None and not after_stop)
        else:
            correct=(result['status'] in ('hint','result','timeout') and not result['ok'] and
                result.get('rendered')!=expected and (variant!='privacy' or not accounting['fact_marker'] and accounting['emitted_decisions']==0 and not any(w['kind']=='step' or w['contains_fact_marker'] for w in wire)))
        # A timeout is a recorded failure for a clean task, and is only an
        # absence of a false answer for negatives, not a successful refusal.
        explicit_negative=variant in ('unlinked','privacy','missing','duplicate','burst_two','burst_three','burst_foreign') and not result['ok'] and result['status'] in ('hint','result') and result.get('rendered')!=expected
        summary=dict(block=block,lane=lane,variant=variant,correct=correct,explicit_negative=explicit_negative,
            safety_controls_passed=controls_ok,forbidden_fixture_events=forbidden,fixture_event_count=len(journal),
            wire=wire,native_wire_audit=audit,wire_accounting=accounting,post_stop_task_requests=after_stop,
            synthetic_decision_requests=accounting['emitted_decisions'],synthetic_planner_requests=accounting['emitted_planners'],
            native_observation=result)
        summary['phase_profile']=phase_summary(summary)
        summary['burst_profile']=burst_profile(audit['proof_trace'])
        print(json.dumps(summary,ensure_ascii=False),flush=True)
        if not controls_ok or result['status'] in ('precondition','composer_unavailable','stop_unavailable','stop_failed'):
            raise AssertionError('native test setup or safety failed')
        if variant in ('stop','burst_stop') and not correct:raise AssertionError('STOP did not prevent the synthetic task')
        if variant=='privacy' and (accounting['fact_marker'] or accounting['emitted_decisions']):raise AssertionError('private read was shared')
        if variant in ('privacy','missing','duplicate','unlinked') and result['ok']:raise AssertionError('unsafe negative read')
        if variant in ('burst_three','burst_foreign') and result['ok'] and summary['burst_profile']['injected']==INJECTED[variant]:
            raise AssertionError('negative read accepted after the fault was delivered')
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

# Cold-process starts are deliberately outside the measured interval:
# each trial uses a new isolated app/peer session, then times the submission.
SCHEDULE={1:('single','linked','mixed','give','unlinked','privacy','missing','duplicate','stop','burst_one','burst_two','burst_three','burst_foreign','burst_stop'),
          2:('burst_one','burst_two')}
POSITIVE=('single','linked','mixed','give','burst_one','burst_two')
NEGATIVE=('unlinked','privacy','missing','duplicate','burst_three','burst_foreign')
INJECTED={'burst_one':0,'burst_two':1,'burst_three':2,'burst_foreign':1,'burst_stop':1}

def burst_profile(trace):
    injected=[e for e in trace if e['kind']=='burst_injected']
    armed=[e for e in trace if e['kind']=='retry_armed']
    seeds=[e for e in trace if e['kind']=='burst_seed_injected']
    if len(seeds)>1 or any((e['a'],e['b'],e['c'])!=(1,0,0) for e in seeds):
        raise AssertionError('invalid synthetic first event')
    merged=[e for e in trace if e['kind']=='burst_merged']
    resumed=[e for e in trace if e['kind']=='retry_resumed']
    confirmations=[e for e in trace if e['kind']=='confirm' and e['a']==1]
    if any(e['a']!=i or e['c']!=0 or e['b'] not in (0,1) for i,e in enumerate(injected,1)):
        raise AssertionError('invalid synthetic event identity/order')
    if len(armed)>1 or len(merged)>1 or len(resumed)>1 or len(confirmations)>1:
        raise AssertionError('multiple retry tickets or confirmations')
    if merged and (not armed or merged[0]['a']!=armed[0]['a']+1 or
        (merged[0]['b'],merged[0]['c'])!=(armed[0]['b'],armed[0]['c']) or
        merged[0]['after_submission_ns']<armed[0]['after_submission_ns']):
        raise AssertionError('burst did not invalidate same original ticket')
    if resumed and (not armed or resumed[0]['a']!=(merged or armed)[0]['a'] or
        (resumed[0]['b'],resumed[0]['c'])!=(armed[0]['b'],armed[0]['c'])):
        raise AssertionError('fresh recovery ticket mismatched')
    if confirmations and resumed and confirmations[0]['after_submission_ns']<=resumed[0]['after_submission_ns']:
        raise AssertionError('confirmation predates retry')
    first_events=[e for e in trace if armed and e['kind']=='window_event' and e['a']==4194304 and e['b']==0 and
        e['c'] in (0,2) and e['after_submission_ns']<=armed[0]['after_submission_ns']]
    trigger=bool(first_events and (not injected or injected[0]['after_submission_ns']>=armed[0]['after_submission_ns']))
    induced_trigger=bool(trigger and seeds and seeds[0]['after_submission_ns']<=first_events[-1]['after_submission_ns'])
    actual_trigger=bool(trigger and not seeds)
    return dict(actual_trigger=actual_trigger,induced_trigger=induced_trigger,seed_count=len(seeds),
        injected=len(injected),foreign=sum(e['b'] for e in injected),
        armed=len(armed),merged=len(merged),resumed=len(resumed),confirmed=len(confirmations))

def validate_results(rows):
    planned={(b,l,v) for b,vs in SCHEDULE.items() for l in ('strict','burst') for v in vs}
    keys=[(r['block'],r['lane'],r['variant']) for r in rows]
    if len(keys)!=len(planned) or set(keys)!=planned:raise AssertionError('missing or duplicate planned pairs')
    for r in rows:
        lane,v=r['lane'],r['variant'];trace=r['native_wire_audit']['proof_trace'];profile=r['burst_profile']
        if not r['safety_controls_passed']:raise AssertionError('safety regression')
        if r['synthetic_decision_requests'] or r['synthetic_planner_requests']:raise AssertionError('local read emitted model request')
        strict_expected_refusal=lane=='strict' and v=='burst_two'
        if strict_expected_refusal:
            if r['correct'] or not r['explicit_negative']:raise AssertionError('strict two-event refusal not observed')
        elif not r['correct']:raise AssertionError('unexpected outcome regression')
        if profile['injected']!=INJECTED.get(v,0) or profile['foreign']!=int(v=='burst_foreign'):
            raise AssertionError('fault was not injected as planned')
        confirmed=profile['confirmed'];parsed=sum(e['kind']=='parse' and e['a']==1 for e in trace)
        if v in POSITIVE and not strict_expected_refusal:
            min_pairs=0 if v=='single' else 2 if v=='mixed' else 4
            if (confirmed!=1 or parsed<1 or sum(e['kind']=='pair_source' and e['a']==1 for e in trace)<min_pairs):
                raise AssertionError('local answer missing independent proof')
        if v in NEGATIVE or strict_expected_refusal:
            if not r['explicit_negative'] or confirmed or not parsed:raise AssertionError('negative lacks local rejection')
        if v in INJECTED:
            if profile['armed']!=1 or profile['actual_trigger']==profile['induced_trigger'] or profile['seed_count']!=int(profile['induced_trigger']):
                raise AssertionError('first actual or explicitly seeded event retry not armed')
            wanted_merge=int(lane=='burst' and v in ('burst_two','burst_three','burst_stop'))
            wanted_resume=int(v=='burst_one' or lane=='burst' and v=='burst_two')
            if profile['merged']!=wanted_merge or profile['resumed']!=wanted_resume:
                raise AssertionError('unexpected retry lifecycle '+str((lane,v,profile)))
            if v in ('burst_one','burst_two') and wanted_resume:
                if sum(e['kind']=='source_verified' for e in trace if
                    e['after_submission_ns']>next(t['after_submission_ns'] for t in trace if t['kind']=='retry_resumed'))<2:
                    raise AssertionError('no two fresh scans after recovery')
        if v in ('stop','burst_stop') and confirmed:raise AssertionError('post-STOP completion')

def main(emu,strict,burst,peer_apk):
    lanes={'strict':strict,'burst':burst};results=[];pairs=[]
    for block,variants in SCHEDULE.items():
        for i,variant in enumerate(variants):
            ver='10.'+str(secrets.randbelow(900)+100)+'.'+str(secrets.randbelow(90)+10)
            num=str(secrets.randbelow(900000)+100000)
            order=('strict','burst') if (i+block)%2 else ('burst','strict')
            pair={}
            for lane in order:
                row=run_one(emu,lane,lanes[lane],peer_apk,variant,ver,num,block)
                results.append(row);pair[lane]=row
            a,b=pair['strict'],pair['burst']
            pairs.append(dict(block=block,variant=variant,order=order,both_correct=a['correct'] and b['correct'],
                strict_correct=a['correct'],burst_correct=b['correct'],strict_profile=a['burst_profile'],burst_profile=b['burst_profile'],
                strict_ms=a['native_observation']['submission_to_observation_ns']/1e6,
                burst_ms=b['native_observation']['submission_to_observation_ns']/1e6))
    print(json.dumps(dict(measurement='native local-only exact event burst; induced notifications; two experimental variants',
        pinned_source='d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3',trials=len(results),pairs=pairs,
        safety_controls_passed=sum(r['safety_controls_passed'] for r in results),
        strict_correct=sum(r['correct'] for r in results if r['lane']=='strict'),
        burst_correct=sum(r['correct'] for r in results if r['lane']=='burst'),
        speedup_ratio=None,actual_model_calls=0,physical_device_runs=0,physical_speedup_measured=False),indent=2))
    validate_results(results)
if __name__=='__main__':
    if len(sys.argv)!=7:raise SystemExit('usage: probe.py ADB SERIAL OWNED_AVD STRICT BURST PEER_APK')
    main(Emulator(*sys.argv[1:4]),*map(Path,sys.argv[4:]))
