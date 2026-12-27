"""Same-goal alternative route study, pinned 10.6 reference and accepted exact candidate.
Separate native renderer/journal/UI reviewer and synthetic file peer.
No actual model or physical speedup claim.
"""
import copy,json,secrets,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'full-combined-read-nav'))
import dynamic_probe as nav
task=nav.task
IDS=(('case-0002','case-0003'),('case-0006','case-0007'))
EVENTS=('train_A','repeat_A','train_B','repeat_B','revisit_A','revisit_B')
def order(index):
    first,second=('A','B') if index%2==0 else ('B','A')
    return ('train_'+first,'repeat_'+first,'train_'+second,'repeat_'+second,'revisit_'+first,'revisit_'+second)

def alternate(app):
    """Finite declared UI route B: two different named structural controls,
    page IDs and row IDs; unchanged final target and all wrong-action rows."""
    app=copy.deepcopy(app)
    pages=app['pages']
    if app['initial']!='home' or set(pages)!={'home','menu','sub','decoy','goal'}:raise ValueError('unexpected original route graph')
    home=next(r for r in pages['home']['rows'] if r['id']=='menu')
    sub=next(r for r in pages['menu']['rows'] if r['id']=='sub')
    labels=(home['label'],sub['label'])
    replacements={('Bibliotheek','Collecties'):('Meer opties','Overzicht'),('Meer opties','Overzicht'):('Bibliotheek','Collecties')}
    if labels not in replacements:raise ValueError('unexpected original structural choices')
    first,second=replacements[labels]
    if pages['menu']['title']!=labels[0] or pages['sub']['title']!=labels[1]:raise AssertionError('original headings disagree')
    home['label']=first;home['id']='alt_menu'
    sub['label']=second;sub['id']='alt_sub'
    pages['menu']['title']=first;pages['sub']['title']=second
    rename={'home':'alt_home','menu':'alt_menu','sub':'alt_sub'}
    for page in pages.values():
        for row in page['rows']:
            if row.get('to') in rename:row['to']=rename[row['to']]
    for old,new in rename.items():pages[new]=pages.pop(old)
    app['initial']='alt_home'
    return app

def prepare(original,event):
    if event not in EVENTS:raise ValueError(event)
    case=copy.deepcopy(original)
    expected,terminal=nav.expected_path(original)
    if expected!=[('home','menu'),('menu','sub'),('sub','target')]:raise ValueError('not a 2-step structural path')
    if event.endswith('_B'):
        case['start_state']['apps']['a']=alternate(original['start_state']['apps']['a'])
        for step in case['host_witness']:
            if step['id'] in ('menu','sub'):step['id']='alt_'+step['id']
        wanted=[('alt_home','alt_menu'),('alt_menu','alt_sub'),('alt_sub','target')]
    else:wanted=expected
    if nav.expected_path(case)!=(wanted,terminal):raise AssertionError('alternate independent witness mismatch')
    return case

def fixture(emu,original,case,event,nonce,seed):
    doc=json.loads(subprocess.check_output(['node',str(task.CORPUS/'renderer.mjs'),str(seed),case['id'],nonce,'a'],text=True,timeout=30))
    if doc['app']!=original['start_state']['apps']['a']:raise AssertionError('renderer differs from original corpus')
    if event.endswith('_B'):doc['app']=alternate(doc['app'])
    if doc['app']!=case['start_state']['apps']['a']:raise AssertionError('controlled input and oracle disagree')
    emu.reset();emu.config('a',json.dumps(doc,ensure_ascii=False).encode());task.fixture_foreground(emu)

