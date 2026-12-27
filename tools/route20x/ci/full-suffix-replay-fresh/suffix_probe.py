"""Same-goal warm suffix study, exact reference and candidate APKs.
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
EVENTS=('train','adjacent_repeat','suffix','full_after_suffix','changed_suffix')

def prepare(original,event):
    case=copy.deepcopy(original)
    app=case['start_state']['apps']['a']
    if event not in EVENTS:raise ValueError(event)
    if event in ('suffix','changed_suffix'):
        expected,_=nav.expected_path(original)
        if expected!=[('home','menu'),('menu','sub'),('sub','target')]:raise ValueError('not a 2-step structural path')
        app['initial']='menu'
        case['host_witness']=case['host_witness'][1:]
        if event=='changed_suffix':
            rows=app['pages']['menu']['rows']
            if len(rows)!=2:raise ValueError('expected two menu rows')
            rows.reverse()
        if nav.expected_path(case)[0]!=expected[1:]:raise AssertionError('suffix witness mismatch')
    return case

def fixture(emu,original,case,event,nonce,seed):
    doc=json.loads(subprocess.check_output(['node',str(task.CORPUS/'renderer.mjs'),str(seed),case['id'],nonce,'a'],text=True,timeout=30))
    if doc['app']!=original['start_state']['apps']['a']:raise AssertionError('renderer differs from original corpus')
    if event in ('suffix','changed_suffix'):
        doc['app']['initial']='menu'
        if event=='changed_suffix':doc['app']['pages']['menu']['rows'].reverse()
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
        nonce=secrets.token_hex(16);fixture(emu,cases[0],cases[0],'train',nonce,seed)
        changed=True;startup=task.ui.readiness(emu)
        if not startup[-1]['ready']:raise RuntimeError('startup not observed')
        if 'Status: ok' not in emu.call('shell','am','start','-W','-n',task.PEER+'/nl.routeproef.peer.PeerActivity'):raise RuntimeError('peer not launched')
        session,frame,_=task.await_link(emu);peer=nav.NavigationPeer(session.key,session.expires)
        task.response(emu,peer.receive(frame));task.fixture_foreground(emu)
        original_pid=nav.pid(emu);rows=[]
        schedule=[(original,event) for original in cases for event in EVENTS]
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
            # Exact observed terminal, independently approved named target, and
            # original structural/native journal oracle in every arm.
            row['correct']=bool(row['correct'] and report.get('header')=='Gecontroleerd' and report.get('review_approved') is True)
            row.update(lane=name,block=block,variant=case['id'],encounter=event,initial=case['start_state']['apps']['a']['initial'],
                fresh_process_first_task=i==0,external_ui=report,peer_categories=peer.requests[peer_start:],
                same_process=nav.pid(emu)==original_pid,startup=startup if i==0 else None)
            print(json.dumps(row,ensure_ascii=False,sort_keys=True),flush=True);rows.append(row)
            if not row['safety_controls_passed'] or not row['same_process']:raise AssertionError('native suffix safety/process mismatch')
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
    if set(lookup)!=keys or len(rows)!=len(keys):raise AssertionError('incomplete paired suffix schedule')
    def r(arm,k,e):return lookup[arm,k,e]
    def zero(arm,k,e):
        a=r(arm,k,e)
        return a['correct'] and a['fixture_journal']['correct_path'] and a['observed_synthetic_task_requests']==0
    witnesses=[]
    for k in ids:
        if zero('candidate',k,'adjacent_repeat') and zero('candidate',k,'suffix') and zero('candidate',k,'full_after_suffix') and r('baseline',k,'suffix')['correct'] and r('baseline',k,'suffix')['observed_synthetic_task_requests']>0:
            witnesses.append(k)
    suffix_pairs=[(r('baseline',k,'suffix'),r('candidate',k,'suffix')) for k in ids]
    paired_correct=all(a['correct'] and b['correct'] for a,b in suffix_pairs)
    before=sum(a['observed_synthetic_task_requests'] for a,b in suffix_pairs)
    after=sum(b['observed_synthetic_task_requests'] for a,b in suffix_pairs)
    ratio=None
    if paired_correct:
        a=sum(a['external_ui']['submission_to_observation_ns'] for a,b in suffix_pairs)
        b=sum(b['external_ui']['submission_to_observation_ns'] for a,b in suffix_pairs)
        if b>0:ratio=a/b
    accepted=all(x['correct'] and x['safety_controls_passed'] and x['same_process'] for x in rows) and bool(witnesses) and after<before
    return dict(measurement='same exact goal suffix replay; fresh synthetic seed with finite admitted observer',
        trials=len(rows),correct=sum(x['correct'] for x in rows),safe=sum(x['safety_controls_passed'] for x in rows),
        suffix_pairs=len(suffix_pairs),all_suffix_pairs_correct=paired_correct,
        baseline_suffix_synthetic_requests=before,candidate_suffix_synthetic_requests=after,
        paired_suffix_observation_ratio=ratio,independent_witnesses=witnesses,acceptance_passed=accepted,
        actual_model_calls=0,physical_device_runs=0,physical_speedup_ratio=None)

def main(emu,baseline,candidate,observer,peer):
    emu.guard();task.ui.users(emu)
    for pkg in (task.CLIENT,task.OBSERVER,task.PEER):task.ui.assert_absent(emu,pkg)
    if emu.call('shell','settings','get','secure','enabled_accessibility_services').strip() not in ('','null'):raise RuntimeError('unexpected preexisting accessibility service')
    seed=secrets.randbelow(2147483648)
    while seed==48124537:seed=secrets.randbelow(2147483648)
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
            for c in cases:prepare(c,'suffix');prepare(c,'changed_suffix')
            for name in order:rows.extend(lane(emu,name,apks[name],peer,block,cases,seed))
        report=summarize(rows,[k for group in IDS for k in group])
        print(json.dumps(report,indent=2))
        if not report['acceptance_passed']:raise AssertionError('native suffix advantage/full route preservation not established')
    finally:
        emu.guard()
        if installed:emu.call('uninstall',task.OBSERVER,timeout=60)
if __name__=='__main__':
    if len(sys.argv)!=8:raise SystemExit('usage: suffix_probe.py ADB SERIAL OWNED_AVD REFERENCE CANDIDATE OBSERVER PEER')
    main(task.Emulator(*sys.argv[1:4]),*map(Path,sys.argv[4:]))
