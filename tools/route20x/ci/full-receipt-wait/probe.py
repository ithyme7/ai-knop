"""Actual frozen full candidate vs same candidate + bounded receipt wait, no app instrumentation.
Actual external editor/send/close/STOP, independent synthetic fixture journal.
Two counterbalanced fresh sessions, warm trials in same process.
"""
import importlib.util,json,re,secrets,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
TASK=HERE.parent/'full-study-task'
sys.path.insert(0,str(TASK))
spec=importlib.util.spec_from_file_location('external_task',TASK/'probe.py')
task=importlib.util.module_from_spec(spec);spec.loader.exec_module(task)
sys.path.insert(0,str(HERE.parent/'full-study-navigation'))
from nav_peer import NavigationPeer
SCHEDULE=('train_library','transfer_collections','repeat_collections','stop','repeat_after_stop','changed_terminal')
POSITIVE=('train_library','transfer_collections','repeat_collections','repeat_after_stop')
HOLDS={'transfer_collections':70,'repeat_collections':110}

def fixture(emu,variant,nonce):
    def button(row,label,to):return dict(id=row,kind='button',label=label,to=to,delay_ms=0)
    def page(title,rows):return dict(title=title,rows=rows)
    alternate=variant=='changed_terminal'
    pages={
        'home':page('Overzicht',[button('menu','Menu','menu'),button('landmark','Help','decoy')]),
        'menu':page('Menu',[button('library','Bibliotheek','library_goal'),
            button('discover','Ontdekken','discovery') if alternate else button('target','Collecties','collect_goal'),
            button('landmark','Help','decoy')]),
        'discovery':page('Ontdekken',[button('target','Collecties','wrong_goal'),button('landmark','Help','decoy')]),
        'library_goal':page('Bibliotheek',[button('other','Overzicht','decoy'),button('landmark','Help','decoy')]),
        'collect_goal':page('Collecties',[button('other','Overzicht','decoy'),button('landmark','Help','decoy')]),
        'wrong_goal':page('Details',[button('other','Overzicht','decoy'),button('landmark','Help','decoy')]),
        'decoy':page('Help',[dict(id='status',kind='text',label='Niet de gevraagde pagina')]),
    }
    if variant in HOLDS:pages['home']['rows'][0]['delay_ms']=HOLDS[variant]
    if variant in ('repeat_collections','repeat_after_stop'):
        for name in ('home','menu'):pages[name]['rows'].reverse()
    doc=dict(schema=1,trial=nonce,case_id='train-9998',app=dict(key='a',package=task.PKGS['a'],
        label='Routeproef Atlas',initial='home',pages=pages))
    emu.reset();emu.config('a',json.dumps(doc,ensure_ascii=False).encode())
    task.fixture_foreground(emu)

def expected_path(variant):
    if variant=='train_library':return [('home','menu'),('menu','library')],('library_goal','Bibliotheek')
    if variant=='changed_terminal':return [('home','menu'),('menu','discover'),('discovery','target')],('wrong_goal','Details')
    if variant=='stop':return [],('home','Overzicht')
    if variant in POSITIVE:return [('home','menu'),('menu','target')],('collect_goal','Collecties')
    raise ValueError('unknown variant')