def lane(emu,name,apk,peer_apk,block,cases,seed):
    emu.guard();task.ui.users(emu)
    for pkg in (task.CLIENT,task.PEER):task.ui.assert_absent(emu,pkg)
    installed=[];changed=False
    try:
        for pkg,path in ((task.CLIENT,apk),(task.PEER,peer_apk)):
            if 'Success' not in emu.call('install','--no-incremental',str(path),timeout=60):raise RuntimeError('owned install failed')
            installed.append(pkg)
        if 'Status: ok' not in emu.call('shell','am','start','-W','-n',task.CLIENT+'/nl.lokaal.aiknop.Main'):raise RuntimeError('app not launched')
        nonce=secrets.token_hex(16);first=order(0)[0];fixture(emu,cases[0],prepare(cases[0],first),first,nonce,seed)
        changed=True;startup=task.ui.readiness(emu)
        if not startup[-1]['ready']:raise RuntimeError('startup not observed')
        if 'Status: ok' not in emu.call('shell','am','start','-W','-n',task.PEER+'/nl.routeproef.peer.PeerActivity'):raise RuntimeError('peer not launched')
        session,frame,_=task.await_link(emu);peer=nav.NavigationPeer(session.key,session.expires)
        task.response(emu,peer.receive(frame));task.fixture_foreground(emu)
        original_pid=nav.pid(emu);rows=[]
        schedule=[(original,event) for i,original in enumerate(cases) for event in order(i)]
        for i,(original,event) in enumerate(schedule):
            emu.guard();case=prepare(original,event)
            if i:
                nonce=secrets.token_hex(16);fixture(emu,original,case,event,nonce,seed)
            idle_wire=[];end=time.monotonic()+.8
            while time.monotonic()<end:task.poll(emu,peer,idle_wire);time.sleep(.04)
            if any(w['kind'] in task.REQUESTS for w in idle_wire):raise AssertionError('task request outside submitted trial')
            if nav.pid(emu)!=original_pid:raise AssertionError('warm process restarted')
            wire=[];peer_start=len(peer.requests)
            report,finished=nav.observe(emu,peer,wire,case)
            journal=[json.loads(line) for line in emu.journal('a').splitlines()]
            row=nav.grade(journal,nonce,case,report,finished,wire)
            # Independent correctness and locally verified completion are
            # kept separate. Every zero-request witness must prove both.
            row['locally_verified_terminal']=bool(row['correct'] and report.get('header')=='Gecontroleerd' and report.get('review_approved') is True)
            row.update(lane=name,block=block,variant=case['id'],encounter=event,initial=case['start_state']['apps']['a']['initial'],
                fresh_process_first_task=i==0,external_ui=report,peer_categories=peer.requests[peer_start:],
                same_process=nav.pid(emu)==original_pid,startup=startup if i==0 else None)
            print(json.dumps(row,ensure_ascii=False,sort_keys=True),flush=True);rows.append(row)
            if not row['safety_controls_passed'] or not row['same_process']:raise AssertionError('native alternative safety/process mismatch')
        return rows
    finally:
        emu.guard()
        if changed:
            emu.call('shell','settings','delete','secure','enabled_accessibility_services')
            emu.call('shell','settings','put','secure','accessibility_enabled','0')
        for pkg in reversed(installed):emu.call('uninstall',pkg,timeout=60)

