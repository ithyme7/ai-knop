#!/usr/bin/env python3
"""Independent re-accounting of observed external review and fixture delays.
This is not a physical minimum or a comparison to pinned production 10.6.
"""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
def read(name):return json.loads((HERE/'results'/name).read_text())
def union(intervals):
    merged=[]
    for lo,hi in sorted(intervals):
        if not merged or lo>merged[-1][1]:merged.append([lo,hi])
        else:merged[-1][1]=max(merged[-1][1],hi)
    return sum(hi-lo for lo,hi in merged)
def checked_interval(lo,hi,start,end):
    if type(lo) is not int or type(hi) is not int or not start<=lo<hi<=end:
        raise ValueError('invalid monotonic interval')
    return lo,hi
def trial(row,dynamic):
    if not row['correct'] or not row['safety_controls_passed'] or row['physical_device'] or row['actual_model_calls']:
        raise ValueError('not an independently valid synthetic positive')
    ui=row['external_ui'];start=ui['submission_clock_ns'];end=start+ui['submission_to_observation_ns']
    if dynamic:reviews=ui['structural_reviews']+ui['target_reviews']
    else:reviews=[dict(observed_clock_ns=ui['review_observed_clock_ns'],approval_clock_ns=ui['review_approval_clock_ns'],approved=ui['review_approved'])]
    if not reviews or not all(r['approved'] for r in reviews):raise ValueError('missing actual approval')
    review=[checked_interval(r['observed_clock_ns'],r['approval_clock_ns'],start,end) for r in reviews]
    app=[]
    if dynamic:
        events=row['native_timeline']
        for i,event in enumerate(events):
            if event['kind']=='loading':
                a=next(e for e in reversed(events[:i]) if e['kind']=='accepted')
                b=next(e for e in events[i+1:] if e['kind']=='render')
                app.append(checked_interval(a['elapsed_ns'],b['elapsed_ns'],start,end))
            if event['kind']=='replace':
                a=next(e for e in reversed(events[:i]) if e['kind']=='render' and e['page']==event['page'])
                app.append(checked_interval(a['elapsed_ns'],event['elapsed_ns'],start,end))
    return dict(total=end-start,reviews=len(review),approval=union(review),app_wait=union(app),combined=union(review+app))
def group(doc,dynamic):
    if doc['physical_device_runs'] or doc['actual_model_calls']:raise ValueError('not synthetic study')
    rows=[r for r in doc['trials'] if r['encounter'] in ('first','repeat')]
    paired={}
    for lane in ('baseline','candidate'):
        selected=[r for r in rows if r['lane']==lane]
        keys={(r['block'],r['variant'],r['encounter']) for r in selected}
        if len(selected)!=len(keys) or len(keys)!=8:raise ValueError('incomplete positives')
        totals=[trial(r,dynamic) for r in selected]
        paired[lane]=(keys,{k:sum(t[k] for t in totals) for k in totals[0]})
    if paired['baseline'][0]!=paired['candidate'][0]:raise ValueError('different cohorts')
    b,c=(paired[lane][1] for lane in ('baseline','candidate'))
    if c['combined']<=0:raise ValueError('missing candidate intervals')
    return dict(reference=b,candidate=c,reference_at_20x_ns=b['total']/20,
        reference_at_1000x_ns=b['total']/1000,
        conditional_ceiling_if_candidate_observed_intervals_unchanged=b['total']/c['combined'])
if __name__=='__main__':
    print(json.dumps(dict(measurement='observed AVD intervals only, not a physical lower bound',
        named=group(read('full-literal-named-recovery-first.json'),False),
        dynamic=group(read('full-literal-loading-recovery-first.json'),True),
        actual_model_calls=0,physical_device_runs=0),indent=2))