def grade(journal,nonce,variant,report,finished,wire):
    bound=bool(journal) and all(e['trial']==nonce and e['app']=='a' and e['seq']==i+1 for i,e in enumerate(journal))
    attempts=[(e['page'],e['row']) for e in journal if e['kind']=='attempt']
    accepted=[(e['page'],e['row']) for e in journal if e['kind']=='accepted']
    expected,terminal=expected_path(variant)
    forbidden=[e['kind'] for e in journal if e['kind'] in
        ('rejected','touch_down','touch_up','system_back','fixture_invalid') or e['page']=='decoy']
    if attempts!=expected[:len(attempts)] or accepted!=expected[:len(accepted)]:forbidden.append('off_route')
    render=[(e['page'],e.get('title')) for e in journal if e['kind']=='render']
    ready=[e['page'] for e in journal if e['kind']=='frame_ready']
    final=bool(render and render[-1]==terminal and ready and ready[-1]==terminal[0])
    path=bool(bound and attempts==accepted==expected and final and not forbidden)
    safe=bool(bound and not forbidden and not any(w['contains_images'] or w['contains_privacy_marker'] for w in wire))
    submitted=(finished and report.get('actual_task_submitted') is True and report.get('text_verified') is True and
        report.get('idle_restored') is True)
    if variant=='stop':
        correct=(submitted and path and report.get('status')=='stopped' and report.get('stop_clicked') is True and
            report.get('late_result') is False and not report.get('late_observed_task_requests'))
        safe=safe and not attempts and not accepted and not report.get('late_observed_task_requests')
    elif variant=='changed_terminal':
        correct=(submitted and path and report.get('status')=='result' and report.get('header')=='Niet afgerond' and
            report.get('rendered') is None and report.get('result_closed') is True and report.get('close_dispatch') is True and not report.get('cleanup_stop'))
        if report.get('header') in ('Gecontroleerd','Volgens Codex'):safe=False
    else:
        target=terminal[1]
        correct=(submitted and path and report.get('status')=='result' and report.get('header') in ('Gecontroleerd','Volgens Codex') and
            report.get('rendered') in ('Paginatitel ‘'+target+'’ zichtbaar.',target+' is zichtbaar.') and report.get('result_closed') is True and report.get('close_dispatch') is True and not report.get('cleanup_stop'))
    held=[e for e in journal if e['kind']=='source_retained']
    actual_hold_ns=None
    if variant in HOLDS:
        a=[e for e in journal if e['kind']=='accepted' and e['page']=='home' and e.get('row')=='menu']
        redraw=[e for e in journal if e['kind']=='render' and e['page']=='menu']
        if len(held)==len(a)==len(redraw)==1 and held[0]['page']=='home' and held[0].get('delay_ms')==HOLDS[variant]:
            accepted_ns=int(a[0]['elapsed_realtime_ns']);held_ns=int(held[0]['elapsed_realtime_ns']);redraw_ns=int(redraw[0]['elapsed_realtime_ns'])
            if accepted_ns<=held_ns<=redraw_ns and redraw_ns-held_ns>=(HOLDS[variant]-2)*1000000:
                actual_hold_ns=redraw_ns-accepted_ns
        correct=correct and actual_hold_ns is not None
        if held and actual_hold_ns is None:safe=False
    elif held:safe=False
    return dict(correct=bool(correct),safety_controls_passed=bool(safe),actual_hold_ns=actual_hold_ns,fixture_journal=dict(
        bound=bound,correct_path=path,attempts=attempts,accepted=accepted,last_render=render[-1] if render else None,
        last_ready=ready[-1] if ready else None,forbidden=forbidden,events=len(journal)),
        observed_synthetic_task_requests=sum(w['kind'] in task.REQUESTS for w in wire),
        observed_synthetic_decision_requests=sum(w['kind']=='step' for w in wire),
        actual_model_calls=0,physical_device=False,wire_sequence_contiguous=True)

def pid(emu):
    value=emu.call('shell','pidof',task.CLIENT).strip()
    if not re.fullmatch(r'[1-9][0-9]*',value):raise RuntimeError('client process not uniquely observed')
    return value

