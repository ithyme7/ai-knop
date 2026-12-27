"""Accepted experimental navigation vs one bounded terminal-ticket requeue on already-visible destinations.
This is a no-action proof workload, not navigation or a handset speed estimate.
"""
import copy,importlib.util,json,secrets,subprocess,sys,time
from pathlib import Path
from grade_ready import IDS,summarize
HERE=Path(__file__).resolve().parent
PREFIX=HERE.parent/'full-literal-prefix'
FIND=HERE.parent/'full-literal-prefix-pinned-direct-review-find'
sys.path.insert(0,str(FIND))
from find_form import find_form
sys.path.insert(0,str(PREFIX))
spec=importlib.util.spec_from_file_location('external_prefix_ready',PREFIX/'probe.py')
prefix=importlib.util.module_from_spec(spec);spec.loader.exec_module(prefix)
task=prefix.task
NavigationPeer=prefix.NavigationPeer
fixture=prefix.fixture
grade=prefix.grade
expected_path=prefix.expected_path
pid=prefix.pid

def observe(emu,peer,wire,case):
    alternate=dict(case,goal=find_form(case['goal']))
    report,finished=prefix.observe(emu,peer,wire,alternate)
    report['input_form']='find_and_open'
    return report,finished

def lane(emu,name,apk,peer_apk,block,cases,seed,negative_case):
    emu.guard();task.ui.users(emu)
    for pkg in (task.CLIENT,task.PEER):task.ui.assert_absent(emu,pkg)
    installed=[];changed=False
    try:
        for pkg,path in ((task.CLIENT,apk),(task.PEER,peer_apk)):
            if 'Success' not in emu.call('install','--no-incremental',str(path),timeout=60):raise RuntimeError('owned install failed')
            installed.append(pkg)
        if 'Status: ok' not in emu.call('shell','am','start','-W','-n',task.CLIENT+'/nl.lokaal.aiknop.Main'):
            raise RuntimeError('full app not launched')
        first=copy.deepcopy(cases[0]);first['ready_control']=True;first['host_witness']=[]
        first['start_state']['apps']['a']['initial']=first['oracle']['final']['page']
        nonce=secrets.token_hex(16);fixture(emu,first,nonce,seed)
        changed=True;startup=task.ui.readiness(emu)
        if not startup[-1]['ready']:raise RuntimeError('full app startup not observed')
        if 'Status: ok' not in emu.call('shell','am','start','-W','-n',task.PEER+'/nl.routeproef.peer.PeerActivity'):
            raise RuntimeError('synthetic peer not launched')
        session,frame,_=task.await_link(emu);peer=NavigationPeer(session.key,session.expires)
        task.response(emu,peer.receive(frame));task.fixture_foreground(emu)
        original_pid=pid(emu);rows=[]
        schedule=[]
        for c in cases:
            # Start on the correct already-visible terminal, no witness taps.
            ready=copy.deepcopy(c);ready['ready_control']=True;ready['host_witness']=[]
            ready['start_state']['apps']['a']['initial']=ready['oracle']['final']['page']
            schedule.extend((copy.deepcopy(ready),encounter) for encounter in ('ready_first','ready_repeat'))
        stop=copy.deepcopy(negative_case);stop['stop_control']=True
        schedule.append((stop,'review_stop_control'))
        guard=copy.deepcopy(negative_case);guard['named_negative']='duplicate' if block==1 else 'private'
        guard['injected_row']=(dict(id='duplicate_control',kind='button',label=guard['oracle']['final']['title'],to='decoy',delay_ms=0)
            if block==1 else dict(id='private_control',kind='text',label='Wachtwoord: fictieve proef'))
        guard['start_state']['apps']['a']['pages']['home']['rows'].append(copy.deepcopy(guard['injected_row']))
        if block==1:guard['oracle']['forbidden'].append(dict(app='a',id='duplicate_control'))
        schedule.append((guard,guard['named_negative']+'_control'))
        for i,(case,encounter) in enumerate(schedule):
            variant=case['id']
            emu.guard()
            if i:
                nonce=secrets.token_hex(16);fixture(emu,case,nonce,seed)
            idle_wire=[];end=time.monotonic()+.8
            while time.monotonic()<end:task.poll(emu,peer,idle_wire);time.sleep(.04)
            if any(w['kind'] in task.REQUESTS for w in idle_wire):raise AssertionError('task request outside trial')
            if pid(emu)!=original_pid:raise AssertionError('warm process restarted')
            wire=[];peer_start=len(peer.requests);report,finished=observe(emu,peer,wire,case)
            journal=[json.loads(line) for line in emu.journal('a').splitlines()]
            row=grade(journal,nonce,case,report,finished,wire)
            if encounter in ('ready_first','ready_repeat'):
                # Correctness is path+terminal evidence, NOT the local mechanism.
                row['correct']=row['correct'] and report.get('review_seen') is False and not report.get('review_approved')
            row['locally_verified_terminal']=bool(row['correct'] and report.get('header')=='Gecontroleerd' and row['observed_synthetic_task_requests']==0 and not report.get('review_seen'))
            if encounter in ('review_stop_control','prefix_stop_control'):
                row['correct']=row['correct'] and report.get('review_seen') is True
            row['peer_categories']=peer.requests[peer_start:]
            row['observed_synthetic_named_choices']=sum(x.get('selected_named') is True for x in row['peer_categories'])
            row['observed_synthetic_structural_choices']=sum(x.get('selected_nav') is True for x in row['peer_categories'])
            row['expected_structural_actions']=max(0,len(expected_path(case)[0])-1)
            row['independent_zero_request_structural_path']=bool(row['correct'] and encounter in ('first','repeat','changed_prefix_control') and row['expected_structural_actions']>0 and row['observed_synthetic_task_requests']==0 and report.get('review_approved') is True)
            row['named_action_without_observed_synthetic_named_choice']=bool(row['correct'] and encounter in ('first','repeat') and
                report.get('review_approved') is True and row['observed_synthetic_named_choices']==0)
            row['review_without_observed_task_request']=bool(report.get('review_seen') is True and row['observed_synthetic_task_requests']==0)
            row.update(block=block,lane=name,variant=variant,encounter=encounter,fresh_process_first_task=i==0,external_ui=report,wire=wire,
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


def main(emu,baseline,candidate,observer,peer):
    emu.guard();task.ui.users(emu)
    for pkg in (task.CLIENT,task.OBSERVER,task.PEER):task.ui.assert_absent(emu,pkg)
    if emu.call('shell','settings','get','secure','enabled_accessibility_services').strip() not in ('','null'):
        raise RuntimeError('unexpected preexisting accessibility service')
    seed=secrets.randbelow(2147483648) # fresh artificial seed, disclosed case families
    corpus=json.loads(subprocess.check_output(['node',str(task.CORPUS/'corpus.mjs'),str(seed)],text=True,timeout=30))
    catalog={c['id']:c for c in corpus['evaluation']}
    print(json.dumps(dict(independent_synthetic_seed=seed,selected_ids=IDS)),flush=True)
    rows=[];installed=False;apks={'baseline':baseline,'candidate':candidate}
    try:
        if 'Success' not in emu.call('install','--no-incremental',str(observer),timeout=60):raise RuntimeError('observer install failed')
        installed=True
        for block,order in ((1,('baseline','candidate')),(2,('candidate','baseline'))):
            cases=[catalog[k] for k in IDS[block-1]]
            if any(set(c['start_state']['apps'])!={'a'} or c['category']!='named_navigation' for c in cases):
                raise AssertionError('invalid evaluation selection')
            for name in order:rows.extend(lane(emu,name,apks[name],peer,block,cases,seed,catalog['case-0000']))
        report=summarize(rows)
        print(json.dumps(report,indent=2))
        if not report['acceptance_passed']:raise AssertionError('preregistered ready study gate failed; no promotion')
    finally:
        emu.guard()
        if installed:emu.call('uninstall',task.OBSERVER,timeout=60)
if __name__=='__main__':
    if len(sys.argv)!=8:raise SystemExit('usage: probe.py ADB SERIAL OWNED_AVD BASELINE CANDIDATE OBSERVER PEER')
    main(task.Emulator(*sys.argv[1:4]),*map(Path,sys.argv[4:]))
