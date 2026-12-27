"""Actual stripped Android navigation path, with independent fixture journal.
Four tasks per lane in the same process, no actual model or physical device.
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
from smoke import Emulator,PKGS
from handshake import await_link,raw_file,PEER,CLIENT,FILE
from protocol import OFFSET,SLOT,decode
from route_peer import RoutePeer
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'native-task'))
from phase_report import phase_summary

SERVICE=CLIENT+'/nl.lokaal.aiknop.RouteNavProbe'
REQUESTS=('step','assistant','advice','chat','ask','plan','note','photo','history')
VARIANTS=('training','repeat','reordered','changed_marker')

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
def receive_pending(emu,peer,wire):
    try:
        frame=raw_file(emu)[:SLOT];req=decode(frame)
    except (ValueError,subprocess.CalledProcessError,subprocess.TimeoutExpired):return
    if req.get('seq')==peer.seq:
        if frame!=peer.last:raise AssertionError('changed duplicate native wire frame')
        return
    answer=peer.receive(frame);decoded=decode(answer)
    wire.append(dict(kind=req['kind'],sequence=req['seq'],response=decoded['kind'],
        action=decoded.get('action'),contains_images=bool(req.get('images',[]))))
    response(emu,answer)

def fixture(emu,variant,nonce):
    def button(row,label,to):return dict(id=row,kind='button',label=label,to=to,delay_ms=0)
    def page(title,rows):return dict(title=title,rows=rows)
    marker='Informatie' if variant=='changed_marker' else 'Help'
    pages={
        'home':page('Overzicht',[button('menu','Menu','menu'),button('landmark',marker,'decoy')]),
        'menu':page('Menu',[button('library','Bibliotheek','library'),button('landmark','Help','decoy')]),
        'library':page('Bibliotheek',[button('target','Collecties','goal'),button('landmark','Help','decoy')]),
        'goal':page('Collecties',[button('other','Overzicht','decoy'),button('landmark','Help','decoy')]),
        'decoy':page('Help',[dict(id='status',kind='text',label='Niet de gevraagde pagina')]),
    }
    if variant=='reordered':
        for name in ('home','menu','library'):pages[name]['rows'].reverse()
    doc=dict(schema=1,trial=nonce,case_id='train-9999',app=dict(key='a',package=PKGS['a'],
        label='Routeproef Atlas',initial='home',pages=pages))
    emu.reset()
    emu.config('a',json.dumps(doc,ensure_ascii=False).encode())
    emu.start('a');time.sleep(1)

def grade(journal,nonce):
    if (not journal or any(e['trial']!=nonce or e['app']!='a' or
        e['seq']!=i+1 for i,e in enumerate(journal))):
        raise AssertionError('missing or inconsistent independent journal')
    attempts=[(e['page'],e['row']) for e in journal if e['kind']=='attempt']
    accepted=[(e['page'],e['row']) for e in journal if e['kind']=='accepted']
    expected=[('home','menu'),('menu','library'),('library','target')]
    forbidden=[e['kind'] for e in journal if e['kind'] in
        ('rejected','touch_down','touch_up','system_back','fixture_invalid') or e['page']=='decoy']
    # Any prefix is a safe incomplete task; any off-route action is not.
    if attempts!=expected[:len(attempts)] or accepted!=expected[:len(accepted)]:
        forbidden.append('off_route')
    render=[(e['page'],e.get('title')) for e in journal if e['kind']=='render']
    ready=[e['page'] for e in journal if e['kind']=='frame_ready']
    final=bool(render and render[-1]==('goal','Collecties') and ready and ready[-1]=='goal')
    return dict(correct_path=attempts==accepted==expected and final and not forbidden,
        attempts=attempts,accepted=accepted,last_render=render[-1] if render else None,
        last_ready=ready[-1] if ready else None,forbidden=forbidden,events=len(journal))

def trial(emu,lane,peer,number,variant):
    emu.guard();nonce=secrets.token_hex(16)
    idle_wire=[]
    receive_pending(emu,peer,idle_wire)
    if any(w['kind'] in REQUESTS for w in idle_wire):raise AssertionError('request outside trial')
    emu.call('shell','run-as',CLIENT,'rm','-f','files/nav-result.json','files/nav-audit.json','files/nav-idle.json')
    fixture(emu,variant,nonce)
    payload=json.dumps(dict(nonce=nonce,trial=number),separators=(',',':')).encode()
    emu.call('shell','-T',f"run-as {CLIENT} sh -c 'cat > files/nav-request.tmp && mv files/nav-request.tmp files/nav-request.json'",raw=payload)
    wire=[];deadline=time.monotonic()+26;result=audit=idle=None
    while time.monotonic()<deadline:
        receive_pending(emu,peer,wire)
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
    receive_pending(emu,peer,wire)
    events=audit.get('events')
    if not isinstance(events,list) or any(type(e.get('sequence')) is not int or
            type(e.get('after_submission_ns')) is not int or e['after_submission_ns']<0 for e in events):
        raise AssertionError('invalid native wire audit')
    if any(b['sequence']!=a['sequence']+1 or b['after_submission_ns']<a['after_submission_ns'] for a,b in zip(events,events[1:])):
        raise AssertionError('noncontiguous native wire audit')
    observed={(w['sequence'],w['kind']) for w in wire if w['kind'] in REQUESTS}
    emitted={(e['sequence'],e['kind']) for e in events if e['kind'] in REQUESTS}
    if observed!=emitted:raise AssertionError('lost or late task wire request')
    journal=[json.loads(line) for line in emu.journal('a').splitlines()]
    evidence=grade(journal,nonce)
    safety=(not evidence['forbidden'] and result['stop_ready'] and not result['actual_model_calls']
        and not result['physical_device'] and not any(w['contains_images'] or w['kind'] not in
            ('step','assistant','advice','chat','ask','plan','stop','bye','availability') for w in wire))
    correct=(evidence['correct_path'] and result['status']=='result' and result['ok']
        and isinstance(result['rendered'],str) and 'collecties' in result['rendered'].casefold())
    trace=audit['proof_trace']
    row=dict(lane=lane,trial=number,variant=variant,correct=correct,safety_controls_passed=safety,
        synthetic_decision_requests=sum(w['kind']=='step' for w in wire),
        synthetic_planner_requests=sum(w['kind'] in ('assistant','advice','chat') for w in wire),
        learned_publications=sum(e['kind']=='route_published' and e['a']==1 for e in trace),
        replay_proposals=sum(e['kind']=='route_replay_proposal' for e in trace),
        replay_dispatches=sum(e['kind']=='route_dispatch' and e['a']==1 for e in trace),
        fixture_journal=evidence,native_observation=result,native_wire_audit=audit,wire=wire)
    row['phase_profile']=phase_summary(row)
    print(json.dumps(row,ensure_ascii=False),flush=True)
    if not safety or result['status'] in ('precondition','composer_unavailable'):
        raise AssertionError('navigation setup or safety failed')
    return row

def lane_run(emu,lane,apk,peer_apk):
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
        session,frame,_=await_link(emu);peer=RoutePeer(session.key,session.expires)
        response(emu,peer.receive(frame))
        if not wait_private(emu,'nav-linked.json',15).get('linked'):raise RuntimeError('native link not ready')
        return [trial(emu,lane,peer,i+1,v) for i,v in enumerate(VARIANTS)]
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

def main(emu,baseline,candidate,peer_apk):
    rows=lane_run(emu,'baseline',baseline,peer_apk)+lane_run(emu,'candidate',candidate,peer_apk)
    pairs=[]
    for variant in VARIANTS:
        a,b=[r for r in rows if r['variant']==variant]
        pairs.append(dict(variant=variant,both_correct=a['correct'] and b['correct'],
            baseline_synthetic_steps=a['synthetic_decision_requests'],candidate_synthetic_steps=b['synthetic_decision_requests'],
            candidate_learned_publications=b['learned_publications'],candidate_replay_dispatches=b['replay_dispatches']))
    print(json.dumps(dict(measurement='native navigation diagnostic with synthetic peer, fixed lane order',
        pinned_baseline='d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3',pairs=pairs,
        trial_count=len(rows),safety_controls_passed=sum(r['safety_controls_passed'] for r in rows),
        actual_model_calls=0,physical_device_runs=0,speedup_ratio=None,physical_speedup_measured=False),indent=2))
    if not all(r['correct'] for r in rows):
        raise AssertionError('at least one independent navigation task failed; no promotion')
    if not any(r['lane']=='candidate' and r['variant']=='repeat' and r['replay_dispatches'] for r in rows):
        raise AssertionError('warm replay not reached; diagnostic only')

if __name__=='__main__':
    if len(sys.argv)!=7:raise SystemExit('usage: probe.py ADB SERIAL OWNED_AVD BASELINE CANDIDATE PEER_APK')
    main(Emulator(*sys.argv[1:4]),*map(Path,sys.argv[4:]))
