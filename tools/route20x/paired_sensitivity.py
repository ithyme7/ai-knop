#!/usr/bin/env python3
"""Read only archived, independently observed experimental AVD pairs.
No new model or device execution. No physical or causal speedup claim.
"""
import json,re,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent
STUDIES={
 'named-recovery':('full-literal-named-recovery-first.json',52109469857,'9c27164934c2d316740f718230c1d3d17d71432996750dc778cfbf8667f84b16','431c2bd3359533ac03ed78400a11e3b3e20715e84c41ece6b79ad7fc4df0bb5b'),
 'dynamic-recovery':('full-literal-loading-recovery-first.json',52107947558,'87c470f8060c5e661049a767163a1c93d73a373d2aab00b6016c0a818f0b2efe','e7492e810f9c692ceb506577462adafbfb0d0a5f1ba8664660f5649ed124b48d'),
 'prefix-unicode':('full-literal-prefix-unicode-first.json',52115785546,'431c2bd3359533ac03ed78400a11e3b3e20715e84c41ece6b79ad7fc4df0bb5b','07078695724d843a3756e5a3ae1a181cb6a2661c931e32d53ffb9887b4281154'),
 'prefix-first':('full-literal-prefix-first.json',52112027722,'431c2bd3359533ac03ed78400a11e3b3e20715e84c41ece6b79ad7fc4df0bb5b','7f3d55cfa23602a1ab28832dd94dff2c09167bc0bf40ecb7093f3e183e0719d7'),
}
PIN='d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3'
def nonnegative(v):return type(v) is int and v>=0
def positive(v):return type(v) is int and v>0
def bind(doc,run,ref,candidate):
    if (doc['workflow_run']!=run or not nonnegative(doc['actual_model_calls']) or doc['actual_model_calls']!=0 or
        not nonnegative(doc['physical_device_runs']) or doc['physical_device_runs']!=0):raise ValueError('not the bound synthetic study')
    b=doc['builds'][-1]
    if b.get('pinned_source')!=PIN or b['physical_device_runs']!=0 or b['actual_model_calls']!=0:raise ValueError('wrong source or measurement')
    if b['arms']['baseline']['apk_sha256']!=ref or b['arms']['candidate']['apk_sha256']!=candidate:
        raise ValueError('wrong APK comparison')
    return b
def valid(row):
    ui=row['external_ui']
    if (row['correct'] is not True or row['safety_controls_passed'] is not True or
        row['physical_device'] is not False or type(row['actual_model_calls']) is not int or row['actual_model_calls']!=0 or
        row['wire_sequence_contiguous'] is not True or row['same_process'] is not True or
        ui['actual_task_submitted'] is not True or ui['text_verified'] is not True or ui['idle_restored'] is not True or
        ui['status']!='result' or ui['result_closed'] is not True or ui['close_dispatch'] is not True or
        ui['header'] not in ('Gecontroleerd','Volgens Codex') or ui.get('cleanup_stop') or
        not positive(ui['submission_clock_ns']) or not positive(ui['submission_to_observation_ns']) or
        not nonnegative(row['observed_synthetic_task_requests'])):raise ValueError('invalid positive; no ratio')
    return ui['submission_to_observation_ns']
def pairs(doc,phase):
    rows=[r for r in doc['trials'] if r['encounter']==phase]
    if len(rows)!=8:raise ValueError('planned first/repeat cohort incomplete')
    ix={}
    for r in rows:
        key=(r['lane'],r['block'],r['variant'])
        if r['lane'] not in ('baseline','candidate') or r['block'] not in (1,2) or not re.fullmatch(r'case-[0-9]{4}',r['variant']) or key in ix:
            raise ValueError('duplicate or invalid pair key')
        valid(r);ix[key]=r
    base={(b,v) for l,b,v in ix if l=='baseline'};cand={(b,v) for l,b,v in ix if l=='candidate'}
    if base!=cand or len(base)!=4 or {b for b,v in base}!={1,2} or any(sum(b==k for b,v in base)!=2 for k in (1,2)):
        raise ValueError('unmatched planned cases')
    out=[]
    for b,v in sorted(base):
        x,y=ix['baseline',b,v],ix['candidate',b,v]
        if x['category']!=y['category'] or type(x['fresh_process_first_task']) is not bool or x['fresh_process_first_task'] is not y['fresh_process_first_task']:
            raise ValueError('different task/process phase')
        if phase=='repeat' and x['fresh_process_first_task']:raise ValueError('not warm encounter')
        out.append((x,y))
    return out
