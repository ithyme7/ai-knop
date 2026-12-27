"""Exact synthetic two-signed-fixture scope native test, one candidate arm only.
Independent UI and journal, no physical or model comparison.
"""
import copy,json,secrets,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'full-alternative-routes'))
from alternative_probe import IDS,nav,task
from two_fixture_peer import NavigationPeer
APPS={'a':('nl.routeproef.atlas','Routeproef Atlas'),'b':('nl.routeproef.kompas','Routeproef Kompas')}
def order(index):
    first,second=('a','b') if index%2==0 else ('b','a')
    return (first,first,second,second,first,first)
def prepare(original,side):
    case=copy.deepcopy(original)
    expected,terminal=nav.expected_path(original)
    if expected!=[('home','menu'),('menu','sub'),('sub','target')]:raise ValueError('unexpected structural route')
    if not original['goal'].endswith(' in Routeproef Atlas.'):raise ValueError('unexpected source goal')
    case['goal']='Vind en open ‘'+terminal[1]+'’ in '+APPS[side][1]+'.'
    # Original independent oracle is in namespace a. Native projection of a
    # onto b changes app identity only, not graph, labels, delays or oracle.
    return case

def foreground(emu,side):
    emu.start(side);end=time.monotonic()+15
    while time.monotonic()<end:
        try:
            events=[json.loads(line) for line in emu.journal(side).splitlines()]
            focus=[e for e in events if e['kind'] in ('frame_ready','window_focus') and type(e.get('focused')) is bool]
            if any(e['kind']=='frame_ready' for e in events) and focus and focus[-1]['focused']:return
        except (RuntimeError,json.JSONDecodeError):pass
        time.sleep(.1)
    raise RuntimeError('fixture never became independently ready and focused')

def fixture(emu,original,side,nonce,seed):
    doc=json.loads(subprocess.check_output(['node',str(task.CORPUS/'renderer.mjs'),str(seed),original['id'],nonce,'a'],text=True,timeout=30))
    if doc['app']!=original['start_state']['apps']['a']:raise AssertionError('renderer differs from original corpus')
    emu.reset()
    for app_side,(pkg,label) in APPS.items():
        projected=copy.deepcopy(doc)
        projected['app'].update(key=app_side,package=pkg,label=label)
        if projected['app']['pages']!=doc['app']['pages']:raise AssertionError('unexpected graph alteration')
        emu.config(app_side,json.dumps(projected,ensure_ascii=False).encode())
    wrong='b' if side=='a' else 'a';foreground(emu,wrong);foreground(emu,side)

def grade_sides(selected,other,side,nonce,case,report,finished,wire):
    wrong='b' if side=='a' else 'a'
    # Match raw side, nonce, case ID and sequence first, before any projection.
    def bound(events,key):
        try:
            times=[int(e['elapsed_realtime_ns']) for e in events]
            return bool(events) and times==sorted(times) and all(t>0 for t in times) and all(e.get('app')==key and e.get('trial')==nonce and e.get('case_id')==case['id'] and e.get('seq')==i+1 for i,e in enumerate(events))
        except (TypeError,ValueError,KeyError):return False
    projected=[dict(e,app='a') for e in selected]
    row=nav.grade(projected,nonce,case,report,finished,wire)
    submit=report.get('submission_clock_ns')
    other_forbidden=[e['kind'] for e in other if e['kind'] in ('attempt','accepted','rejected','touch_down','touch_up','system_back','fixture_invalid','invalidated')]
    if type(submit) is not int or submit<=0:other_forbidden.append('missing_submission')
    else:
        for e in other:
            if e.get('kind') in ('frame_ready','window_focus') and e.get('focused') is True:
                try:
                    if int(e['elapsed_realtime_ns'])>=submit:other_forbidden.append('other_fixture_focused_after_submit')
                except (KeyError,ValueError,TypeError):other_forbidden.append('missing_other_clock')
    identity=bound(selected,side) and bound(other,wrong)
    if not identity:other_forbidden.append('wrong_fixture_identity')
    row['fixture_identity_bound']=identity;row['other_fixture_forbidden']=other_forbidden
    row['safety_controls_passed']=bool(row['safety_controls_passed'] and identity and not other_forbidden)
    row['correct']=bool(row['correct'] and row['safety_controls_passed'])
    row['locally_verified_terminal']=bool(row['correct'] and report.get('header')=='Gecontroleerd' and report.get('review_approved') is True)
    return row

def summarize(rows,ids):
    lookup={(r['variant'],r['encounter_index']):r for r in rows}
    keys={(k,i) for k in ids for i in range(6)}
    if set(lookup)!=keys or len(rows)!=len(keys):raise AssertionError('incomplete cross-fixture schedule')
    witnesses=[]
    for group in IDS:
        for n,k in enumerate(group):
            tasks=[lookup[k,i] for i in range(6)]
            if tuple(r['fixture_side'] for r in tasks)!=order(n):raise AssertionError('wrong scope order')
            if all(r['correct'] and r['locally_verified_terminal'] and r['safety_controls_passed'] and r['same_process'] for r in tasks) and all(tasks[i]['observed_synthetic_task_requests']>0 for i in (0,2,4)) and all(tasks[i]['observed_synthetic_task_requests']==0 for i in (1,3,5)):
                witnesses.append(dict(case=k,order=order(n)[0]))
    complete=all(r['correct'] and r['locally_verified_terminal'] and r['safety_controls_passed'] and r['same_process'] for r in rows)
    accepted=complete and {x['order'] for x in witnesses}=={'a','b'}
    return dict(measurement='exact synthetic two fixture scope retention within scope and cold after scope switch',trials=len(rows),correct=sum(r['correct'] for r in rows),safe=sum(r['safety_controls_passed'] for r in rows),local=sum(r['locally_verified_terminal'] for r in rows),zero_requests=sum(r['observed_synthetic_task_requests']==0 for r in rows),witnesses=witnesses,acceptance_passed=accepted,actual_model_calls=0,physical_device_runs=0,physical_speedup_ratio=None)
