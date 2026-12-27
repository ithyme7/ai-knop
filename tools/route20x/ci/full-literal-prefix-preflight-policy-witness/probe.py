"""Owned AVD policy command and replay effect schedule. No timing ratio.
Never reads agent preferences, internal cache, logcat, or fixture secrets.
"""
import importlib.util,json,re,secrets,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'full-literal-prefix-policy'))
from grade_policy import grade_policy,policy_rejection_reason
from grade_sequence import SCHEDULE
from grade_adaptive import grade_adaptive_sequence,MAX_REPLAY_ATTEMPTS,valid_navigation,replay_witness
PREFIX=HERE.parent/'full-literal-prefix'
sys.path.insert(0,str(PREFIX))
spec=importlib.util.spec_from_file_location('external_prefix',PREFIX/'probe.py')
prefix=importlib.util.module_from_spec(spec);spec.loader.exec_module(prefix)
task=prefix.task
def journal(emu):
    return [json.loads(line) for line in emu.journal('a').splitlines()]
def idle_wire(emu,peer):
    wire=[];end=time.monotonic()+.8
    while time.monotonic()<end:task.poll(emu,peer,wire);time.sleep(.04)
    if any(w['kind'] not in ('stop','availability','bye') or w['response']!='ack' or
        w['contains_images'] or w['contains_privacy_marker'] or w['contains_fact_marker'] for w in wire):
        raise AssertionError('unexpected wire traffic outside command')
def observe_policy(emu,peer,wire,policy):
    emu.guard()
    if policy not in ('erase','disable','enable'):raise ValueError('unsupported policy')
    command=[emu.adb,'-s',emu.serial,'shell','am','instrument','-w','-e','variant','policy-'+policy,
        '-e','route_policy',policy,task.INSTRUMENT]
    proc=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    try:
        until=time.monotonic()+25
        while proc.poll() is None and time.monotonic()<until:
            task.poll(emu,peer,wire);time.sleep(.035)
        if proc.poll() is None:raise RuntimeError('policy observation timeout')
        output,err=proc.communicate(timeout=5)
        if proc.returncode:raise RuntimeError('policy observer process failed')
        report,finished=task.ui.decode_report(output.replace('\\r',''))
        late=[];until=time.monotonic()+.8
        while time.monotonic()<until:task.poll(emu,peer,late);time.sleep(.045)
        wire.extend(late);report['late_observed_task_requests']=sum(w['kind'] in task.REQUESTS for w in late)
        return report,finished
    finally:
        if proc.poll() is None:proc.kill();proc.communicate(timeout=10)
