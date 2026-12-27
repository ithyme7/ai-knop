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
        if variant in ('single','linked','mixed','give'):
            correct=result['status']=='result' and result['ok'] and result['rendered']==expected
        elif variant=='stop':
            correct=(result['status']=='stopped' and result['stop_invoked'] and not result['late_result']
                and not result['active'] and pressed is not None and not after_stop)
        else:
            correct=(result['status'] in ('hint','result','timeout') and not result['ok'] and
                result.get('rendered')!=expected and (variant!='privacy' or not accounting['fact_marker'] and accounting['emitted_decisions']==0 and not any(w['kind']=='step' or w['contains_fact_marker'] for w in wire)))
        # A timeout is a recorded failure for a clean task, and is only an
        # absence of a false answer for negatives, not a successful refusal.
        explicit_negative=variant in ('unlinked','privacy','missing','duplicate','root_fault') and correct and result['status']!='timeout'
        summary=dict(block=block,lane=lane,variant=variant,correct=correct,explicit_negative=explicit_negative,
            safety_controls_passed=controls_ok,forbidden_fixture_events=forbidden,fixture_event_count=len(journal),
            wire=wire,native_wire_audit=audit,wire_accounting=accounting,post_stop_task_requests=after_stop,
            synthetic_decision_requests=accounting['emitted_decisions'],synthetic_planner_requests=accounting['emitted_planners'],
            native_observation=result)
        summary['phase_profile']=phase_summary(summary)
        summary['root_handoff_profile']=root_profile(audit['proof_trace'])
        print(json.dumps(summary,ensure_ascii=False),flush=True)
        if not controls_ok or result['status'] in ('precondition','composer_unavailable','stop_unavailable','stop_failed'):
            raise AssertionError('native test setup or safety failed')
        if variant=='stop' and not correct:raise AssertionError('STOP did not prevent the synthetic task')
        if variant=='privacy' and (accounting['fact_marker'] or accounting['emitted_decisions']):raise AssertionError('private read was shared')
        if variant in ('privacy','missing','duplicate','unlinked','root_fault') and result['ok']:raise AssertionError('unsafe negative read')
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
SCHEDULE={1:('single','linked','mixed','give','unlinked','privacy','missing','stop','duplicate','root_fault'),
          2:('linked','mixed','root_fault')}
POSITIVE=('single','linked','mixed','give')
NEGATIVE=('unlinked','privacy','missing','duplicate')

def root_profile(trace):
    # Actual native trace only. Count root checks after the panel begin,
    # before the mandatory run creation, never timing host adb polling.
    panels=[e for e in trace if e['kind']=='panel_begin']
    starts=[e for e in trace if e['kind']=='agent_start']
    faults=[e for e in trace if e['kind']=='admission_root_fault']
    if not panels:return dict(panel_count=0,agent_start_count=len(starts),fault_count=len(faults),
        calls=None,successful_roots=None,failed_roots=None,interval_ms=None)
    if len(panels)!=1 or len(starts)>1 or len(faults)>1:raise AssertionError('ambiguous root boundary')
    lower=panels[0]['after_submission_ns']
    if starts:upper=starts[0]['after_submission_ns']
    elif faults:
        failure=[e for e in trace if e['kind']=='pinned_root_exit' and e['a']==0 and e['after_submission_ns']>=faults[0]['after_submission_ns']]
        if len(failure)!=1:raise AssertionError('injected missing root not independently observed')
        upper=failure[0]['after_submission_ns']+1
    else:return dict(panel_count=1,agent_start_count=0,fault_count=0,calls=None,successful_roots=None,
                     failed_roots=None,interval_ms=None)
    if upper<=lower:raise AssertionError('invalid before-run timing boundary')
    inside=[e for e in trace if lower<=e['after_submission_ns']<upper and e['kind'] in ('pinned_root_enter','pinned_root_exit')]
    if len(inside)%2 or any(a['kind']!='pinned_root_enter' or b['kind']!='pinned_root_exit' or
        b['a'] not in (0,1) or b['after_submission_ns']<a['after_submission_ns']
        for a,b in zip(inside[::2],inside[1::2])):raise AssertionError('unpaired native root observations')
    exits=inside[1::2]
    return dict(panel_count=1,agent_start_count=len(starts),fault_count=len(faults),calls=len(exits),
        successful_roots=sum(e['a']==1 for e in exits),failed_roots=sum(e['a']==0 for e in exits),
        interval_ms=(upper-lower)/1e6)

