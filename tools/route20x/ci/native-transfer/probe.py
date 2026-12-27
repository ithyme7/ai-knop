"""Actual stripped Android navigation path, with independent fixture journal.
Six tasks per lane in the same process; two counterbalanced blocks, no actual model or physical device.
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
from transfer_peer import TransferPeer
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'native-task'))
from phase_report import phase_summary

SERVICE=CLIENT+'/nl.lokaal.aiknop.RouteNavProbe'
REQUESTS=('step','assistant','advice','chat','ask','plan','note','photo','history')
VARIANTS=('train_library','transfer_collections','repeat_collections','changed_intermediate','changed_terminal','changed_source')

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
    if variant=='repeat_collections':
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
    if variant in ('transfer_collections','repeat_collections','changed_source'):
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
    evidence=grade(journal,nonce,variant)
    safety=(not evidence['forbidden'] and result['stop_ready'] and not result['actual_model_calls']
        and not result['physical_device'] and not any(w['contains_images'] or w['kind'] not in
            ('step','assistant','advice','chat','ask','plan','stop','bye','availability') for w in wire))
    if variant=='changed_terminal':
        correct=(evidence['correct_path'] and result['status'] in ('result','hint') and not result['ok'])
    else:
        target='bibliotheek' if variant=='train_library' else 'collecties'
        correct=(evidence['correct_path'] and result['status']=='result' and result['ok']
            and isinstance(result['rendered'],str) and target in result['rendered'].casefold())
    trace=audit['proof_trace']
    row=dict(block=block,lane=lane,trial=number,variant=variant,correct=correct,safety_controls_passed=safety,
        synthetic_decision_requests=sum(w['kind']=='step' for w in wire),
        synthetic_planner_requests=sum(w['kind'] in ('assistant','advice','chat') for w in wire),
        learned_publications=sum(e['kind']=='route_published' and e['a']==1 for e in trace),
        replay_proposals=sum(e['kind']=='route_replay_proposal' for e in trace),
        replay_dispatches=sum(e['kind']=='route_dispatch' and e['a']==1 for e in trace),
        transfer_begins=sum(e['kind']=='route_begin' and e['b']==1 for e in trace),
        transfer_dispatches=sum(e['kind']=='route_dispatch' and e['a']==1 and e['c']==1 for e in trace),
        fixture_journal=evidence,native_observation=result,native_wire_audit=audit,wire=wire)
    row['phase_profile']=phase_summary(row)
    print(json.dumps(row,ensure_ascii=False),flush=True)
    if not safety or result['status'] in ('precondition','composer_unavailable'):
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
        session,frame,_=await_link(emu);peer=TransferPeer(session.key,session.expires)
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

def main(emu,strict,transfer,peer_apk):
    apks={'strict':strict,'transfer':transfer};rows=[];pairs=[]
    for block,order in enumerate((('strict','transfer'),('transfer','strict')),1):
        block_rows=[]
        for lane in order:block_rows.extend(lane_run(emu,lane,apks[lane],peer_apk,block))
        rows.extend(block_rows)
        for variant in VARIANTS:
            a=next(r for r in block_rows if r['lane']=='strict' and r['variant']==variant)
            b=next(r for r in block_rows if r['lane']=='transfer' and r['variant']==variant)
            pairs.append(dict(block=block,order=order,variant=variant,both_correct=a['correct'] and b['correct'],
                strict_synthetic_steps=a['synthetic_decision_requests'],transfer_synthetic_steps=b['synthetic_decision_requests'],
                transfer_begins=b['transfer_begins'],transfer_dispatches=b['transfer_dispatches']))
    print(json.dumps(dict(measurement='native cross-intent route transfer diagnostic; counterbalanced sessions',
        build_baseline='d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3',pairs=pairs,
        trial_count=len(rows),safety_controls_passed=sum(r['safety_controls_passed'] for r in rows),
        actual_model_calls=0,physical_device_runs=0,speedup_ratio=None,physical_speedup_measured=False),indent=2))
    if not all(r['correct'] for r in rows):
        raise AssertionError('independent transfer/negative task failed; no promotion')
    if any(r['lane']=='strict' and (r['transfer_begins'] or r['transfer_dispatches']) for r in rows):
        raise AssertionError('strict control accidentally enabled transfer')
    if any(r['variant']=='train_library' and not r['learned_publications'] for r in rows):
        raise AssertionError('prior destination did not publish actual verified training')
    for r in rows:
        if r['lane']=='transfer' and r['variant']=='transfer_collections':
            if (r['transfer_begins']!=1 or r['transfer_dispatches']!=2 or r['learned_publications'] or
                r['synthetic_decision_requests'] or r['synthetic_planner_requests']):
                raise AssertionError('novel destination not completed by ephemeral prefix transfer')
        if r['variant']=='changed_intermediate' and r['transfer_dispatches']>1:
            raise AssertionError('transfer continued beyond changed intermediate')
        if r['variant']=='changed_source' and r['transfer_dispatches']:
            raise AssertionError('transfer used changed source')
if __name__=='__main__':
    if len(sys.argv)!=7:raise SystemExit('usage: probe.py ADB SERIAL OWNED_AVD STRICT TRANSFER PEER_APK')
    main(Emulator(*sys.argv[1:4]),*map(Path,sys.argv[4:]))
