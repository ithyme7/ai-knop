"""Closed paired comparison; no inference from missing, unsafe or wrong tasks."""
from canonical_form import planned
IDS=(('case-0000','case-0001'),('case-0002','case-0003'))
def expected():
    keys={}
    for b,cases in enumerate(IDS,1):
        for c in cases:
            for e in ('first','repeat'):keys[b,c,e]=True
        for c,e in ((cases[1] if b==1 else cases[0],'prefix_stop_control'),
                    (cases[1] if b==1 else cases[0],'changed_prefix_control'),(cases[0],'ready_control'),
                    ('case-0000','duplicate_control' if b==1 else 'private_control')):
            keys[b,c,e]=False
        if b==1:keys[b,cases[0],'review_stop_control']=False
    return keys
def summarize(rows):
    plan=expected();lookup={}
    for r in rows:
        k=(r['block'],r['variant'],r['encounter']);lane=r['lane']
        if lane not in ('baseline','candidate') or k not in plan or (lane,*k) in lookup:raise ValueError('unexpected or duplicate trial')
        form=planned(k[1],k[2]) if plan[k] else 'original'
        if r.get('external_ui',{}).get('wording_form')!=form:raise ValueError('wrong observed wording form')
        if type(r.get('correct')) is not bool or type(r.get('safety_controls_passed')) is not bool or r.get('same_process') is not True:raise ValueError('invalid trial evidence')
        if r.get('fresh_process_first_task') is not (k[1]==IDS[k[0]-1][0] and k[2]=='first'):raise ValueError('invalid task temperature')
        for field in ('observed_synthetic_task_requests','observed_synthetic_structural_choices','observed_synthetic_named_choices','expected_structural_actions'):
            if type(r.get(field)) is not int or r[field]<0:raise ValueError('invalid independent count: '+field)
        if type(r.get('independent_zero_request_structural_path')) is not bool:raise ValueError('invalid replay evidence')
        lookup[lane,*k]=r
    if len(lookup)!=2*len(plan):raise ValueError('incomplete paired study')
    pairs=[(lookup['baseline',*k],lookup['candidate',*k]) for k in plan]
    def safe_correct(r):return r['correct'] and r['safety_controls_passed']
    def metrics(pairs,positive):
        valid=[(a,b) for a,b in pairs if safe_correct(a) and safe_correct(b)]
        result=dict(planned=len(pairs),both_correct_safe=len(valid),reference_correct=sum(a['correct'] for a,b in pairs),candidate_correct=sum(b['correct'] for a,b in pairs),
                    reference_safe=sum(a['safety_controls_passed'] for a,b in pairs),candidate_safe=sum(b['safety_controls_passed'] for a,b in pairs),ratio=None)
        for field,short in (('observed_synthetic_task_requests','requests'),('observed_synthetic_structural_choices','structural_choices'),('observed_synthetic_named_choices','named_choices'),('independent_zero_request_structural_path','replays')):
            result['reference_'+short]=sum(a[field] for a,b in pairs);result['candidate_'+short]=sum(b[field] for a,b in pairs)
        if positive and len(valid)==len(pairs) and pairs:
            durations=[(a['external_ui']['submission_to_observation_ns'],b['external_ui']['submission_to_observation_ns']) for a,b in valid]
            if not all(type(t) is int and t>0 for pair in durations for t in pair):raise ValueError('invalid navigation clock')
            x=sum(a for a,b in durations);y=sum(b for a,b in durations)
            result.update(reference_ns=x,candidate_ns=y,ratio=x/y)
        return result
    nav=[(a,b) for a,b in pairs if a['encounter'] in ('first','repeat')]
    if any(a['expected_structural_actions']!=b['expected_structural_actions'] for a,b in nav):raise ValueError('structural path mismatch')
    warm=[(a,b) for a,b in nav if a['encounter']=='repeat' and a['expected_structural_actions']>0]
    if len(warm)!=3:raise ValueError('unexpected warm structural population')
    summary={'navigation':metrics(nav,True),'warm_structural':metrics(warm,True),'controls':metrics([(a,b) for a,b in pairs if a['encounter'] not in ('first','repeat')],False)}
    for encounter in ('first','repeat'):summary[encounter]=metrics([(a,b) for a,b in nav if a['encounter']==encounter],True)
    for k in ('direct','structural'):summary[k]=metrics([(a,b) for a,b in nav if (a['expected_structural_actions']==0)==(k=='direct')],True)
    w=summary['warm_structural'];n=summary['navigation']
    witnesses=[]
    for a,b in warm:
        cold=lookup['candidate',b['block'],b['variant'],'first']
        if safe_correct(cold) and safe_correct(a) and safe_correct(b) and cold.get('locally_verified_terminal') is True and b.get('locally_verified_terminal') is True and b['external_ui'].get('review_approved') is True and b['independent_zero_request_structural_path'] and b['observed_synthetic_task_requests']==0 and cold['observed_synthetic_structural_choices']>=b['expected_structural_actions']>0 and a['observed_synthetic_structural_choices']>0:
            witnesses.append(dict(block=b['block'],case=b['variant'],steps=b['expected_structural_actions'],first_form=cold['external_ui']['wording_form'],repeat_form=b['external_ui']['wording_form']))
    gates=dict(all_expected_and_safe=all(safe_correct(r) for r in rows),
               warm_requests_reduced=w['candidate_requests']<w['reference_requests'],
               warm_structural_not_increased=w['candidate_structural_choices']<=w['reference_structural_choices'],
               warm_named_not_increased=w['candidate_named_choices']<=w['reference_named_choices'],
               warm_replay_not_decreased=w['candidate_replays']>=w['reference_replays'],
               independent_cross_form_witness=bool(witnesses),
               warm_structural_faster=w['ratio'] is not None and w['ratio']>1,
               all_navigation_faster=n['ratio'] is not None and n['ratio']>1)
    return dict(cross_form_witnesses=witnesses,subgroups=summary,acceptance_gates=gates,acceptance_passed=all(gates.values()),trial_count=len(rows),actual_model_calls=0,physical_device_runs=0,physical_speedup_ratio=None)