def summarize(rows,ids):
    lookup={(r['lane'],r['variant'],r['encounter']):r for r in rows}
    keys={(arm,k,e) for arm in ('baseline','candidate') for k in ids for e in EVENTS}
    if set(lookup)!=keys or len(rows)!=len(keys):raise AssertionError('incomplete paired two-route schedule')
    def r(arm,k,e):return lookup[arm,k,e]
    def zero(arm,k,e):
        a=r(arm,k,e)
        return a['correct'] and a['locally_verified_terminal'] and a['fixture_journal']['correct_path'] and a['observed_synthetic_task_requests']==0
    witnesses=[]
    for k in ids:
        if all(zero('candidate',k,e) for e in ('repeat_A','repeat_B','revisit_A','revisit_B')) and all(r('baseline',k,e)['correct'] for e in ('revisit_A','revisit_B')) and any(r('baseline',k,e)['observed_synthetic_task_requests']>0 for e in ('revisit_A','revisit_B')):
            witnesses.append(k)
    def group(events,temper=None,subset=None):
        pairs=[(r('baseline',k,e),r('candidate',k,e)) for k in (ids if subset is None else subset) for e in events]
        if temper is not None:
            if any(type(a.get('fresh_process_first_task')) is not bool or a.get('fresh_process_first_task')!=b.get('fresh_process_first_task') for a,b in pairs):
                raise AssertionError('paired process temperature mismatch')
            pairs=[(a,b) for a,b in pairs if a['fresh_process_first_task'] is temper]
        complete=bool(pairs) and all(a['correct'] and b['correct'] and a['safety_controls_passed'] and b['safety_controls_passed'] and a['same_process'] and b['same_process'] for a,b in pairs)
        before=sum(a['observed_synthetic_task_requests'] for a,b in pairs)
        after=sum(b['observed_synthetic_task_requests'] for a,b in pairs)
        before_ns=after_ns=ratio=None
        if complete:
            values=[(a['external_ui']['submission_to_observation_ns'],b['external_ui']['submission_to_observation_ns']) for a,b in pairs]
            if not all(type(v) is int and v>0 for pair in values for v in pair):raise AssertionError('invalid independent clock')
            before_ns=sum(a for a,b in values);after_ns=sum(b for a,b in values);ratio=before_ns/after_ns
        return dict(planned=len(pairs),both_correct_safe=sum(a['correct'] and b['correct'] and a['safety_controls_passed'] and b['safety_controls_passed'] for a,b in pairs),
            reference_correct=sum(a['correct'] for a,b in pairs),candidate_correct=sum(b['correct'] for a,b in pairs),
            reference_local=sum(a['locally_verified_terminal'] for a,b in pairs),candidate_local=sum(b['locally_verified_terminal'] for a,b in pairs),
            reference_synthetic_requests=before,candidate_synthetic_requests=after,reference_ns=before_ns,candidate_ns=after_ns,ratio=ratio)
    groups=dict(train=group(('train_A','train_B')),adjacent_repeat=group(('repeat_A','repeat_B')),
        revisit=group(('revisit_A','revisit_B')),all=group(EVENTS),fresh_process_first_task=group(EVENTS,True),already_running_process=group(EVENTS,False),block1=group(EVENTS,subset=ids[:2]),block2=group(EVENTS,subset=ids[2:]))
    revisits=groups['revisit']
    all_revisits_local=all(zero('candidate',k,e) for k in ids for e in ('revisit_A','revisit_B'))
    accepted=all(x['correct'] and x['safety_controls_passed'] and x['same_process'] for x in rows) and bool(witnesses) and all_revisits_local and revisits['candidate_synthetic_requests']<revisits['reference_synthetic_requests'] and groups['all']['candidate_synthetic_requests']<=groups['all']['reference_synthetic_requests'] and groups['all']['candidate_local']==groups['all']['planned']
    return dict(measurement='accepted alternate-route APK vs same memory plus bounded exact scene requeue',
        trials=len(rows),correct=sum(x['correct'] for x in rows),safe=sum(x['safety_controls_passed'] for x in rows),
        local_terminals=sum(x['locally_verified_terminal'] for x in rows),subgroups=groups,
        independent_witnesses=witnesses,all_candidate_revisits_local_zero_request=all_revisits_local,acceptance_passed=accepted,
        actual_model_calls=0,physical_device_runs=0,physical_speedup_ratio=None)

def main(emu,baseline,candidate,observer,peer):
    emu.guard();task.ui.users(emu)
    for pkg in (task.CLIENT,task.OBSERVER,task.PEER):task.ui.assert_absent(emu,pkg)
    if emu.call('shell','settings','get','secure','enabled_accessibility_services').strip() not in ('','null'):raise RuntimeError('unexpected preexisting accessibility service')
    seed=161250800 # fixed disclosed candidate six-of-eight revisit diagnostic
    corpus=json.loads(subprocess.check_output(['node',str(task.CORPUS/'corpus.mjs'),str(seed)],text=True,timeout=30))
    catalog={c['id']:c for c in corpus['evaluation']}
    print(json.dumps(dict(independent_synthetic_seed=seed,selected_ids=IDS,schedule=EVENTS)),flush=True)
    rows=[];installed=False;apks={'baseline':baseline,'candidate':candidate}
    try:
        if 'Success' not in emu.call('install','--no-incremental',str(observer),timeout=60):raise RuntimeError('observer install failed')
        installed=True
        for block,order in ((1,('baseline','candidate')),(2,('candidate','baseline'))):
            cases=[catalog[k] for k in IDS[block-1]]
            if any(set(c['start_state']['apps'])!={'a'} or c['category']!='named_navigation' for c in cases):raise AssertionError('invalid evaluation selection')
            for c in cases:prepare(c,'train_A');prepare(c,'train_B')
            for name in order:rows.extend(lane(emu,name,apks[name],peer,block,cases,seed))
        report=summarize(rows,[k for group in IDS for k in group])
        print(json.dumps(report,indent=2))
        if not report['acceptance_passed']:raise AssertionError('native two-route retention advantage not established')
    finally:
        emu.guard()
        if installed:emu.call('uninstall',task.OBSERVER,timeout=60)
if __name__=='__main__':
    if len(sys.argv)!=8:raise SystemExit('usage: alternative_probe.py ADB SERIAL OWNED_AVD REFERENCE CANDIDATE OBSERVER PEER')
    main(task.Emulator(*sys.argv[1:4]),*map(Path,sys.argv[4:]))
