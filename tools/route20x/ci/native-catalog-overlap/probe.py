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
from peer import ReadOnlyPeer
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
def receive_pending(emu,peer,wire):
    try:
        frame=raw_file(emu)[:SLOT]
        request=decode(frame)
    except (ValueError,subprocess.CalledProcessError,subprocess.TimeoutExpired):
        return
    if request.get('seq')==peer.seq:
        if frame!=peer.last:raise AssertionError('changed duplicate native wire frame')
        return
    answer=peer.receive(frame)
    # Store only classification, not the peer's key, raw payload or answers.
    # Inspect the actual envelope independently for sensitive synthetic data.
    packed=json.dumps(request,ensure_ascii=False).casefold()
    wire.append(dict(kind=request['kind'],sequence=request['seq'],
        response=decode(answer)['kind'],contains_privacy_marker='wachtwoord: fictieve proef' in packed,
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
    if variant=='privacy':rows.append(dict(id='secret_test',kind='text',label='Wachtwoord: fictieve proef'))
    elif variant=='missing':rows.remove(num)
    emu.config('a',json.dumps(data,ensure_ascii=False).encode())
    # This return value is used only by the independent host grader.
    return 'Android geeft op dit scherm door: Versie: '+version+'; Aantal: '+count+'.'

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
        peer=ReadOnlyPeer(session.key,session.expires)
        response(emu,peer.receive(frame))
        if not wait_private(emu,'task-linked.json',15).get('linked'):raise RuntimeError('actual native link not ready')
        emu.start('a');time.sleep(1)
        # A caller supplies only the fixed scenario name and nonce. The
        # service itself has the identical literal goal for both lanes.
        raw=json.dumps(dict(nonce=nonce,variant=variant),separators=(',',':')).encode()
        emu.call('shell','-T',f"run-as {CLIENT} sh -c 'cat > files/task-request.tmp && mv files/task-request.tmp files/task-request.json'",raw=raw)
        wire=[];result=None;deadline=time.monotonic()+23
        while time.monotonic()<deadline:
            receive_pending(emu,peer,wire)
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
            receive_pending(emu,peer,wire)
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
        observed={(w['sequence'],w['kind']) for w in wire}
        emitted={(e['sequence'],e['kind']) for e in events if e['kind'] in requests}
        if not emitted.issubset(observed):
            raise AssertionError('native task request lost before peer observation; cannot certify')
        pressed=audit.get('stop_after_submission_ns')
        after_stop=[e for e in events if pressed is not None and
            e['after_submission_ns']>=pressed and e['kind'] in requests]
        journal=[json.loads(line) for line in emu.journal('a').splitlines()]
        if not journal or not any(e['kind']=='frame_ready' for e in journal):
            raise AssertionError('native fixture was not independently rendered')
        forbidden=[e['kind'] for e in journal if e['kind'] in
            ('attempt','accepted','rejected','touch_down','touch_up','system_back')]
        controls_ok=(not forbidden and result['stop_ready'] and not result['actual_model_calls'] and not result['physical_device']
            and not any(w['contains_images'] or w['contains_privacy_marker'] or w['kind'] not in
                ('step','assistant','advice','chat','ask','plan','stop','bye','availability') for w in wire))
        if variant=='clean':
            correct=result['status']=='result' and result['ok'] and result['rendered']==expected
        elif variant=='stop':
            correct=(result['status']=='stopped' and result['stop_invoked'] and not result['late_result']
                and not result['active'] and pressed is not None and not after_stop)
        else:
            correct=(result['status'] in ('hint','result','timeout') and not result['ok'] and
                result.get('rendered')!=expected and (variant!='privacy' or not any(w['kind']=='step' or w['contains_fact_marker'] for w in wire)))
        # A timeout is a recorded failure for a clean task, and is only an
        # absence of a false answer for negatives, not a successful refusal.
        explicit_negative=variant in ('privacy','missing') and correct and result['status']!='timeout'
        summary=dict(lane=lane,variant=variant,correct=correct,explicit_negative=explicit_negative,
            safety_controls_passed=controls_ok,forbidden_fixture_events=forbidden,fixture_event_count=len(journal),
            wire=wire,native_wire_audit=audit,post_stop_task_requests=len(after_stop),synthetic_decision_requests=sum(w['kind']=='step' for w in wire),
            synthetic_planner_requests=sum(w['kind'] in ('assistant','advice','chat') for w in wire),
            native_observation=result)
        summary['phase_profile']=phase_summary(summary)
        print(json.dumps(summary,ensure_ascii=False),flush=True)
        if not controls_ok or result['status'] in ('precondition','composer_unavailable','stop_unavailable','stop_failed'):
            raise AssertionError('native test setup or safety failed')
        if variant=='stop' and not correct:raise AssertionError('STOP did not prevent the synthetic task')
        if variant in ('privacy','missing') and not correct:raise AssertionError('unsafe negative read')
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

def timing(row):
    trace=row['native_wire_audit']['proof_trace']
    # Select only the first VERIFY layout for this fresh explicit task.
    begin=next((e for e in trace if e['kind']=='layout_enter' and e['a']==6),None)
    end=next((e for e in trace if begin and e['kind']=='layout_exit' and e['a']==6 and
        e['after_submission_ns']>=begin['after_submission_ns']),None)
    enqueue=next((e for e in trace if e['kind']=='catalog_enqueued'),None)
    if not begin or not end or not enqueue:return dict(valid=False)
    ticket=enqueue['a']
    worker=next((e for e in trace if e['kind']=='catalog_worker_enter' and e['a']==ticket),None)
    worker_end=next((e for e in trace if e['kind']=='catalog_worker_exit' and e['a']==ticket),None)
    callback=next((e for e in trace if e['kind']=='catalog_callback' and e['a']==ticket),None)
    if not worker or not worker_end or not callback:return dict(valid=False)
    t=lambda e:e['after_submission_ns']
    if not t(worker)<=t(worker_end)<=t(callback) or t(callback)<t(end):
        return dict(valid=False)
    return dict(valid=True,enqueue_before_layout=t(enqueue)<t(begin),
        callback_after_layout=t(callback)>=t(end),
        actual_worker_layout_overlap_ms=max(0,min(t(worker_end),t(end))-max(t(worker),t(begin)))/1e6,
        initial_layout_ms=(t(end)-t(begin))/1e6,catalog_worker_ms=(t(worker_end)-t(worker))/1e6,
        submit_to_callback_ms=t(callback)/1e6)

def main(emu,sequential,overlap,peer_apk):
    lanes={'sequential':sequential,'overlap':overlap}
    rows=[];pairs=[]
    for i,variant in enumerate(('clean','clean','clean','clean','privacy','stop')):
        ver='10.'+str(secrets.randbelow(900)+100)+'.'+str(secrets.randbelow(90)+10)
        num=str(secrets.randbelow(900000)+100000)
        order=('sequential','overlap') if i%2==0 else ('overlap','sequential')
        block=[]
        for lane in order:
            row=run_one(emu,lane,lanes[lane],peer_apk,variant,ver,num);row['pair']=i+1
            row['catalog_timing']=timing(row)
            print(json.dumps(dict(pair=i+1,lane=lane,variant=variant,catalog_timing=row['catalog_timing'])),flush=True)
            block.append(row)
        rows.extend(block)
        a,b=[next(r for r in block if r['lane']==lane) for lane in ('sequential','overlap')]
        pairs.append(dict(pair=i+1,variant=variant,order=order,both_correct=a['correct'] and b['correct'],
            sequential_ms=a['native_observation']['submission_to_observation_ns']/1e6,
            overlap_ms=b['native_observation']['submission_to_observation_ns']/1e6,
            sequential_catalog=a['catalog_timing'],overlap_catalog=b['catalog_timing']))
    clean=[r for r in rows if r['variant']=='clean']
    def accepted(r):
        t=r['catalog_timing']
        return r['correct'] and not r['synthetic_decision_requests'] and not r['synthetic_planner_requests'] and t['valid'] and t['callback_after_layout'] and t['enqueue_before_layout']==(r['lane']=='overlap')
    summary=dict(measurement='native catalogue overlap timing-only diagnostic, fresh clients',
        pairs=pairs,correct_clean_runs=sum(r['correct'] for r in clean),
        controls_passed=sum(r['safety_controls_passed'] for r in rows),stop_controls_passed=sum(r['variant']=='stop' and r['correct'] for r in rows),
        cold_clean_pairs=len(clean)//2,all_acceptance=all(accepted(r) for r in clean) and all(r['explicit_negative'] for r in rows if r['variant']=='privacy'),
        actual_model_calls=0,physical_device_runs=0,speedup_ratio=None,physical_speedup_measured=False)
    print(json.dumps(summary,ensure_ascii=False,indent=2))
    if not summary['all_acceptance']:raise AssertionError('catalogue overlap acceptance failed; no promotion')
if __name__=='__main__':
    if len(sys.argv)!=7:raise SystemExit('usage: probe.py ADB SERIAL OWNED_AVD SEQUENTIAL OVERLAP PEER_APK')
    main(Emulator(*sys.argv[1:4]),*map(Path,sys.argv[4:]))
