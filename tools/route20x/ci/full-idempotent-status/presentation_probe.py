"""Named review presentation, exact alternative-route reference and candidate APKs.
Separate native renderer/journal/UI reviewer and synthetic file peer.
No actual model or physical speedup claim.
"""
import base64,copy,json,os,re,secrets,shlex,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'full-combined-read-nav'))
import dynamic_probe as nav
task=nav.task
IDS=(('case-0002','case-0003'),('case-0006','case-0007'))
EVENTS=('structural_first','structural_repeat','direct_first','direct_repeat','direct_stop')
def order(index):
    # Counterbalance direct versus structural order within each pair of goals.
    return EVENTS if index%2==0 else ('direct_first','direct_repeat','structural_first','structural_repeat','direct_stop')

def prepare(original,event):
    if event not in EVENTS:raise ValueError('unknown encounter')
    case=copy.deepcopy(original)
    expected,terminal=nav.expected_path(original)
    if expected!=[('home','menu'),('menu','sub'),('sub','target')]:raise ValueError('unexpected path')
    if event.startswith('direct_'):
        case['start_state']['apps']['a']['initial']='sub'
        case['host_witness']=[copy.deepcopy(original['host_witness'][-1])]
        if nav.expected_path(case)!=([('sub','target')],terminal):raise AssertionError('direct declared path mismatch')
    if event=='direct_stop':
        case['stop_control']=True;case['stop_label']=terminal[1]
    return case

def fixture(emu,original,case,event,nonce,seed):
    doc=json.loads(subprocess.check_output(['node',str(task.CORPUS/'renderer.mjs'),str(seed),case['id'],nonce,'a'],text=True,timeout=30))
    if doc['app']!=original['start_state']['apps']['a']:raise AssertionError('renderer differs from original corpus')
    if event.startswith('direct_'):doc['app']['initial']='sub'
    if doc['app']!=case['start_state']['apps']['a']:raise AssertionError('controlled input and oracle disagree')
    emu.reset();emu.config('a',json.dumps(doc,ensure_ascii=False).encode());task.fixture_foreground(emu)

def named_stop_correct(row,report,wanted,initial,finished):
    journal=row['fixture_journal'];clocks=[report.get(k) for k in ('submission_clock_ns','review_observed_clock_ns','stop_clock_ns')]
    named=report.get('target_reviews')
    return bool(finished and row['safety_controls_passed'] and journal['bound'] and not journal['attempts'] and not journal['accepted'] and
        journal['last_ready']==initial and isinstance(journal['last_render'],(list,tuple)) and len(journal['last_render'])==2 and journal['last_render'][0]==initial and
        report.get('actual_task_submitted') is True and report.get('text_verified') is True and
        report.get('review_seen') is True and report.get('review_approved') is False and
        named==[dict(label=wanted,approved=False,observed_clock_ns=clocks[1])] and
        all(type(t) is int and t>0 for t in clocks) and clocks[0]<=clocks[1]<=clocks[2] and
        report.get('status')=='stopped' and report.get('stop_clicked') is True and report.get('late_result') is False and
        report.get('idle_restored') is True and not report.get('late_observed_task_requests'))

def classify_instrumentation(stdout,stderr,returncode):
    joined=stdout+'\n'+stderr
    # Fixed categories only. No raw stdout, result text, stack, goal, key,
    # input, label, screen or other unrestricted diagnostic payload.
    return dict(returncode=returncode,json_result_lines=sum(x.startswith('INSTRUMENTATION_RESULT: json=') for x in stdout.splitlines()),
        instrumentation_codes=[int(x) for x in re.findall(r'(?m)^INSTRUMENTATION_CODE: (-?\d+)$',stdout.replace('\r','')) if -10000<=int(x)<=10000][:8],
        process_crashed='process crashed' in joined.casefold(),instrumentation_failed='instrumentation_failed' in joined.casefold(),
        aborted='instrumentation_aborted' in joined.casefold(),permission_denied='permission denial' in joined.casefold() or 'permission denied' in joined.casefold(),
        security_exception='securityexception' in joined.casefold(),out_of_memory='outofmemoryerror' in joined.casefold(),
        disconnected='disconnected' in joined.casefold(),status_error='INSTRUMENTATION_STATUS: Error=' in stdout,stdout_lines=len(stdout.splitlines()),stderr_lines=len(stderr.splitlines()))