def run(emu,candidate,peer_apk,case,seed):
    emu.guard();task.ui.users(emu)
    for pkg in (task.CLIENT,task.PEER):task.ui.assert_absent(emu,pkg)
    installed=[];changed=False
    try:
        for pkg,path in ((task.CLIENT,candidate),(task.PEER,peer_apk)):
            if 'Success' not in emu.call('install','--no-incremental',str(path),timeout=60):raise RuntimeError('owned install failed')
            installed.append(pkg)
        if 'Status: ok' not in emu.call('shell','am','start','-W','-n',task.CLIENT+'/nl.lokaal.aiknop.Main'):
            raise RuntimeError('full app not launched')
        nonce=secrets.token_hex(16);prefix.fixture(emu,case,nonce,seed)
        changed=True;startup=task.ui.readiness(emu)
        if not startup[-1]['ready']:raise RuntimeError('full app startup not observed')
        if 'Status: ok' not in emu.call('shell','am','start','-W','-n',task.PEER+'/nl.routeproef.peer.PeerActivity'):
            raise RuntimeError('synthetic peer not launched')
        session,frame,_=task.await_link(emu);peer=prefix.NavigationPeer(session.key,session.expires)
        task.response(emu,peer.receive(frame));task.fixture_foreground(emu)
        original_pid=prefix.pid(emu)
        # Opaque study ID describes this one independently authenticated peer
        # object; do not expose its key or any link handshake frame.
        link_id=secrets.token_hex(12)
        steps=len(prefix.expected_path(case)[0])-1
        if not 1<=steps<=4:raise AssertionError('not a structural-prefix case')
        rows=[]
        for phase,kind,expect in SCHEDULE:
            limit=MAX_REPLAY_ATTEMPTS if expect=='replay' else 1
            for attempt in range(1,limit+1):
                if kind=='navigation' and rows:
                    nonce=secrets.token_hex(16);prefix.fixture(emu,case,nonce,seed)
                idle_wire(emu,peer)
                if prefix.pid(emu)!=original_pid:raise AssertionError('process changed')
                wire=[];previous_seq=peer.seq;peer_start=len(peer.requests)
                if kind=='policy':
                    before=journal(emu)
                    report,finished=observe_policy(emu,peer,wire,expect)
                    after=journal(emu)
                    accepted=grade_policy(expect,before,after,nonce,case['id'],report,finished,wire,previous_seq)
                    reason=policy_rejection_reason(expect,before,after,nonce,case['id'],report,finished,wire,previous_seq)
                    if accepted!=(reason is None):raise AssertionError('policy grader disagreement')
                    # Only categorical fixture timing/focus diagnostics, no labels,
                    # task content, raw journal, tokens, or arbitrary UI strings.
                    additions=after[len(before):]
                    evidence=dict(policy=expect,policy_grade=accepted,safe=accepted,correct=accepted,
                        policy_rejection_reason=reason,fixture_before_events=len(before),fixture_after_events=len(after),
                        fixture_before_tail_kinds=[e.get('kind') for e in before[-5:]],
                        fixture_added_kinds=[e.get('kind') for e in additions],
                        fixture_before_last_focus=next((e.get('focused') for e in reversed(before) if e.get('kind')=='window_focus'),None),
                        fixture_before_latest_ready_focus=next((e.get('focused') for e in reversed(before) if e.get('kind')=='frame_ready'),None),
                        fixture_added_focus=[e.get('focused') for e in additions if e.get('kind')=='window_focus'])
                else:
                    report,finished=prefix.observe(emu,peer,wire,case)
                    grade=prefix.grade(journal(emu),nonce,case,report,finished,wire)
                    picks=peer.requests[peer_start:]
                    evidence=dict(safe=grade['safety_controls_passed'],correct=grade['correct'],
                        named_target_review=report.get('review_approved') is True,
                        terminal_verified=report.get('header')=='Gecontroleerd' and grade['correct'],
                        structural_steps=steps,synthetic_structural_choices=sum(x.get('selected_nav') is True for x in picks),
                        synthetic_named_choices=sum(x.get('selected_named') is True for x in picks),
                        synthetic_task_requests=grade['observed_synthetic_task_requests'])
                    evidence['fixture_grade']=grade['fixture_journal']
                # No re-link, gaps or unobserved model requests; peer validates its
                # one session key and sequence independently on every frame.
                if any(w['sequence']!=previous_seq+j+1 or w['kind']=='link' for j,w in enumerate(wire)):
                    raise AssertionError('wire identity changed')
                if peer.seq!=previous_seq+len(wire) or prefix.pid(emu)!=original_pid:raise AssertionError('process or peer changed')
                start=report.get('submission_clock_ns')
                duration=report.get('submission_to_observation_ns')
                end=start+duration if type(start) is int and type(duration) is int else None
                row=dict(phase=phase,kind=kind,attempt=attempt,case=case['id'],process_identity=original_pid,link_identity=link_id,
                    fixture_nonce=nonce,actual_model_calls=0,physical_device=False,start_ns=start,end_ns=end,
                    external_ui=report,wire=wire,**evidence)
                print(json.dumps(row,ensure_ascii=False,sort_keys=True),flush=True);rows.append(row)
                if not row['safe'] or not row['correct']:raise AssertionError('actual route or policy observation failed closed at '+phase)
                if kind=='navigation' and not valid_navigation(row,steps,expect):
                    raise AssertionError('navigation evidence failed closed before any policy transition')
                if expect!='replay' or replay_witness(row,steps):break
                if attempt==limit:raise AssertionError('bounded first replay witness not observed; no following policy transition')
        accepted=grade_adaptive_sequence(rows,case['id'],original_pid,link_id,steps)
        print(json.dumps(dict(measurement='bounded first replay witness native route policy study',
            trial_count=len(rows),maximum_replay_attempts=MAX_REPLAY_ATTEMPTS,policy_ack_count=sum(r.get('policy_grade') is True for r in rows),
            structural_prefix_steps=steps,policy_effect_sequence_passed=accepted,
            actual_model_calls=0,physical_device_runs=0,physical_speedup_ratio=None)),flush=True)
        if not accepted:raise AssertionError('route policy effects were not independently demonstrated')
    finally:
        emu.guard()
        if changed:
            emu.call('shell','settings','delete','secure','enabled_accessibility_services')
            emu.call('shell','settings','put','secure','accessibility_enabled','0')
        for pkg in reversed(installed):emu.call('uninstall',pkg,timeout=60)
def main(emu,candidate,observer,peer):
    emu.guard();task.ui.users(emu)
    for pkg in (task.CLIENT,task.OBSERVER,task.PEER):task.ui.assert_absent(emu,pkg)
    if emu.call('shell','settings','get','secure','enabled_accessibility_services').strip() not in ('','null'):
        raise RuntimeError('unexpected existing accessibility service')
    seed=secrets.randbelow(2147483648)
    corpus=json.loads(subprocess.check_output(['node',str(task.CORPUS/'corpus.mjs'),str(seed)],text=True,timeout=30))
    case=next(c for c in corpus['evaluation'] if c['id']=='case-0003')
    if set(case['start_state']['apps'])!={'a'} or case['category']!='named_navigation' or len(prefix.expected_path(case)[0])!=3:
        raise AssertionError('unexpected independently generated test case')
    print(json.dumps(dict(independent_synthetic_seed=seed,selected_ids=[case['id']])),flush=True)
    installed=False
    try:
        if 'Success' not in emu.call('install','--no-incremental',str(observer),timeout=60):raise RuntimeError('observer install failed')
        installed=True;run(emu,candidate,peer,case,seed)
    finally:
        emu.guard()
        if installed:emu.call('uninstall',task.OBSERVER,timeout=60)
if __name__=='__main__':
    if len(sys.argv)!=7:raise SystemExit('usage: probe.py ADB SERIAL OWNED_AVD CANDIDATE OBSERVER PEER')
    main(task.Emulator(*sys.argv[1:4]),*map(Path,sys.argv[4:]))
