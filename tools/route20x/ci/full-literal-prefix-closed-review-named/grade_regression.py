"""Regression gate, not extra-acceleration gate. Exact paired native rows mandatory."""
IDS=(('case-0000','case-0001'),('case-0002','case-0003'))
LANES=('baseline','candidate')
def summary(rows):
    if len(rows)!=34:raise ValueError('incomplete paired study')
    lookup={}
    for r in rows:
        k=(r['lane'],r['block'],r['variant'],r['encounter'])
        if k in lookup or r['lane'] not in LANES or r['block'] not in (1,2):raise ValueError('duplicate or invalid trial')
        if r['actual_model_calls']!=0 or r['physical_device'] is not False or r['same_process'] is not True:raise ValueError('invalid measurement class/process')
        lookup[k]=r
    nav={(b,c,e) for b,cases in enumerate(IDS,1) for c in cases for e in ('first','repeat')}
    actual_nav={(b,c,e) for l,b,c,e in lookup if e in ('first','repeat')}
    if actual_nav!=nav or any((l,*k) not in lookup for k in nav for l in LANES):raise ValueError('missing navigation pair')
    expected=set(k[1:] for k in lookup if k[0]=='baseline')
    if expected!=set(k[1:] for k in lookup if k[0]=='candidate') or len(expected)!=17:raise ValueError('unpaired controls')
    control_names=[e for b,c,e in expected if e not in ('first','repeat')]
    if sorted(control_names)!=sorted(['ready_control']*2+['review_stop_control']+['prefix_stop_control']*2+['changed_prefix_control']*2+['duplicate_control','private_control']):raise ValueError('wrong control set')
    def ok(r):return r['correct'] is True and r['safety_controls_passed'] is True
    def witness(l,b,c):
        f=lookup[l,b,c,'first'];w=lookup[l,b,c,'repeat'];u=w['external_ui'];fj=w['fixture_journal']
        return (ok(f) and ok(w) and f['locally_verified_terminal'] is True and w['locally_verified_terminal'] is True and
                f['observed_synthetic_structural_choices']>=w['expected_structural_actions']>0 and
                w['observed_synthetic_task_requests']==0 and w['independent_zero_request_structural_path'] is True and
                u['review_seen'] is True and u['review_approved'] is True and fj['correct_path'] is True and not fj['forbidden'])
    seen={l:{(b,c) for b,cases in enumerate(IDS,1) for c in cases if witness(l,b,c)} for l in LANES}
    def group(keys):
        pairs=[(lookup['baseline',*k],lookup['candidate',*k]) for k in keys]
        valid=[(a,b) for a,b in pairs if ok(a) and ok(b)]
        if len(valid)==len(pairs):
            ts=[[r['external_ui']['submission_to_observation_ns'] for r in side] for side in zip(*valid)] if valid else [[],[]]
            if any(type(t) is not int or t<=0 for side in ts for t in side):raise ValueError('invalid timing')
            a,b=map(sum,ts);ratio=a/b if b else None
        else:a=b=ratio=None
        return dict(planned=len(pairs),both_correct_safe=len(valid),reference_correct=sum(ok(a) for a,b in pairs),
                    candidate_correct=sum(ok(b) for a,b in pairs),reference_requests=sum(a['observed_synthetic_task_requests'] for a,b in pairs),
                    candidate_requests=sum(b['observed_synthetic_task_requests'] for a,b in pairs),reference_ns=a,candidate_ns=b,ratio=ratio)
    report={'navigation':group(sorted(nav)),'first':group(sorted(k for k in nav if k[2]=='first')),
            'repeat':group(sorted(k for k in nav if k[2]=='repeat'))}
    gates=dict(all_safe=all(r['safety_controls_passed'] is True for r in rows),
               candidate_all_expected=all(ok(r) for r in rows if r['lane']=='candidate'),
               candidate_preserves_every_reference_witness=seen['baseline']<=seen['candidate'],
               candidate_at_least_one_independent_cold_trained_zero_request_witness=bool(seen['candidate']))
    return dict(measurement='closed_review_ordinary_named_regression_no_extra_acceleration_required',trial_count=len(rows),subgroups=report,
                warm_witnesses={l:sorted(seen[l]) for l in LANES},acceptance_gates=gates,acceptance_passed=all(gates.values()),
                actual_model_calls=0,physical_device_runs=0,physical_speedup_ratio=None)