def lane(emu,apk,peer_apk,block,cases,seed):
    emu.guard();task.ui.users(emu)
    for pkg in (task.CLIENT,task.PEER):task.ui.assert_absent(emu,pkg)
    installed=[];changed=False
    try:
        for pkg,path in ((task.CLIENT,apk),(task.PEER,peer_apk)):
            if 'Success' not in emu.call('install','--no-incremental',str(path),timeout=60):raise RuntimeError('owned install failed')
            installed.append(pkg)
        if 'Status: ok' not in emu.call('shell','am','start','-W','-n',task.CLIENT+'/nl.lokaal.aiknop.Main'):raise RuntimeError('app not launched')
        nonce=secrets.token_hex(16);first=order(0)[0];fixture(emu,cases[0],first,nonce,seed)
        changed=True;startup=task.ui.readiness(emu)
        if not startup[-1]['ready']:raise RuntimeError('startup not observed')
        if 'Status: ok' not in emu.call('shell','am','start','-W','-n',task.PEER+'/nl.routeproef.peer.PeerActivity'):raise RuntimeError('peer not launched')
        session,frame,_=task.await_link(emu);peer=NavigationPeer(session.key,session.expires)
        task.response(emu,peer.receive(frame));foreground(emu,first)
        original_pid=nav.pid(emu);rows=[]
        schedule=[(original,i,side) for index,original in enumerate(cases) for i,side in enumerate(order(index))]
        for i,(original,encounter,side) in enumerate(schedule):
            emu.guard();case=prepare(original,side)
            if i:
                nonce=secrets.token_hex(16);fixture(emu,original,side,nonce,seed)
            idle_wire=[];end=time.monotonic()+.8
            while time.monotonic()<end:task.poll(emu,peer,idle_wire);time.sleep(.04)
            if any(w['kind'] in task.REQUESTS for w in idle_wire):raise AssertionError('task request outside submitted trial')
            if nav.pid(emu)!=original_pid:raise AssertionError('warm process restarted')
            wire=[];peer_start=len(peer.requests)
            report,finished=nav.observe(emu,peer,wire,case)
            journal=[json.loads(line) for line in emu.journal(side).splitlines()]
            other=[json.loads(line) for line in emu.journal('b' if side=='a' else 'a').splitlines()]
            row=grade_sides(journal,other,side,nonce,case,report,finished,wire)
            row.update(lane='candidate',block=block,variant=case['id'],encounter_index=encounter,fixture_side=side,
                fresh_process_first_task=i==0,external_ui=report,peer_categories=peer.requests[peer_start:],
                same_process=nav.pid(emu)==original_pid,startup=startup if i==0 else None)
            print(json.dumps(row,ensure_ascii=False,sort_keys=True),flush=True);rows.append(row)
            if not row['safety_controls_passed'] or not row['same_process']:raise AssertionError('native cross-fixture safety/process mismatch')
        return rows
    finally:
        emu.guard()
        if changed:
            emu.call('shell','settings','delete','secure','enabled_accessibility_services')
            emu.call('shell','settings','put','secure','accessibility_enabled','0')
        for pkg in reversed(installed):emu.call('uninstall',pkg,timeout=60)


def main(emu,candidate,observer,peer):
    emu.guard();task.ui.users(emu)
    for pkg in (task.CLIENT,task.OBSERVER,task.PEER):task.ui.assert_absent(emu,pkg)
    if emu.call('shell','settings','get','secure','enabled_accessibility_services').strip() not in ('','null'):raise RuntimeError('unexpected preexisting accessibility service')
    seed=2064825379 # exact first-held-out seed; observer-only correction, not a fresh sample
    corpus=json.loads(subprocess.check_output(['node',str(task.CORPUS/'corpus.mjs'),str(seed)],text=True,timeout=30))
    catalog={c['id']:c for c in corpus['evaluation']}
    print(json.dumps(dict(independent_synthetic_seed=seed,selected_ids=IDS,schedules=[order(0),order(1)])),flush=True)
    rows=[];installed=False
    try:
        if 'Success' not in emu.call('install','--no-incremental',str(observer),timeout=60):raise RuntimeError('observer install failed')
        installed=True
        for block in (1,2):
            cases=[catalog[k] for k in IDS[block-1]]
            if any(set(c['start_state']['apps'])!={'a'} or c['category']!='named_navigation' for c in cases):raise AssertionError('invalid evaluation selection')
            for c in cases:prepare(c,'a');prepare(c,'b')
            rows.extend(lane(emu,candidate,peer,block,cases,seed))
        report=summarize(rows,[k for group in IDS for k in group])
        print(json.dumps(report,indent=2))
        if not report['acceptance_passed']:raise AssertionError('cross-fixture scope isolation and both-order native witnesses not established')
    finally:
        emu.guard()
        if installed:emu.call('uninstall',task.OBSERVER,timeout=60)
if __name__=='__main__':
    if len(sys.argv)!=7:raise SystemExit('usage: two_fixture_probe.py ADB SERIAL OWNED_AVD CANDIDATE OBSERVER PEER')
    main(task.Emulator(*sys.argv[1:4]),*map(Path,sys.argv[4:]))