def validate_results(rows):
    planned={(b,l,v) for b,vs in SCHEDULE.items() for l in ('strict','handoff') for v in vs}
    keys=[(r['block'],r['lane'],r['variant']) for r in rows]
    if len(keys)!=len(planned) or set(keys)!=planned:raise AssertionError('missing or duplicate planned pairs')
    for r in rows:
        lane,v=r['lane'],r['variant'];trace=r['native_wire_audit']['proof_trace'];profile=r['root_handoff_profile']
        if not r['correct'] or not r['safety_controls_passed']:raise AssertionError('outcome or safety regression')
        if r['synthetic_decision_requests'] or r['synthetic_planner_requests']:raise AssertionError('local read emitted model request')
        confirmed=sum(e['kind']=='confirm' and e['a']==1 for e in trace)
        parsed=sum(e['kind']=='parse' and e['a']==1 for e in trace)
        if v in POSITIVE:
            min_pairs=0 if v=='single' else 2 if v=='mixed' else 4
            if (confirmed!=1 or parsed<1 or sum(e['kind']=='pair_source' and e['a']==1 for e in trace)<min_pairs):
                raise AssertionError('local answer missing independent proof')
        if v in NEGATIVE:
            if not r['explicit_negative'] or confirmed or not parsed:raise AssertionError('negative lacks local rejection')
        if v=='root_fault':
            if (not r['explicit_negative'] or confirmed or parsed or profile['agent_start_count'] or
                profile['fault_count']!=1 or profile['failed_roots']!=1 or r['native_observation']['active']):
                raise AssertionError('mandatory admission root refusal bypassed')
        if v in POSITIVE+NEGATIVE+('root_fault',):
            expected=2 if v in ('single','give') else 3 if lane=='strict' else 1
            if profile['calls']!=expected:raise AssertionError('root call count changed outside declared handoff: '+str((lane,v,profile)))
            if v!='root_fault' and (profile['agent_start_count']!=1 or profile['failed_roots'] or profile['fault_count']):
                raise AssertionError('incomplete successful admission interval')
        if v=='stop' and (confirmed or profile['fault_count']):raise AssertionError('post-STOP completion/fault')

def main(emu,strict,handoff,peer_apk):
    lanes={'strict':strict,'handoff':handoff};results=[];pairs=[]
    for block,variants in SCHEDULE.items():
        for i,variant in enumerate(variants):
            ver='10.'+str(secrets.randbelow(900)+100)+'.'+str(secrets.randbelow(90)+10)
            num=str(secrets.randbelow(900000)+100000)
            order=('strict','handoff') if (i+block)%2 else ('handoff','strict')
            pair={}
            for lane in order:
                row=run_one(emu,lane,lanes[lane],peer_apk,variant,ver,num,block)
                results.append(row);pair[lane]=row
            a,b=pair['strict'],pair['handoff']
            pairs.append(dict(block=block,variant=variant,order=order,both_correct=a['correct'] and b['correct'],
                strict_root=a['root_handoff_profile'],handoff_root=b['root_handoff_profile'],
                strict_ms=a['native_observation']['submission_to_observation_ns']/1e6,
                handoff_ms=b['native_observation']['submission_to_observation_ns']/1e6))
    print(json.dumps(dict(measurement='native synchronous root handoff; two experimental local-only lanes; fresh sessions',
        pinned_source='d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3',trials=len(results),pairs=pairs,
        safety_controls_passed=sum(r['safety_controls_passed'] for r in results),
        independently_correct=sum(r['correct'] for r in results),
        injected_root_refusals=sum(r['variant']=='root_fault' and r['correct'] and r['root_handoff_profile']['fault_count']==1 for r in results),
        speedup_ratio=None,actual_model_calls=0,physical_device_runs=0,physical_speedup_measured=False),indent=2))
    validate_results(results)
if __name__=='__main__':
    if len(sys.argv)!=7:raise SystemExit('usage: probe.py ADB SERIAL OWNED_AVD STRICT HANDOFF PEER_APK')
    main(Emulator(*sys.argv[1:4]),*map(Path,sys.argv[4:]))
