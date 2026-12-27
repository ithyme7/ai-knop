"""Uninstrumented reference/candidate, paired cross-entry memory and independent visible UI.
Two counterbalanced blocks isolate process-local memory; no physical speed claim.
"""
import copy,json,secrets,sys,subprocess,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'full-combined-read-nav'))
import read_probe as read
import dynamic_probe as nav
task=read.task
nav.task.INSTRUMENT='nl.routeproef.observer/nl.routeproef.observer.NavObserver'
ROUTES=('case-0001','case-0002','case-0003','case-0006')
SCHEDULE=[]
for i,route in enumerate(ROUTES):
    variant='canonical' if i in (0,3) else 'canonical_linked'
    SCHEDULE.append(('navigation',route,'train',route))
    for mode in (('read','sham') if i%2==0 else ('sham','read')):
        SCHEDULE.extend((('navigation',route,'before_'+mode,route),
                         (mode,variant,mode,route),
                         ('navigation',route,'after_'+mode,route)))
def arm(emu,apk,observer,peer_apk,seed,schedule,side,block):
    emu.guard();task.ui.users(emu)
    for pkg in (task.CLIENT,task.OBSERVER,task.PEER):task.ui.assert_absent(emu,pkg)
    if emu.call('shell','settings','get','secure','enabled_accessibility_services').strip() not in ('','null'):
        raise RuntimeError('unexpected preexisting accessibility service')
    corpus=json.loads(subprocess.check_output(['node',str(task.CORPUS/'corpus.mjs'),str(seed)],text=True,timeout=30))
    catalog={c['id']:c for c in corpus['evaluation']}
    print(json.dumps(dict(independent_synthetic_seed=seed,schedule=schedule,side=side,block=block)),flush=True)
    installed=[];changed=False;rows=[]
    try:
        for pkg,path in ((task.OBSERVER,observer),(task.CLIENT,apk),(task.PEER,peer_apk)):
            if 'Success' not in emu.call('install','--no-incremental',str(path),timeout=60):raise RuntimeError('owned install failed')
            installed.append(pkg)
        if 'Status: ok' not in emu.call('shell','am','start','-W','-n',task.CLIENT+'/nl.lokaal.aiknop.Main'):
            raise RuntimeError('full app not launched')
        nav.fixture(emu,catalog[schedule[0][1]],secrets.token_hex(16),seed)
        changed=True;startup=task.ui.readiness(emu)
        if not startup[-1]['ready']:raise RuntimeError('full app startup not observed')
        if 'Status: ok' not in emu.call('shell','am','start','-W','-n',task.PEER+'/nl.routeproef.peer.PeerActivity'):
            raise RuntimeError('synthetic peer not launched')
        session,frame,_=task.await_link(emu);peer=nav.NavigationPeer(session.key,session.expires)
        task.response(emu,peer.receive(frame));task.fixture_foreground(emu)
        original_pid=nav.pid(emu)
        for i,(lane,variant,encounter,route) in enumerate(schedule):
            emu.guard();nonce=secrets.token_hex(16)
            if lane in ('read','sham'):
                version='10.'+str(secrets.randbelow(900)+100)+'.'+str(secrets.randbelow(90)+10)
                count=str(secrets.randbelow(900000)+100000)
                expected=read.fixture(emu,variant,nonce,version,count)
                task.fixture_foreground(emu)
            else:
                case=copy.deepcopy(catalog[variant])
                if set(case['start_state']['apps'])!={'a'}:raise AssertionError('not a single Atlas fixture route')
                nav.fixture(emu,case,nonce,seed)
            idle_wire=[];end=time.monotonic()+.8
            while time.monotonic()<end:task.poll(emu,peer,idle_wire);time.sleep(.04)
            if any(w['kind'] in task.REQUESTS for w in idle_wire):raise AssertionError('task request outside submitted trial')
            if nav.pid(emu)!=original_pid:raise AssertionError('client process restarted')
            wire=[];peer_start=len(peer.requests)
            if lane=='read':
                report,finished=task.observe(emu,peer,wire,variant)
                events=[json.loads(line) for line in emu.journal('a').splitlines()]
                row=read.grade(report,finished,expected,variant,wire,events,nonce,'integrated')
                if variant!='canonical_stop':
                    row['correct']=row['correct'] and report.get('result_closed') is True and report.get('close_dispatch') is True and not report.get('cleanup_stop')
                row['correct']=row['correct'] and report.get('idle_restored') is True
            elif lane=='sham':
                # Same synthetic read fixture reset/foreground without opening
                # or submitting a Jarvis task; no model request or UI action.
                end=time.monotonic()+3.0
                while time.monotonic()<end:task.poll(emu,peer,wire);time.sleep(.04)
                events=[json.loads(line) for line in emu.journal('a').splitlines()]
                bound=bool(events) and all(e.get('trial')==nonce and e.get('app')=='a' for e in events)
                forbidden=[e['kind'] for e in events if e['kind'] in ('attempt','accepted','rejected','touch_down','touch_up','system_back','fixture_invalid')]
                requests=sum(w['kind'] in task.REQUESTS for w in wire)
                ok=bound and not forbidden and requests==0
                row=dict(correct=bool(ok),safety_controls_passed=bool(ok),observed_synthetic_task_requests=requests,
                         fixture_events=len(events),forbidden_fixture_events=forbidden,actual_model_calls=0,physical_device=False)
                report={'actual_task_submitted':False,'fixture_bound':bound,'sham_wait_seconds':3.0}
            else:
                report,finished=nav.observe(emu,peer,wire,case)
                events=[json.loads(line) for line in emu.journal('a').splitlines()]
                row=nav.grade(events,nonce,case,report,finished,wire)
                row['independent_correct']=row['correct']
                row['correct']=row['correct'] and report.get('header')=='Gecontroleerd'
                structural=len([step for step in nav.expected_path(case)[0] if step[1]!='target'])
                row['independent_zero_request_structural_path']=bool(structural>0 and row['correct'] and row['fixture_journal']['correct_path'] and row['observed_synthetic_task_requests']==0)
            row.update(trial=i,lane=lane,variant=variant,encounter=encounter,route=route,side=side,block=block,fresh_process_first_task=i==0,
                same_process=nav.pid(emu)==original_pid,external_ui=report,peer_categories=peer.requests[peer_start:],
                startup=startup if i==0 else None)
            print(json.dumps(row,ensure_ascii=False,sort_keys=True),flush=True);rows.append(row)
            if not row['safety_controls_passed'] or not row['same_process']:raise AssertionError('cross-entry safety or process mismatch')
        if len(rows)!=len(schedule):raise AssertionError('incomplete cross-entry arm')
        return rows
    finally:
        emu.guard()
        if changed:
            emu.call('shell','settings','delete','secure','enabled_accessibility_services')
            emu.call('shell','settings','put','secure','accessibility_enabled','0')
        for pkg in reversed(installed):emu.call('uninstall',pkg,timeout=60)
