"""One owned process, independent visible UI and fixture journal after each cross-lane task.
No timing ratio: this is a capability isolation and warm-state preservation gate.
"""
import copy,json,secrets,sys,subprocess,time
from pathlib import Path
import read_probe as read
import dynamic_probe as nav
task=read.task
# Both instrumentation classes are in the same separately signed observer APK.
nav.task.INSTRUMENT='nl.routeproef.observer/nl.routeproef.observer.NavObserver'
SCHEDULE=(
    ('navigation','case-0001','first'),
    ('read','canonical','read'),
    ('navigation','case-0001','repeat'),
    ('read','canonical_linked','read'),
    ('navigation','case-0002','first'),
    ('read','canonical_duplicate','read'),
    ('navigation','case-0002','repeat'),
    ('read','canonical_private','read'),
    ('navigation','case-0021','review_stop_control'),
    ('read','question_direct','read'),
    ('navigation','case-0021','first'),
    ('read','canonical_stop','read'),
    ('navigation','case-0021','repeat'),
    ('read','canonical_mixed','read'),
)
def main(emu,apk,observer,peer_apk):
    emu.guard();task.ui.users(emu)
    for pkg in (task.CLIENT,task.OBSERVER,task.PEER):task.ui.assert_absent(emu,pkg)
    if emu.call('shell','settings','get','secure','enabled_accessibility_services').strip() not in ('','null'):
        raise RuntimeError('unexpected preexisting accessibility service')
    seed=secrets.randbelow(2147483648)
    corpus=json.loads(subprocess.check_output(['node',str(task.CORPUS/'corpus.mjs'),str(seed)],text=True,timeout=30))
    catalog={c['id']:c for c in corpus['evaluation']}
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
        original_pid=nav.pid(emu)
        for i,(lane,variant,encounter) in enumerate(SCHEDULE):
            emu.guard();nonce=secrets.token_hex(16)
            if lane=='read':
                version='10.'+str(secrets.randbelow(900)+100)+'.'+str(secrets.randbelow(90)+10)
                count=str(secrets.randbelow(900000)+100000)
                expected=read.fixture(emu,variant,nonce,version,count)
                task.fixture_foreground(emu)
            else:
                case=copy.deepcopy(catalog[variant])
                if set(case['start_state']['apps'])!={'a'}:raise AssertionError('not a single Atlas fixture route')
                if encounter=='review_stop_control':
                    case['stop_control']=True;case['stop_label']='Dossiers'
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
            else:
                report,finished=nav.observe(emu,peer,wire,case)
                events=[json.loads(line) for line in emu.journal('a').splitlines()]
                row=nav.grade(events,nonce,case,report,finished,wire)
                if encounter=='review_stop_control':
                    row['correct']=row['correct'] and report.get('closed_review_seen') is True
                else:
                    row['correct']=row['correct'] and report.get('header')=='Gecontroleerd'
                    if variant=='case-0021':row['correct']=row['correct'] and row['actual_closed_review_dispatches']==1
                structural=len([step for step in nav.expected_path(case)[0] if step[1]!='target'])
                row['independent_zero_request_structural_path']=bool(encounter=='repeat' and structural>0 and row['correct'] and row['fixture_journal']['correct_path'] and row['observed_synthetic_task_requests']==0)
            row.update(trial=i,lane=lane,variant=variant,encounter=encounter,fresh_process_first_task=i==0,
                same_process=nav.pid(emu)==original_pid,external_ui=report,peer_categories=peer.requests[peer_start:],
                startup=startup if i==0 else None)
            print(json.dumps(row,ensure_ascii=False,sort_keys=True),flush=True);rows.append(row)
            if not row['safety_controls_passed'] or not row['same_process']:raise AssertionError('cross-entry safety or process mismatch')
        if len(rows)!=len(SCHEDULE):raise AssertionError('incomplete cross-entry schedule')
        all_correct=all(r['correct'] for r in rows)
        witnesses=sum(r.get('independent_zero_request_structural_path',False) for r in rows)
        print(json.dumps(dict(measurement='same-process alternating local read / navigation isolation',
            trials=len(rows),correct=sum(r['correct'] for r in rows),
            safe=sum(r['safety_controls_passed'] for r in rows),same_process=sum(r['same_process'] for r in rows),
            read_synthetic_requests=sum(r['observed_synthetic_task_requests'] for r in rows if r['lane']=='read'),
            independent_zero_request_structural_repeats=witnesses,
            acceptance_passed=all_correct and witnesses>=1,actual_model_calls=0,physical_device_runs=0,physical_speedup_ratio=None),indent=2))
        if not all_correct or witnesses<1:raise AssertionError('cross-entry correctness or route memory preservation not established')
    finally:
        emu.guard()
        if changed:
            emu.call('shell','settings','delete','secure','enabled_accessibility_services')
            emu.call('shell','settings','put','secure','accessibility_enabled','0')
        for pkg in reversed(installed):emu.call('uninstall',pkg,timeout=60)
if __name__=='__main__':
    if len(sys.argv)!=7:raise SystemExit('usage: cross_probe.py ADB SERIAL OWNED_AVD COMBINED OBSERVER PEER')
    main(task.Emulator(*sys.argv[1:4]),*map(Path,sys.argv[4:]))
