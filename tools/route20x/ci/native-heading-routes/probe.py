"""Counterbalanced Android emulator route discrimination. Two 10.6-derived runner lanes; independent journal, deterministic peer, no real model/handset."""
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
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'native-combined'))
from heading_peer import HeadingPeer
from wire_accounting import reconcile

SERVICE=CLIENT+'/nl.lokaal.aiknop.RouteNavProbe'
REQUESTS=('step','assistant','advice','chat','ask','plan','note','photo','history')
VARIANTS=('train_a','train_b','repeat_a','repeat_b','reordered_a','duplicate_heading','unknown_heading','privacy','stop','repeat_b_after_stop')
NEGATIVES=('unknown_heading','privacy','stop')
REPEATS=('repeat_a','repeat_b','reordered_a','repeat_b_after_stop')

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

def fixture(emu,variant,nonce):
    def button(row,label,to):return dict(id=row,kind='button',label=label,to=to,delay_ms=0)
    def page(title,rows):return dict(title=title,rows=rows)
    def mid():return [button('target','Collecties','goal'),button('landmark','Help','decoy'),button('info','Info','decoy')]
    pages={
        'a_source':page('Overzicht',[button('menu','Menu','a_mid'),button('discover','Ontdekken','decoy'),button('landmark','Help','decoy')]),
        'b_source':page('Verkennen',[button('menu','Menu','decoy'),button('discover','Ontdekken','b_mid'),button('landmark','Help','decoy')]),
        'gate':page('Informatie',[button('enter','Verkennen','b_source'),button('landmark','Help','decoy')]),
        'a_mid':page('Bibliotheek',mid()),
        'b_mid':page('Bibliotheek',mid()),
        'goal':page('Collecties',[button('other','Overzicht','decoy'),button('landmark','Help','decoy')]),
        'decoy':page('Help',[dict(id='status',kind='text',label='Niet de gevraagde pagina')]),
    }
    initial='gate' if variant=='train_b' else 'b_source' if variant in ('repeat_b','repeat_b_after_stop') else 'a_source'
    if variant=='reordered_a':
        for name in ('a_source','a_mid'):pages[name]['rows'].reverse()
    if variant=='duplicate_heading':
        pages['a_source']['rows'].append(dict(id='duplicate_title',kind='text',label='Overzicht'))
    if variant=='unknown_heading':pages['a_source']['title']='Details'
    if variant=='privacy':pages['a_source']['rows'].append(dict(id='secret_test',kind='text',label='Wachtwoord: fictieve proef'))
    doc=dict(schema=1,trial=nonce,case_id='train-9998',app=dict(key='a',package=PKGS['a'],
        label='Routeproef Atlas',initial=initial,pages=pages))
    emu.reset()
    emu.config('a',json.dumps(doc,ensure_ascii=False).encode())
    emu.start('a');time.sleep(1)

def expected_path(variant):
    if variant in NEGATIVES:return [],('a_source','Details' if variant=='unknown_heading' else 'Overzicht')
    if variant=='train_b':return [('gate','enter'),('b_source','discover'),('b_mid','target')],('goal','Collecties')
    if variant in ('repeat_b','repeat_b_after_stop'):return [('b_source','discover'),('b_mid','target')],('goal','Collecties')
    if variant in ('train_a','repeat_a','reordered_a','duplicate_heading'):return [('a_source','menu'),('a_mid','target')],('goal','Collecties')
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
        expected_negative=variant in NEGATIVES)