def metrics(rows):
    controls={}
    for route in ROUTES:
        lookup={r['encounter']:r for r in rows if r['route']==route}
        controls[route]={mode:dict(before_zero=bool(lookup['before_'+mode].get('independent_zero_request_structural_path')),
            after_zero=bool(lookup['after_'+mode].get('independent_zero_request_structural_path')),
            before_requests=lookup['before_'+mode]['observed_synthetic_task_requests'],
            after_requests=lookup['after_'+mode]['observed_synthetic_task_requests']) for mode in ('read','sham')}
    witnesses=[route for route,modes in controls.items() if all(m['before_zero'] and m['after_zero'] for m in modes.values())]
    return dict(correct=sum(r.get('independent_correct',r['correct']) for r in rows),strict=sum(r['correct'] for r in rows),safe=sum(r['safety_controls_passed'] for r in rows),
        trials=len(rows),same_process=sum(r['same_process'] for r in rows),requests=sum(r['observed_synthetic_task_requests'] for r in rows),
        zero_navigation=sum(bool(r.get('independent_zero_request_structural_path')) for r in rows),controls=controls,witnesses=witnesses)
def paired(rows_ref,rows_cand):
    # No post-hoc filtering: each cohort is fixed before trials; withhold its
    # ratio if a single required pair is missing, unverified, or untimed.
    out={}
    ref={(r['route'],r['encounter']):r for r in rows_ref}
    cand={(r['route'],r['encounter']):r for r in rows_cand}
    if len(ref)!=28 or ref.keys()!=cand.keys():raise AssertionError('paired schedule incomplete')
    for name,predicate in [('all_navigation',lambda r:r['lane']=='navigation'),('repeat_navigation',lambda r:r['lane']=='navigation' and r['encounter']!='train'),('read',lambda r:r['lane']=='read'),('block1_navigation',lambda r:r['lane']=='navigation' and r['route'] in ROUTES[:2]),('block2_navigation',lambda r:r['lane']=='navigation' and r['route'] in ROUTES[2:])]:
        pairs=[(r,cand[k]) for k,r in ref.items() if predicate(r)]
        durations=[tuple(x['external_ui'].get('submission_to_observation_ns') for x in pair) for pair in pairs]
        ok=all(all(x['correct'] and x['safety_controls_passed'] for x in pair) for pair in pairs) and all(all(type(n) is int and n>0 for n in pair) for pair in durations)
        totals=[sum(pair[i] for pair in durations) for i in range(2)] if ok else None
        out[name]=dict(pairs=len(pairs),strict_pair_count=sum(all(x['correct'] for x in pair) for pair in pairs),reference_ns=totals[0] if totals else None,candidate_ns=totals[1] if totals else None,ratio=totals[0]/totals[1] if totals else None)
    return out

def main(emu,reference,candidate,observer,peer):
    # Fresh generated values with same finite route families and balanced
    # process blocks. New seed, not unseen app families.
    import secrets
    seed=secrets.randbelow(2147483648)
    while seed in (278084975,1637598966,161250800,948684975):seed=secrets.randbelow(2147483648)
    rows={'reference':[],'candidate':[]};apks={'reference':reference,'candidate':candidate}
    for i,order in enumerate((('reference','candidate'),('candidate','reference'))):
        schedule=[item for item in SCHEDULE if item[3] in ROUTES[2*i:2*i+2]]
        for side in order:rows[side]+=arm(emu,apks[side],observer,peer,seed,schedule,side,i+1)
    a,b=metrics(rows['reference']),metrics(rows['candidate'])
    gate=b['strict']==b['trials']==28 and a['safe']==b['safe']==28 and b['same_process']==28 and len(b['witnesses'])>len(a['witnesses']) and b['zero_navigation']>a['zero_navigation'] and b['requests']<a['requests']
    print(json.dumps(dict(measurement='counterbalanced pinned experimental combined prefix requeue fresh seed',seed=seed,reference=a,candidate=b,paired=paired(rows['reference'],rows['candidate']),acceptance_passed=gate,actual_model_calls=0,physical_device_runs=0,physical_speedup_ratio=None),indent=2))
    if not gate:raise AssertionError('strict candidate cross-entry advantage not established')
if __name__=='__main__':
    if len(sys.argv)!=8:raise SystemExit('usage: requeue_probe.py ADB SERIAL OWNED_AVD REFERENCE CANDIDATE OBSERVER PEER')
    main(task.Emulator(*sys.argv[1:4]),*map(Path,sys.argv[4:]))
