"""Same independent prefix lane and grade; study review presentation latency.
Predeclared direct-only primary interval; structural replay must not regress.
"""
import importlib.util,json,secrets,subprocess,sys
from pathlib import Path
from grade_intervals import review_intervals
HERE=Path(__file__).resolve().parent
PREFIX=HERE.parent/'full-literal-prefix'
sys.path.insert(0,str(PREFIX))
spec=importlib.util.spec_from_file_location('external_prefix_reveal',PREFIX/'probe.py')
prefix=importlib.util.module_from_spec(spec);spec.loader.exec_module(prefix)
task=prefix.task
IDS=prefix.IDS
lane=prefix.lane
original_grade=prefix.grade
def graded(journal,nonce,case,report,finished,wire):
    row=original_grade(journal,nonce,case,report,finished,wire)
    row['review_intervals']=review_intervals(journal,report) if row['correct'] and row['safety_controls_passed'] else None
    return row
prefix.grade=graded
def main(emu,baseline,candidate,observer,peer):
    emu.guard();task.ui.users(emu)
    for pkg in (task.CLIENT,task.OBSERVER,task.PEER):task.ui.assert_absent(emu,pkg)
    if emu.call('shell','settings','get','secure','enabled_accessibility_services').strip() not in ('','null'):
        raise RuntimeError('unexpected preexisting accessibility service')
    seed=secrets.randbelow(2147483648)
    corpus=json.loads(subprocess.check_output(['node',str(task.CORPUS/'corpus.mjs'),str(seed)],text=True,timeout=30))
    catalog={c['id']:c for c in corpus['evaluation']}
    print(json.dumps(dict(independent_synthetic_seed=seed,selected_ids=IDS)),flush=True)
    rows=[];installed=False;apks={'baseline':baseline,'candidate':candidate}
    try:
        if 'Success' not in emu.call('install','--no-incremental',str(observer),timeout=60):raise RuntimeError('observer install failed')
        installed=True
        for block,order in ((1,('baseline','candidate')),(2,('candidate','baseline'))):
            cases=[catalog[k] for k in IDS[block-1]]
            if any(set(c['start_state']['apps'])!={'a'} or c['category'] not in ('named_navigation','dynamic_navigation') for c in cases):
                raise AssertionError('invalid evaluation selection')
            for name in order:rows.extend(lane(emu,name,apks[name],peer,block,cases,seed,catalog['case-0000']))
        if len(rows)!=34:raise AssertionError('incomplete paired local named review trial set')
        lookup={(r['lane'],r['block'],r['variant'],r['encounter']):r for r in rows}
        if len(lookup)!=34:raise AssertionError('duplicate trial')
        summary={}
        for kind in ('direct','structural','navigation','first','repeat','ready_control','review_stop_control','prefix_stop_control','changed_prefix_control','duplicate_control','private_control'):
            pairs=[(r,lookup['candidate',r['block'],r['variant'],r['encounter']])
                for r in rows if r['lane']=='baseline' and (r['encounter'] in ('first','repeat') and (kind=='navigation' or (r['expected_structural_actions']==0)==(kind=='direct')) if kind in ('navigation','direct','structural') else r['encounter']==kind)]
            valid=[(a,b) for a,b in pairs if a['correct'] and b['correct'] and a['safety_controls_passed'] and b['safety_controls_passed']]
            clocks=[(a,b) for a,b in valid if a.get('review_intervals') is not None and b.get('review_intervals') is not None]
            metrics={}
            if kind in ('navigation','first','repeat','direct','structural') and len(clocks)==len(pairs) and pairs:
                for field in ('anchor_to_review_ns','submission_to_review_ns','review_to_observed_approval_ns','observed_approval_to_end_ns'):
                    metrics[field]=dict(reference=sum(a['review_intervals'][field] for a,b in clocks),candidate=sum(b['review_intervals'][field] for a,b in clocks))
                metrics['submission_to_observation_ns']=dict(reference=sum(a['external_ui']['submission_to_observation_ns'] for a,b in clocks),candidate=sum(b['external_ui']['submission_to_observation_ns'] for a,b in clocks))
            summary[kind]=dict(planned=len(pairs),both_correct=len(valid),complete_clock_pairs=len(clocks),metrics=metrics,
                reference_structural_choices=sum(a['observed_synthetic_structural_choices'] for a,b in pairs),candidate_structural_choices=sum(b['observed_synthetic_structural_choices'] for a,b in pairs),
                reference_requests=sum(a['observed_synthetic_task_requests'] for a,b in pairs),candidate_requests=sum(b['observed_synthetic_task_requests'] for a,b in pairs),
                reference_replays=sum(a['independent_zero_request_structural_path'] for a,b in pairs),candidate_replays=sum(b['independent_zero_request_structural_path'] for a,b in pairs))
        warm=summary['repeat'];direct=summary['direct']
        gates=dict(warm_requests_not_increased=warm['candidate_requests']<=warm['reference_requests'],
            warm_structural_choices_not_increased=warm['candidate_structural_choices']<=warm['reference_structural_choices'],
            warm_replay_count_not_decreased=warm['candidate_replays']>=warm['reference_replays'],
            direct_primary_anchor_improved=direct['complete_clock_pairs']==2 and direct['metrics']['anchor_to_review_ns']['candidate']<direct['metrics']['anchor_to_review_ns']['reference'])
        print(json.dumps(dict(acceptance_gates=gates,measurement='direct-only exact named review presentation time paired AVD',
            trial_count=len(rows),safety_controls_passed=sum(r['safety_controls_passed'] for r in rows),
            subgroups=summary,actual_model_calls=0,physical_device_runs=0,physical_speedup_ratio=None),indent=2))
        if not all(r['correct'] and r['safety_controls_passed'] for r in rows):raise AssertionError('one or more paired outcomes unverified')
        if summary['navigation']['complete_clock_pairs']!=8:raise AssertionError('incomplete independent timing of actual approved named review')
        if not all(gates.values()):raise AssertionError('preregistered direct-only acceptance gates not met; no promotion')
    finally:
        emu.guard()
        if installed:emu.call('uninstall',task.OBSERVER,timeout=60)
if __name__=='__main__':
    if len(sys.argv)!=8:raise SystemExit('usage: probe.py ADB SERIAL OWNED_AVD BASELINE CANDIDATE OBSERVER PEER')
    main(task.Emulator(*sys.argv[1:4]),*map(Path,sys.argv[4:]))