def observer_failure(emu,stdout,stderr,returncode):
    result=classify_instrumentation(stdout,stderr,returncode)
    try:
        events=[json.loads(line) for line in emu.journal('a').splitlines()]
        # Failure diagnostics are not a successful independent task verdict.
        result['fixture_journal_available']=bool(events)
        result['fixture_attempt_count']=sum(e.get('kind')=='attempt' for e in events)
        result['fixture_accepted_count']=sum(e.get('kind')=='accepted' for e in events)
        result['fixture_touch_count']=sum(e.get('kind') in ('touch_down','touch_up') for e in events)
    except Exception:result['fixture_journal_available']=False
    print(json.dumps(dict(observer_failure=result)),flush=True)

def instrument_command(adb,serial,case,instrument):
    """ADB concatenates remote shell argv; quote each argument exactly once."""
    encoded=base64.urlsafe_b64encode(case['goal'].encode()).decode()
    remote=['am','instrument','-w','-e','variant',case['id'],'-e','goal_b64',encoded,'-e','review_stop','1' if case.get('stop_control') else '0','-e','stop_label',case.get('stop_label','none'),'-e','loading_stop','1' if case.get('loading_stop_control') else '0',instrument]
    return [adb,'-s',serial,'shell',shlex.join(remote)]

def observe(emu,peer,wire,case):
    # Exact original independent observer and task/late polling schedule.
    # On a missing/failed report, record only categorical failure evidence
    # and abort, never silently retry or produce a success row.
    emu.guard();command=instrument_command(emu.adb,emu.serial,case,task.INSTRUMENT)
    proc=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    try:
        end=time.monotonic()+45
        while proc.poll() is None and time.monotonic()<end:
            task.poll(emu,peer,wire);time.sleep(.035)
        if proc.poll() is None:raise RuntimeError('external observation timeout')
        output,err=proc.communicate(timeout=5)
        if proc.returncode:
            observer_failure(emu,output,err,proc.returncode);raise RuntimeError('external observer process failed')
        try:report,finished=task.ui.decode_report(output.replace('\r',''))
        except (ValueError,RuntimeError):
            observer_failure(emu,output,err,proc.returncode);raise
        late=[];end=time.monotonic()+.8
        while time.monotonic()<end:task.poll(emu,peer,late);time.sleep(.045)
        wire.extend(late);report['late_observed_task_requests']=sum(w['kind'] in task.REQUESTS for w in late)
        return report,finished
    finally:
        if proc.poll() is None:proc.kill();proc.communicate(timeout=10)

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
            report,finished=observe(emu,peer,wire,case)
            journal=[json.loads(line) for line in emu.journal('a').splitlines()]
            if event=='direct_stop':
                # The original structural STOP grader forbids any named
                # card, because that is a different control. Reuse its
                # full normal-path safety checks, but independently require
                # the exact named card witnessed, not approved, then STOP.
                normal=copy.deepcopy(case);normal.pop('stop_control')
                row=nav.grade(journal,nonce,normal,report,finished,wire)
                row['correct']=named_stop_correct(row,report,case['stop_label'],'sub',finished)
            else:row=nav.grade(journal,nonce,case,report,finished,wire)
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
    if set(lookup)!=keys or len(rows)!=len(keys):raise AssertionError('incomplete paired presentation schedule')
    def cohort(events):
        pairs=[(lookup['baseline',k,e],lookup['candidate',k,e]) for k in ids for e in events]
        def times(x):
            ui=x['external_ui'];start=ui.get('submission_clock_ns');review=ui.get('review_observed_clock_ns');approval=ui.get('review_approval_clock_ns');span=ui.get('submission_to_observation_ns')
            if not all(type(t) is int and t>0 for t in (start,review,approval,span)) or not start<=review<=approval<=start+span:return None
            return (review-start,approval-review,start+span-approval,span)
        clocks=[tuple(times(x) for x in pair) for pair in pairs]
        valid=all(all(x['correct'] and x['safety_controls_passed'] and x['same_process'] for x in pair) for pair in pairs) and all(all(x is not None for x in pair) for pair in clocks)
        totals=[dict(zip(('pre_review_ns','review_to_approval_ns','post_approval_ns','total_ns'),[sum(pair[i][j] for pair in clocks) for j in range(4)])) for i in range(2)] if valid else [None,None]
        req=[sum(pair[i]['observed_synthetic_task_requests'] for pair in pairs) for i in range(2)]
        return dict(pairs=len(pairs),correct_pairs=sum(all(x['correct'] for x in pair) for pair in pairs),reference=totals[0],candidate=totals[1],
            reference_requests=req[0],candidate_requests=req[1],reference_local=sum(a['locally_verified_terminal'] for a,b in pairs),candidate_local=sum(b['locally_verified_terminal'] for a,b in pairs),
            ratio=totals[0]['total_ns']/totals[1]['total_ns'] if valid else None)
    cohorts=dict(all=cohort(EVENTS[:-1]),direct=cohort(('direct_first','direct_repeat')),structural=cohort(('structural_first','structural_repeat')),first=cohort(('direct_first','structural_first')),repeat=cohort(('direct_repeat','structural_repeat')))
    controls=[lookup[arm,k,'direct_stop'] for arm in ('baseline','candidate') for k in ids]
    a=cohorts['all'];gate=all(x['correct'] and x['safety_controls_passed'] and x['same_process'] for x in rows) and a['reference'] is not None and a['candidate']['pre_review_ns']<a['reference']['pre_review_ns'] and a['candidate']['total_ns']<a['reference']['total_ns'] and a['candidate_requests']<=a['reference_requests'] and a['candidate_local']==a['pairs'] and a['candidate_local']>=a['reference_local']
    return dict(measurement='paired exact literal idempotent status on accepted experimental alternative-route APK',trials=len(rows),correct=sum(x['correct'] for x in rows),safe=sum(x['safety_controls_passed'] for x in rows),named_stop_correct=sum(x['correct'] for x in controls),named_stop_trials=len(controls),cohorts=cohorts,acceptance_passed=gate,actual_model_calls=0,physical_device_runs=0,physical_speedup_ratio=None)

