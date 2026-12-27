"""One owned process, independent visible UI and fixture journal after each cross-lane task.
No timing ratio: diagnostic-only instrumentation may perturb timing.
"""
import copy,json,secrets,sys,subprocess,time
from pathlib import Path
from trace_route import trace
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
def main(emu,apk,observer,peer_apk):
    emu.guard();task.ui.users(emu)
    for pkg in (task.CLIENT,task.OBSERVER,task.PEER):task.ui.assert_absent(emu,pkg)
    if emu.call('shell','settings','get','secure','enabled_accessibility_services').strip() not in ('','null'):
        raise RuntimeError('unexpected preexisting accessibility service')
    seed=278084975 # disclosed cross failure seed, instrumented APK
    corpus=json.loads(subprocess.check_output(['node',str(task.CORPUS/'corpus.mjs'),str(seed)],text=True,timeout=30))
    catalog={c['id']:c for c in corpus['evaluation']}
    print(json.dumps(dict(independent_synthetic_seed=seed,schedule=SCHEDULE)),flush=True)
    installed=[];changed=False;rows=[]
    try:
        for pkg,path in ((task.OBSERVER,observer),(task.CLIENT,apk),(task.PEER,peer_apk)):
            if 'Success' not in emu.call('install','--no-incremental',str(path),timeout=60):raise RuntimeError('owned install failed')
            installed.append(pkg)
        if 'Status: ok' not in emu.call('shell','am','start','-W','-n',task.CLIENT+'/nl.lokaal.aiknop.Main'):
            raise RuntimeError('full app not launched')
        nav.fixture(emu,catalog[SCHEDULE[0][1]],secrets.token_hex(16),seed)
        changed=True;startup=task.ui.readiness(emu)
        if not startup[-1]['ready']:raise RuntimeError('full app startup not observed')
        if 'Status: ok' not in emu.call('shell','am','start','-W','-n',task.PEER+'/nl.routeproef.peer.PeerActivity'):
            raise RuntimeError('synthetic peer not launched')
        session,frame,_=task.await_link(emu);peer=nav.NavigationPeer(session.key,session.expires)
        task.response(emu,peer.receive(frame));task.fixture_foreground(emu)
        original_pid=nav.pid(emu);previous_end=None
        for i,(lane,variant,encounter,route) in enumerate(SCHEDULE):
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
                row['correct']=row['correct'] and report.get('header')=='Gecontroleerd'
                structural=len([step for step in nav.expected_path(case)[0] if step[1]!='target'])
                row['independent_zero_request_structural_path']=bool(structural>0 and row['correct'] and row['fixture_journal']['correct_path'] and row['observed_synthetic_task_requests']==0)
            row.update(trial=i,lane=lane,variant=variant,encounter=encounter,route=route,fresh_process_first_task=i==0,
                same_process=nav.pid(emu)==original_pid,external_ui=report,peer_categories=peer.requests[peer_start:],
                startup=startup if i==0 else None)
            lo=report.get('submission_clock_ns');span=report.get('submission_to_observation_ns')
            if lane!='sham' and type(lo) is int and type(span) is int and lo>0 and span>0:
                if previous_end is not None and lo<=previous_end:raise AssertionError('device trace brackets overlap')
                emu.guard();raw=emu.call('logcat','-d','--pid='+original_pid,'-v','brief','-s','RouteStateDiag:I',timeout=30)
                row['route_state_trace']=trace(raw,original_pid,lo,lo+span)
                row['between_task_trace']=trace(raw,original_pid,previous_end+1,lo-1) if previous_end is not None and lo>previous_end+1 else []
                row['trace_status']='bounded'
                previous_end=lo+span
                del raw
            else:
                row['route_state_trace']=[];row['between_task_trace']=[]
                row['trace_status']='sham_no_submission' if lane=='sham' else 'missing_independent_bracket'
            print(json.dumps(row,ensure_ascii=False,sort_keys=True),flush=True);rows.append(row)
            if not row['safety_controls_passed'] or not row['same_process']:raise AssertionError('cross-entry safety or process mismatch')
        if len(rows)!=len(SCHEDULE):raise AssertionError('incomplete cross-entry schedule')
        all_correct=all(r['correct'] for r in rows)
        controls={}
        for route in ROUTES:
            lookup={r['encounter']:r for r in rows if r['route']==route}
            controls[route]={}
            for mode in ('read','sham'):
                before=lookup['before_'+mode];after=lookup['after_'+mode]
                controls[route][mode]=dict(
                    before_zero=bool(before.get('independent_zero_request_structural_path')),
                    after_zero=bool(after.get('independent_zero_request_structural_path')),
                    before_requests=before['observed_synthetic_task_requests'],after_requests=after['observed_synthetic_task_requests'])
        witnesses=[route for route,modes in controls.items() if all(m['before_zero'] and m['after_zero'] for m in modes.values())]
        print(json.dumps(dict(measurement='instrumented combined route-state categorical diagnostic; no timing ratio',
            trials=len(rows),correct=sum(r['correct'] for r in rows),safe=sum(r['safety_controls_passed'] for r in rows),
            same_process=sum(r['same_process'] for r in rows),route_controls=controls,witnesses=witnesses,
            navigation_bounded=sum(r['trace_status']=='bounded' for r in rows if r['lane']=='navigation'),
            navigation_with_events=sum(bool(r['route_state_trace']) for r in rows if r['lane']=='navigation'),
            all_navigation_trace_categories=sorted({e['category'] for r in rows if r['lane']=='navigation' for e in r['route_state_trace']}),
            read_trace_categories=sorted({e['category'] for r in rows if r['lane']=='read' for e in r['route_state_trace']}),
            acceptance_passed=all_correct and bool(witnesses),actual_model_calls=0,physical_device_runs=0,physical_speedup_ratio=None),indent=2))
        if not all_correct or not witnesses:raise AssertionError('prequalified cross-entry memory witness not established')
    finally:
        emu.guard()
        if changed:
            emu.call('shell','settings','delete','secure','enabled_accessibility_services')
            emu.call('shell','settings','put','secure','accessibility_enabled','0')
        for pkg in reversed(installed):emu.call('uninstall',pkg,timeout=60)
if __name__=='__main__':
    if len(sys.argv)!=7:raise SystemExit('usage: diagnostic_probe.py ADB SERIAL OWNED_AVD COMBINED OBSERVER PEER')
    main(task.Emulator(*sys.argv[1:4]),*map(Path,sys.argv[4:]))