def stats(rows):
    x=[valid(a) for a,b in rows];y=[valid(b) for a,b in rows]
    if not x or len(x)!=len(y):raise ValueError('no pairs')
    ratios=[a/b for a,b in zip(x,y)]
    loo=[(sum(x)-a)/(sum(y)-b) for a,b in zip(x,y)] if len(x)>1 else []
    return dict(pairs=len(x),reference_total_ns=sum(x),candidate_total_ns=sum(y),
        total_ratio=sum(x)/sum(y),median_paired_ratio=statistics.median(ratios),
        pair_ratio_range=[min(ratios),max(ratios)],candidate_faster_pairs=sum(a>b for a,b in zip(x,y)),
        leave_one_pair_out_ratio_range=[min(loo),max(loo)] if loo else None,
        reference_synthetic_requests=sum(a['observed_synthetic_task_requests'] for a,b in rows),
        candidate_synthetic_requests=sum(b['observed_synthetic_task_requests'] for a,b in rows),
        details=[dict(block=a['block'],variant=a['variant'],reference_ns=p,candidate_ns=q,ratio=p/q)
            for (a,b),p,q in zip(rows,x,y)])
def replay_attribution(first,repeat):
    cold={(a['block'],a['variant']):(a,b) for a,b in first}
    if set(cold)!={(a['block'],a['variant']) for a,b in repeat}:raise ValueError('cold/repeat cohort differs')
    witnessed=[]
    for control,warm in repeat:
        reference,train=cold[warm['block'],warm['variant']]
        steps=warm['expected_structural_actions']
        if not nonnegative(steps) or any(row['expected_structural_actions']!=steps for row in (reference,train,control)):
            raise ValueError('different structural path')
        if any(not nonnegative(r['observed_synthetic_structural_choices']) for r in (reference,train,control,warm)):
            raise ValueError('invalid structural counts')
        if (steps>0 and train['observed_synthetic_structural_choices']>=steps and train['locally_verified_terminal'] is True and
            control['observed_synthetic_structural_choices']>0 and warm['observed_synthetic_task_requests']==0 and
            warm['observed_synthetic_structural_choices']==0 and warm['locally_verified_terminal'] is True and
            warm['external_ui']['review_approved'] is True and warm['independent_zero_request_structural_path'] is True):
            witnessed.append(dict(block=warm['block'],variant=warm['variant'],steps=steps))
    return dict(independent_warm_replays=witnessed,
        first_structural_choices=[sum(a['observed_synthetic_structural_choices'] for a,b in first),sum(b['observed_synthetic_structural_choices'] for a,b in first)],
        repeat_structural_choices=[sum(a['observed_synthetic_structural_choices'] for a,b in repeat),sum(b['observed_synthetic_structural_choices'] for a,b in repeat)],
        learning_speed_attributable=False if not witnessed else None)
def analyze(doc,run,ref,cand,prefix=False):
    build=bind(doc,run,ref,cand)
    first,repeat=pairs(doc,'first'),pairs(doc,'repeat')
    fresh=[(a,b) for a,b in first if a['fresh_process_first_task']]
    other=[(a,b) for a,b in first if not a['fresh_process_first_task']]
    if len(fresh)!=2 or len(other)!=2:raise ValueError('not two counterbalanced process starts')
    ret=dict(run=run,reference_apk=ref,candidate_apk=cand,reference_kind='prior experimental APK, not pinned 10.6',
        first_encounter_process_fresh=stats(fresh),first_encounter_process_warm=stats(other),
        repeated_encounter_same_process=stats(repeat))
    if prefix:ret['replay_evidence']=replay_attribution(first,repeat)
    return ret
def main():
    report={}
    for name,(file,run,ref,cand) in STUDIES.items():
        doc=json.loads((HERE/'results'/file).read_text())
        report[name]=analyze(doc,run,ref,cand,name.startswith('prefix-'))
    print(json.dumps(dict(measurement='descriptive matched AVD timing sensitivity, no confidence interval or physical speedup',studies=report,
        actual_model_calls=0,physical_device_runs=0),indent=2))
if __name__=='__main__':main()