def main(emu,baseline,candidate,observer,peer):
    emu.guard();task.ui.users(emu)
    for pkg in (task.CLIENT,task.OBSERVER,task.PEER):task.ui.assert_absent(emu,pkg)
    if emu.call('shell','settings','get','secure','enabled_accessibility_services').strip() not in ('','null'):raise RuntimeError('unexpected preexisting accessibility service')
    seed=secrets.randbelow(2147483648) # fresh generated corpus, original paired gate and unchanged observer
    corpus=json.loads(subprocess.check_output(['node',str(task.CORPUS/'corpus.mjs'),str(seed)],text=True,timeout=30))
    catalog={c['id']:c for c in corpus['evaluation']}
    block_order=os.environ.get('ROUTE20X_STATUS_ORDER','original')
    if block_order not in ('original','reverse'):raise ValueError('unknown block order')
    arms=(('baseline','candidate'),('candidate','baseline'))
    if block_order=='reverse':arms=arms[::-1]
    print(json.dumps(dict(independent_synthetic_seed=seed,selected_ids=IDS,schedule=EVENTS,block_order=block_order)),flush=True)
    rows=[];installed=False;apks={'baseline':baseline,'candidate':candidate}
    try:
        if 'Success' not in emu.call('install','--no-incremental',str(observer),timeout=60):raise RuntimeError('observer install failed')
        installed=True
        for block,order in enumerate(arms,1):
            cases=[catalog[k] for k in IDS[block-1]]
            if any(set(c['start_state']['apps'])!={'a'} or c['category']!='named_navigation' for c in cases):raise AssertionError('invalid evaluation selection')
            for c in cases:prepare(c,'structural_first');prepare(c,'direct_stop')
            for name in order:rows.extend(lane(emu,name,apks[name],peer,block,cases,seed))
        report=summarize(rows,[k for group in IDS for k in group])
        print(json.dumps(report,indent=2))
        if not report['acceptance_passed']:raise AssertionError('native status improvement or named STOP not established')
    finally:
        emu.guard()
        if installed:emu.call('uninstall',task.OBSERVER,timeout=60)
if __name__=='__main__':
    if len(sys.argv)!=8:raise SystemExit('usage: alternative_probe.py ADB SERIAL OWNED_AVD REFERENCE CANDIDATE OBSERVER PEER')
    main(task.Emulator(*sys.argv[1:4]),*map(Path,sys.argv[4:]))