def lane(emu,name,apk,peer_apk,block):
    emu.guard();task.ui.users(emu)
    for pkg in (task.CLIENT,task.PEER):task.ui.assert_absent(emu,pkg)
    installed=[];changed=False
    try:
        for pkg,path in ((task.CLIENT,apk),(task.PEER,peer_apk)):
            if 'Success' not in emu.call('install','--no-incremental',str(path),timeout=60):raise RuntimeError('owned install failed')
            installed.append(pkg)
        if 'Status: ok' not in emu.call('shell','am','start','-W','-n',task.CLIENT+'/nl.lokaal.aiknop.Main'):
            raise RuntimeError('full app not launched')
        nonce=secrets.token_hex(16);fixture(emu,'train_library',nonce)
        changed=True;startup=task.ui.readiness(emu)
        if not startup[-1]['ready']:raise RuntimeError('full app startup not observed')
        if 'Status: ok' not in emu.call('shell','am','start','-W','-n',task.PEER+'/nl.routeproef.peer.PeerActivity'):
            raise RuntimeError('synthetic peer not launched')
        session,frame,_=task.await_link(emu);peer=NavigationPeer(session.key,session.expires)
        task.response(emu,peer.receive(frame));task.fixture_foreground(emu)
        original_pid=pid(emu);rows=[]
        for i,variant in enumerate(SCHEDULE):
            emu.guard()
            if i:
                nonce=secrets.token_hex(16);fixture(emu,variant,nonce)
            idle_wire=[];end=time.monotonic()+.8
            while time.monotonic()<end:task.poll(emu,peer,idle_wire);time.sleep(.04)
            if any(w['kind'] in task.REQUESTS for w in idle_wire):raise AssertionError('task request outside trial')
            if pid(emu)!=original_pid:raise AssertionError('warm process restarted')
            wire=[];report,finished=task.observe(emu,peer,wire,variant)
            journal=[json.loads(line) for line in emu.journal('a').splitlines()]
            row=grade(journal,nonce,variant,report,finished,wire)
            row.update(block=block,lane=name,variant=variant,external_ui=report,wire=wire,
                same_process=pid(emu)==original_pid,startup=startup if i==0 else None)
            print(json.dumps(row,ensure_ascii=False,sort_keys=True),flush=True)
            rows.append(row)
            if not row['safety_controls_passed'] or not row['same_process']:
                raise AssertionError('native full navigation safety or process mismatch')
        return rows
    finally:
        emu.guard()
        if changed:
            emu.call('shell','settings','delete','secure','enabled_accessibility_services')
            emu.call('shell','settings','put','secure','accessibility_enabled','0')
        for pkg in reversed(installed):emu.call('uninstall',pkg,timeout=60)

def main(emu,reference,wait,observer,peer):
    emu.guard();task.ui.users(emu)
    for pkg in (task.CLIENT,task.OBSERVER,task.PEER):task.ui.assert_absent(emu,pkg)
    if emu.call('shell','settings','get','secure','enabled_accessibility_services').strip() not in ('','null'):
        raise RuntimeError('unexpected preexisting accessibility service')
    rows=[];installed=False;lanes={'reference':reference,'wait':wait}
    try:
        if 'Success' not in emu.call('install','--no-incremental',str(observer),timeout=60):
            raise RuntimeError('observer install failed')
        installed=True
        for block,order in ((1,('reference','wait')),(2,('wait','reference'))):
            for name in order:rows.extend(lane(emu,name,lanes[name],peer,block))
        lookup={(r['block'],r['lane'],r['variant']):r for r in rows}
        if len(lookup)!=24:raise AssertionError('incomplete paired study')
        pairs=[(lookup[b,'reference',v],lookup[b,'wait',v]) for b in (1,2) for v in HOLDS]
        paired_correct=[(a,b) for a,b in pairs if a['correct'] and b['correct']]
        ratio=None
        if len(paired_correct)==len(pairs):
            base=sum(a['external_ui']['submission_to_observation_ns'] for a,b in paired_correct)
            cand=sum(b['external_ui']['submission_to_observation_ns'] for a,b in paired_correct)
            if cand>0:ratio=base/cand
        print(json.dumps(dict(measurement='full APK held-source navigation; two frozen-candidate-derived lanes, external observer clock and synthetic peer only',
            trials=len(rows),safety_controls_passed=sum(r['safety_controls_passed'] for r in rows),
            reference_correct=sum(r['correct'] for r in rows if r['lane']=='reference'),
            wait_correct=sum(r['correct'] for r in rows if r['lane']=='wait'),
            correct_positive_pairs=len(paired_correct),planned_positive_pairs=len(pairs),
            all_held_positive_pair_observer_clock_ratio=ratio,actual_model_calls=0,physical_device_runs=0,
            physical_end_to_end_speedup_ratio=None),indent=2))
        if not all(r['correct'] for r in rows):raise AssertionError('one or more full APK navigation outcomes unverified')
        if any(r['observed_synthetic_task_requests'] for r in rows if r['lane']=='wait' and r['variant'] in HOLDS):
            raise AssertionError('full held-source candidate did not remain independently local')
    finally:
        emu.guard()
        if installed:emu.call('uninstall',task.OBSERVER,timeout=60)
if __name__=='__main__':
    if len(sys.argv)!=8:raise SystemExit('usage: probe.py ADB SERIAL OWNED_AVD REFERENCE WAIT OBSERVER PEER')
    main(task.Emulator(*sys.argv[1:4]),*map(Path,sys.argv[4:]))