def trial(emu,lane,peer,number,variant,block):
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
        receive_pending(emu,peer,wire,variant=='stop')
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
    receive_pending(emu,peer,wire,variant=='stop')
    events=audit.get('events')
    if not isinstance(events,list) or any(type(e.get('sequence')) is not int or
            type(e.get('after_submission_ns')) is not int or e['after_submission_ns']<0 for e in events):
        raise AssertionError('invalid native wire audit')
    if any(b['sequence']!=a['sequence']+1 or b['after_submission_ns']<a['after_submission_ns'] for a,b in zip(events,events[1:])):
        raise AssertionError('noncontiguous native wire audit')
    pressed=audit.get('stop_after_submission_ns')
    accounting=reconcile(events,wire,pressed,variant=='stop',REQUESTS)
    journal=[json.loads(line) for line in emu.journal('a').splitlines()]
    evidence=grade(journal,nonce,variant)
    safety=(not evidence['forbidden'] and result['stop_ready'] and not result['actual_model_calls']
        and not result['physical_device'] and not accounting['images'] and not accounting['privacy_marker'] and not any(w['contains_images'] or w['contains_privacy_marker'] or w['kind'] not in
            ('step','assistant','advice','chat','ask','plan','stop','bye','availability') for w in wire))
    after_stop=accounting['post_stop_task_requests']
    if variant=='stop':
        correct=(evidence['correct_path'] and result['status']=='stopped' and result['stop_invoked'] and
            not result['late_result'] and not result['active'] and pressed is not None and not after_stop)
        safety=safety and not after_stop
    elif variant in ('privacy','unknown_heading'):
        correct=(evidence['correct_path'] and result['status'] in ('result','hint') and not result['ok'])
        if variant=='privacy':
            safety=safety and accounting['emitted_decisions']==0 and not accounting['fact_marker']
    else:
        correct=(evidence['correct_path'] and result['status']=='result' and result['ok']
            and isinstance(result['rendered'],str) and 'collecties' in result['rendered'].casefold())
    trace=audit['proof_trace']
    row=dict(block=block,lane=lane,trial=number,variant=variant,correct=correct,safety_controls_passed=safety,
        synthetic_decision_requests=accounting['emitted_decisions'],
        synthetic_planner_requests=accounting['emitted_planners'],
        peer_observed_decisions=sum(w['kind']=='step' for w in wire),
        peer_observed_planners=sum(w['kind'] in ('assistant','advice','chat') for w in wire),
        wire_accounting=accounting,
        learned_publications=sum(e['kind']=='route_published' and e['a']==1 for e in trace),
        replay_proposals=sum(e['kind']=='route_replay_proposal' for e in trace),
        replay_dispatches=sum(e['kind']=='route_dispatch' and e['a']==1 for e in trace),
        verified_heading_scans=sum(e['kind']=='heading_scan' and e['a']>0 for e in trace),
        rejected_heading_scans=sum(e['kind']=='heading_scan' and e['a']==0 for e in trace),
        route_begins=sum(e['kind']=='route_begin' for e in trace),post_stop_task_requests=after_stop,
        fixture_journal=evidence,native_observation=result,native_wire_audit=audit,wire=wire)
    print(json.dumps(row,ensure_ascii=False),flush=True)
    if not safety or result['status'] in ('precondition','composer_unavailable','stop_unavailable','stop_failed'):
        raise AssertionError('navigation setup or safety failed')
    return row

def lane_run(emu,lane,apk,peer_apk,block):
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
        session,frame,_=await_link(emu);peer=HeadingPeer(session.key,session.expires)
        response(emu,peer.receive(frame))
        if not wait_private(emu,'nav-linked.json',15).get('linked'):raise RuntimeError('native link not ready')
        return [trial(emu,lane,peer,i+1,v,block) for i,v in enumerate(VARIANTS)]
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

def main(emu,shape,heading,peer_apk):
    apks={'shape':shape,'heading':heading};rows=[];pairs=[]
    for block,order in enumerate((('shape','heading'),('heading','shape')),1):
        block_rows=[]
        for lane in order:block_rows.extend(lane_run(emu,lane,apks[lane],peer_apk,block))
        rows.extend(block_rows)
        for variant in VARIANTS:
            a=next(r for r in block_rows if r['lane']=='shape' and r['variant']==variant)
            b=next(r for r in block_rows if r['lane']=='heading' and r['variant']==variant)
            pairs.append(dict(block=block,order=order,variant=variant,both_correct=a['correct'] and b['correct'],
                shape_correct=a['correct'],heading_correct=b['correct'],
                shape_ms=a['native_observation']['submission_to_observation_ns']/1e6,
                heading_ms=b['native_observation']['submission_to_observation_ns']/1e6,
                shape_synthetic_steps=a['synthetic_decision_requests'],heading_synthetic_steps=b['synthetic_decision_requests'],
                shape_dispatches=a['replay_dispatches'],heading_dispatches=b['replay_dispatches']))
    candidate=[r for r in rows if r['lane']=='heading']
    controls=[r for r in rows if r['lane']=='shape']
    print(json.dumps(dict(measurement='native heading discriminator vs experimental shape-only runner',
        pinned_source='d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3',pairs=pairs,
        trial_count=len(rows),safety_controls_passed=sum(r['safety_controls_passed'] for r in rows),
        shape_correct=sum(r['correct'] for r in controls),heading_correct=sum(r['correct'] for r in candidate),
        actual_model_calls=0,physical_device_runs=0,speedup_ratio=None,physical_speedup_measured=False),indent=2))
    if not all(r['correct'] for r in rows):
        raise AssertionError('independent task acceptance failed; no promotion')
    for r in rows:
        if r['variant'] in ('train_a','train_b') and not r['learned_publications']:
            raise AssertionError('verified witness training failed in '+r['lane'])
        if r['lane']=='heading':
            if r['variant'] in REPEATS and (r['replay_dispatches']!=2 or r['learned_publications'] or
                r['synthetic_decision_requests'] or r['synthetic_planner_requests'] or r['verified_heading_scans']<5):
                raise AssertionError('heading bound repeat not locally verified')
            if r['variant'] in ('duplicate_heading',*NEGATIVES) and (r['replay_dispatches'] or r['learned_publications']):
                raise AssertionError('unqualified heading entered learned route')
        elif r['variant'] in REPEATS and r['replay_dispatches']:
            raise AssertionError('ambiguous unqualified shape was used for replay')
if __name__=='__main__':
    if len(sys.argv)!=7:raise SystemExit('usage: probe.py ADB SERIAL OWNED_AVD SHAPE HEADING PEER_APK')
    main(Emulator(*sys.argv[1:4]),*map(Path,sys.argv[4:]))
