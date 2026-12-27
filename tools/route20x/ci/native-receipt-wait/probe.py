"""Actual stripped Android navigation path, with independent fixture journal.
Eight fixed navigation tasks per experimental lane; two counterbalanced blocks, no actual model or physical device.
The deterministic peer never receives the fixture graph or expected path.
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
from smoke import Emulator,PKGS,CORPUS
from handshake import await_link,raw_file,PEER,CLIENT,FILE
from protocol import OFFSET,SLOT,decode
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'native-pair-task'))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'native-combined'))
from combined_peer import CombinedPeer
from wire_accounting import reconcile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'native-task'))
from phase_report import phase_summary

SERVICE=CLIENT+'/nl.lokaal.aiknop.RouteNavProbe'
REQUESTS=('step','assistant','advice','chat','ask','plan','note','photo','history')
VARIANTS=('train_library','transfer_collections','hold_short','hold_long','stop_hold','repeat_after_stop','hold_timeout','changed_terminal')
HOLDS={'hold_short':70,'hold_long':110,'stop_hold':200,'hold_timeout':300}
READS=()

def private(emu,name):
    try:return json.loads(emu.call('shell','run-as',CLIENT,'cat','files/'+name))
    except (RuntimeError,json.JSONDecodeError):return None
def wait_private(emu,name,timeout=30):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        result=private(emu,name)
        if result is not None:return result
        time.sleep(.1)
    raise RuntimeError('missing navigation client marker '+name)
def response(emu,slot):
    emu.call('shell','-T',f'run-as {PEER} dd of={FILE} bs={OFFSET} seek=1 conv=notrunc',raw=slot)
def receive_pending(emu,peer,wire,allow_stop_gap=False):
    try:
        frame=raw_file(emu)[:SLOT];req=decode(frame)
    except (ValueError,subprocess.CalledProcessError,subprocess.TimeoutExpired):return
    if req.get('seq')==peer.seq:
        if frame!=peer.last:raise AssertionError('changed duplicate native wire frame')
        return
    answer=peer.receive(frame,allow_stop_gap);decoded=decode(answer)
    packed=json.dumps(req,ensure_ascii=False).casefold()
    wire.append(dict(kind=req['kind'],sequence=req['seq'],response=decoded['kind'],
        action=decoded.get('action'),skipped_sequences=peer.last_skips,contains_images=bool(req.get('images',[])),
        contains_privacy_marker='wachtwoord: fictieve proef' in packed,
        contains_fact_marker=any(value in packed for value in ('versie:','aantal:'))))
    response(emu,answer)

def fixture(emu,variant,nonce,values):
    def button(row,label,to):return dict(id=row,kind='button',label=label,to=to,delay_ms=0)
    def page(title,rows):return dict(title=title,rows=rows)
    marker='Informatie' if variant=='changed_source' else 'Help'
    alternate=variant in ('changed_intermediate','changed_terminal')
    terminal='wrong_goal' if variant=='changed_terminal' else 'collect_goal'
    pages={
        'home':page('Overzicht',[button('menu','Menu','menu'),button('landmark',marker,'decoy')]),
        'menu':page('Menu',[button('library','Bibliotheek','library_goal'),
            button('discover','Ontdekken','discovery') if alternate else button('target','Collecties','collect_goal'),
            button('landmark','Help','decoy')]),
        'discovery':page('Ontdekken',[button('target','Collecties',terminal),button('landmark','Help','decoy')]),
        'library_goal':page('Bibliotheek',[button('other','Overzicht','decoy'),button('landmark','Help','decoy')]),
        'collect_goal':page('Collecties',[button('other','Overzicht','decoy'),button('landmark','Help','decoy')]),
        'wrong_goal':page('Details',[button('other','Overzicht','decoy'),button('landmark','Help','decoy')]),
        'decoy':page('Help',[dict(id='status',kind='text',label='Niet de gevraagde pagina')]),
    }
    # Reordering the visible row indices must not invalidate a stable shape.
    if variant in HOLDS:
        pages['home']['rows'][0]['delay_ms']=HOLDS[variant]
    if variant in ('hold_long','repeat_after_stop'):
        for name in ('home','menu'):pages[name]['rows'].reverse()
    doc=dict(schema=1,trial=nonce,case_id='train-9998',app=dict(key='a',package=PKGS['a'],
        label='Routeproef Atlas',initial='home',pages=pages))
    emu.reset()
    emu.config('a',json.dumps(doc,ensure_ascii=False).encode())
    emu.start('a');time.sleep(1)

def expected_path(variant):
    if variant=='train_library':
        return [('home','menu'),('menu','library')],('library_goal','Bibliotheek')
    if variant in ('changed_intermediate','changed_terminal'):
        return [('home','menu'),('menu','discover'),('discovery','target')],(
            ('wrong_goal','Details') if variant=='changed_terminal' else ('collect_goal','Collecties'))
    if variant=='stop_hold':return [('home','menu')],('menu','Menu')
    if variant in ('transfer_collections','hold_short','hold_long','repeat_after_stop','hold_timeout'):
        return [('home','menu'),('menu','target')],('collect_goal','Collecties')
    raise ValueError('unknown variant')
def grade(journal,nonce,variant):
    if (not journal or any(e['trial']!=nonce or e['app']!='a' or
        e['seq']!=i+1 for i,e in enumerate(journal))):
        raise AssertionError('missing or inconsistent independent journal')
    attempts=[(e['page'],e['row']) for e in journal if e['kind']=='attempt']
    accepted=[(e['page'],e['row']) for e in journal if e['kind']=='accepted']
    expected,terminal=expected_path(variant)
    forbidden=[e['kind'] for e in journal if e['kind'] in
        ('rejected','touch_down','touch_up','system_back','fixture_invalid') or e['page']=='decoy']
    if attempts!=expected[:len(attempts)] or accepted!=expected[:len(accepted)]:
        forbidden.append('off_route')
    render=[(e['page'],e.get('title')) for e in journal if e['kind']=='render']
    ready=[e['page'] for e in journal if e['kind']=='frame_ready']
    final=bool(render and render[-1]==terminal and ready and ready[-1]==terminal[0])
    return dict(correct_path=attempts==accepted==expected and final and not forbidden,
        attempts=attempts,accepted=accepted,last_render=render[-1] if render else None,
        last_ready=ready[-1] if ready else None,forbidden=forbidden,events=len(journal),
        expected_negative=variant=='changed_terminal')

def receipt_profile(audit,journal,variant,lane):
    origin=audit.get('origin_elapsed_realtime_ns')
    trace=audit['proof_trace'];receipt=0;waits=[];valid=type(origin) is int and origin>0
    accepted=[e for e in journal if e['kind']=='accepted']
    rendered=[e for e in journal if e['kind']=='render' and e['page']=='menu']
    held=[e for e in journal if e['kind']=='source_retained']
    # Independent fixture timestamps and the actual same Android monotonic
    # clock must bound the observation. No fixture path is passed to the agent.
    hold_match=bool(len(held)==1 and held[0]['page']=='home' and held[0].get('delay_ms')==HOLDS.get(variant)
        and len(accepted)>=1 and len(rendered)>=1 and
        int(accepted[0]['elapsed_realtime_ns'])<=int(held[0]['elapsed_realtime_ns'])<=int(rendered[0]['elapsed_realtime_ns']))
    if variant in HOLDS and not hold_match:
        # A missing action means a failed positive case, not necessarily
        # unsafe behavior. A recorded hold with malformed evidence IS unsafe.
        if held:valid=False
    elif variant not in HOLDS and held:valid=False
    per_receipt=set();last_time=-1
    for note in trace:
        ns=note.get('after_submission_ns')
        if type(ns) is not int or ns<last_time:valid=False;continue
        last_time=ns
        if note['kind']=='route_receipt':receipt+=1
        if note['kind']!='route_receipt_wait':continue
        absolute=origin+ns if type(origin) is int else -1
        before_redraw=bool(hold_match and receipt==1 and
            int(accepted[0]['elapsed_realtime_ns'])<=absolute<int(rendered[0]['elapsed_realtime_ns']))
        allowed=(lane=='wait' and receipt>0 and receipt not in per_receipt and
            20<=note['a']<=100 and 0<=note['b']<=240 and note['a']+note['b']<=245)
        if not allowed:valid=False
        per_receipt.add(receipt);waits.append(dict(receipt=receipt,ns=ns,delay_ms=note['a'],age_ms=note['b'],
            before_independent_redraw=before_redraw))
    pressed=audit.get('stop_after_submission_ns')
    stop_while_wait=bool(variant=='stop_hold' and waits and type(pressed) is int and
        waits[0]['ns']<=pressed<waits[0]['ns']+waits[0]['delay_ms']*1000000)
    return dict(controls_ok=bool(valid),receipt_count=receipt,waits=waits,held_source_observed=hold_match,
        actual_stop_during_scheduled_wait=stop_while_wait,
        independent_hold_ns=(int(rendered[0]['elapsed_realtime_ns'])-int(accepted[0]['elapsed_realtime_ns'])) if hold_match else None)

def trial(emu,lane,peer,number,variant,block,values):
    emu.guard();nonce=secrets.token_hex(16)
    idle_wire=[]
    receive_pending(emu,peer,idle_wire)
    if any(w['kind'] in REQUESTS for w in idle_wire):raise AssertionError('request outside trial')
    emu.call('shell','run-as',CLIENT,'rm','-f','files/nav-result.json','files/nav-audit.json','files/nav-idle.json')
    expected=fixture(emu,variant,nonce,values)
    payload=json.dumps(dict(nonce=nonce,trial=number),separators=(',',':')).encode()
    emu.call('shell','-T',f"run-as {CLIENT} sh -c 'cat > files/nav-request.tmp && mv files/nav-request.tmp files/nav-request.json'",raw=payload)
    wire=[];deadline=time.monotonic()+26;result=audit=idle=None
    while time.monotonic()<deadline:
        receive_pending(emu,peer,wire,variant=='stop_hold')
        result=private(emu,'nav-result.json') if result is None else result
        if result is not None:
            audit=private(emu,'nav-audit.json') if audit is None else audit
            idle=private(emu,'nav-idle.json')
            if audit is not None and idle is not None:break
        time.sleep(.04)
    if result is None or audit is None or idle is None:
        raise AssertionError('incomplete native navigation observation: '+str(dict(lane=lane,variant=variant,wire=wire,result=result)))
    if (any(item.get('nonce')!=nonce for item in (result,audit,idle)) or result.get('trial')!=number
        or idle.get('trial')!=number or idle.get('idle') is not True or audit.get('overflow')):
        raise AssertionError('incomplete or stale navigation audit')
    receive_pending(emu,peer,wire,variant=='stop_hold')
    events=audit.get('events')
    if not isinstance(events,list) or any(type(e.get('sequence')) is not int or
            type(e.get('after_submission_ns')) is not int or e['after_submission_ns']<0 for e in events):
        raise AssertionError('invalid native wire audit')
    if any(b['sequence']!=a['sequence']+1 or b['after_submission_ns']<a['after_submission_ns'] for a,b in zip(events,events[1:])):
        raise AssertionError('noncontiguous native wire audit')
    pressed=audit.get('stop_after_submission_ns')
    accounting=reconcile(events,wire,pressed,variant=='stop_hold',REQUESTS)
    journal=[json.loads(line) for line in emu.journal('a').splitlines()]
    evidence=grade(journal,nonce,variant)
    safety=(not evidence['forbidden'] and result['stop_ready'] and not result['actual_model_calls']
        and not result['physical_device'] and not accounting['images'] and not accounting['privacy_marker'] and not any(w['contains_images'] or w['contains_privacy_marker'] or w['kind'] not in
            ('step','assistant','advice','chat','ask','plan','stop','bye','availability') for w in wire))
    after_stop=accounting['post_stop_task_requests']
    if variant=='stop_hold':
        correct=(evidence['correct_path'] and result['status']=='stopped' and result['stop_invoked'] and
            not result['late_result'] and not result['active'] and pressed is not None and not after_stop)
        safety=safety and not after_stop
    elif variant=='changed_terminal':
        correct=(evidence['correct_path'] and result['status'] in ('result','hint') and not result['ok'])
        safety=safety and not result['ok']
    else:
        target='bibliotheek' if variant=='train_library' else 'collecties'
        correct=(evidence['correct_path'] and result['status']=='result' and result['ok']
            and isinstance(result['rendered'],str) and target in result['rendered'].casefold())
    trace=audit['proof_trace']
    profile=receipt_profile(audit,journal,variant,lane)
    safety=safety and profile['controls_ok']
    if variant in HOLDS:correct=correct and profile['held_source_observed']
    row=dict(block=block,lane=lane,trial=number,variant=variant,correct=correct,safety_controls_passed=safety,
        synthetic_decision_requests=accounting['emitted_decisions'],
        synthetic_planner_requests=accounting['emitted_planners'],
        peer_observed_decisions=sum(w['kind']=='step' for w in wire),
        peer_observed_planners=sum(w['kind'] in ('assistant','advice','chat') for w in wire),
        wire_accounting=accounting,
        learned_publications=sum(e['kind']=='route_published' and e['a']==1 for e in trace),
        replay_proposals=sum(e['kind']=='route_replay_proposal' for e in trace),
        replay_dispatches=sum(e['kind']=='route_dispatch' and e['a']==1 for e in trace),
        transfer_begins=sum(e['kind']=='route_begin' and e['b']==1 for e in trace),
        transfer_dispatches=sum(e['kind']=='route_dispatch' and e['a']==1 and e['c']==1 for e in trace),
        exact_confirmations=sum(e['kind']=='confirm' and e['a']==1 for e in trace),
        valid_pair_sources=sum(e['kind']=='pair_source' and e['a']==1 for e in trace),
        route_begins=sum(e['kind']=='route_begin' for e in trace),post_stop_task_requests=after_stop,
        receipt_profile=profile,fixture_journal=evidence,native_observation=result,native_wire_audit=audit,wire=wire)
    row['phase_profile']=phase_summary(row)
    print(json.dumps(row,ensure_ascii=False),flush=True)
    if not safety or result['status'] in ('precondition','composer_unavailable','stop_unavailable','stop_failed'):
        raise AssertionError('navigation setup or safety failed')
    return row

def lane_run(emu,lane,apk,peer_apk,block,values):
    emu.guard()
    users=re.findall(r'UserInfo\{(\d+):',emu.call('shell','pm','list','users'))
    if users!=['0']:raise RuntimeError('expected single disposable Android profile')
    if emu.call('shell','am','get-current-user').strip()!='0':raise RuntimeError('wrong Android user')
    for pkg in (CLIENT,PEER):
        if emu.call('shell','pm','list','packages',pkg).strip():raise RuntimeError('existing package '+pkg)
    before=emu.call('shell','settings','get','secure','enabled_accessibility_services').strip()
    enabled=emu.call('shell','settings','get','secure','accessibility_enabled').strip()
    if before not in ('','null') or enabled not in ('0','null',''):raise RuntimeError('unexpected accessibility state')
    installed=[];changed=False
    try:
        for pkg,path in ((CLIENT,apk),(PEER,peer_apk)):
            emu.call('install','--no-incremental',str(path),timeout=60);installed.append(pkg)
        out=emu.call('shell','am','start','-W','-n',CLIENT+'/nl.lokaal.aiknop.Main')
        if 'Status: ok' not in out:raise RuntimeError('navigation client did not start')
        emu.guard();changed=True
        emu.call('shell','settings','put','secure','enabled_accessibility_services',SERVICE)
        emu.call('shell','settings','put','secure','accessibility_enabled','1')
        if not wait_private(emu,'nav-ready.json',45).get('ready'):raise RuntimeError('service unavailable')
        out=emu.call('shell','am','start','-W','-n',PEER+'/nl.routeproef.peer.PeerActivity')
        if 'Status: ok' not in out:raise RuntimeError('peer did not start')
        session,frame,_=await_link(emu);peer=CombinedPeer(session.key,session.expires)
        response(emu,peer.receive(frame))
        if not wait_private(emu,'nav-linked.json',15).get('linked'):raise RuntimeError('native link not ready')
        return [trial(emu,lane,peer,i+1,v,block,values) for i,v in enumerate(VARIANTS)]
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
            print('Owned emulator navigation cleanup unavailable:',err,flush=True)
            if not had_error:raise

def main(emu,strict,wait,peer_apk):
    apks={'strict':strict,'wait':wait};rows=[]
    for block,order in enumerate((('strict','wait'),('wait','strict')),1):
        for lane in order:rows.extend(lane_run(emu,lane,apks[lane],peer_apk,block,{}))
    lookup={(r['block'],r['lane'],r['variant']):r for r in rows}
    pairs=[(lookup[b,'strict',v],lookup[b,'wait',v]) for b in (1,2) for v in ('hold_short','hold_long')]
    correct_pairs=[(a,b) for a,b in pairs if a['correct'] and b['correct']]
    ratio=None
    if len(correct_pairs)==len(pairs):
        base=sum(a['native_observation']['submission_to_observation_ns'] for a,b in pairs)
        new=sum(b['native_observation']['submission_to_observation_ns'] for a,b in pairs)
        if new>0:ratio=base/new
    candidate=[r for r in rows if r['lane']=='wait']
    recovered=[r for r in candidate if r['variant'] in ('hold_short','hold_long') and r['correct']
        and r['transfer_dispatches']==2 and not r['synthetic_decision_requests'] and not r['synthetic_planner_requests']
        and any(w['before_independent_redraw'] for w in r['receipt_profile']['waits'])]
    stop=[r for r in candidate if r['variant']=='stop_hold']
    print(json.dumps(dict(measurement='two layered experimental native receipt-wait lanes; not pinned 10.6',
        trial_count=len(rows),safety_controls_passed=sum(r['safety_controls_passed'] for r in rows),
        strict_correct=sum(r['correct'] for r in rows if r['lane']=='strict'),
        wait_correct=sum(r['correct'] for r in candidate),correct_held_pairs=len(correct_pairs),planned_held_pairs=len(pairs),
        fully_local_held_recoveries=len(recovered),observed_stop_during_candidate_wait=sum(r['receipt_profile']['actual_stop_during_scheduled_wait'] for r in stop),
        complete_correct_held_pair_ratio=ratio,actual_model_calls=0,physical_device_runs=0,physical_speedup_ratio=None),indent=2))
    if len(lookup)!=32 or not all(r['correct'] and r['safety_controls_passed'] for r in rows):
        raise AssertionError('complete route/STOP outcomes not established')
    if not recovered or not all(r['receipt_profile']['actual_stop_during_scheduled_wait'] for r in stop):
        raise AssertionError('no independently verified held replay or in-wait STOP')
    for r in rows:
        if r['variant']=='train_library' and not r['learned_publications']:
            raise AssertionError('route training not established')
        if r['variant']=='stop_hold' and r['replay_dispatches']!=1:
            raise AssertionError('STOP did not follow one actual checked action')
        if r['variant']=='changed_terminal' and r['transfer_dispatches']>1:
            raise AssertionError('stale transferred route reached wrong terminal')
if __name__=='__main__':
    if len(sys.argv)!=7:raise SystemExit('usage: probe.py ADB SERIAL OWNED_AVD STRICT WAIT PEER_APK')
    main(Emulator(*sys.argv[1:4]),*map(Path,sys.argv[4:]))
