"""Repeated ready-state paired trial assessment. Distinguish correct terminal from local proof."""
IDS=(('case-0000','case-0001'),('case-0002','case-0003'))
def expected():
    plan={}
    for b,cases in enumerate(IDS,1):
        schedule=[(k,e) for k in cases for e in ('first','repeat')]
        prefix=cases[1] if b==1 else cases[0]
        schedule.extend([(prefix,'prefix_stop_control'),(prefix,'changed_prefix_control')])
        schedule.extend([(cases[0],'ready_control')]*8)
        if b==1:schedule.append((cases[0],'review_stop_control'))
        schedule.append(('case-0000','duplicate_control' if b==1 else 'private_control'))
        for i,k in enumerate(schedule):plan[b,i]=k
    return plan
def summarize(rows):
    plan=expected();lookup={}
    for r in rows:
        k=(r['block'],r['trial_index']);lane=r['lane']
        if lane not in ('baseline','candidate') or k not in plan or (lane,*k) in lookup or plan[k]!=(r['variant'],r['encounter']):
            raise ValueError('unexpected or duplicate trial')
        if any(type(r.get(x)) is not bool for x in ('correct','independent_terminal_correct','safety_controls_passed')) or r.get('same_process') is not True:
            raise ValueError('invalid independent outcome')
        if r.get('fresh_process_first_task') is not (k[1]==0):raise ValueError('invalid task temperature')
        for field in ('observed_synthetic_task_requests','observed_synthetic_named_choices','observed_synthetic_structural_choices'):
            if type(r.get(field)) is not int or r[field]<0:raise ValueError('invalid request count')
        if r['correct'] and not r['independent_terminal_correct']:raise ValueError('local claim without actual correct result')
        if r['encounter']=='ready_control' and r['correct'] and (r['observed_synthetic_task_requests']!=0 or not r.get('locally_verified_terminal') or r['external_ui'].get('review_seen') is True):
            raise ValueError('ready mechanism not established')
        lookup[lane,*k]=r
    if len(lookup)!=2*len(plan):raise ValueError('incomplete paired study')
    pairs=[(lookup['baseline',*k],lookup['candidate',*k]) for k in plan]
    def safe_correct(r):return r['independent_terminal_correct'] and r['safety_controls_passed']
    def metrics(pairs,positive):
        valid=[(a,b) for a,b in pairs if safe_correct(a) and safe_correct(b)]
        result=dict(planned=len(pairs),both_independent_correct_safe=len(valid),reference_expected=sum(a['correct'] for a,b in pairs),candidate_expected=sum(b['correct'] for a,b in pairs),
                    reference_safe=sum(a['safety_controls_passed'] for a,b in pairs),candidate_safe=sum(b['safety_controls_passed'] for a,b in pairs),
                    reference_requests=sum(a['observed_synthetic_task_requests'] for a,b in pairs),candidate_requests=sum(b['observed_synthetic_task_requests'] for a,b in pairs),ratio=None)
        if positive and len(valid)==len(pairs) and pairs:
            durations=[(a['external_ui']['submission_to_observation_ns'],b['external_ui']['submission_to_observation_ns']) for a,b in valid]
            if not all(type(t) is int and t>0 for pair in durations for t in pair):raise ValueError('invalid native observation clock')
            x=sum(a for a,b in durations);y=sum(b for a,b in durations)
            result.update(reference_ns=x,candidate_ns=y,ratio=x/y)
        return result
    ready=[(a,b) for a,b in pairs if a['encounter']=='ready_control']
    nav=[(a,b) for a,b in pairs if a['encounter'] in ('first','repeat')]
    summary={'ready':metrics(ready,True),'navigation':metrics(nav,True),'other_controls':metrics([(a,b) for a,b in pairs if a['encounter'] not in ('first','repeat','ready_control')],False)}
    for encounter in ('first','repeat'):summary[encounter]=metrics([(a,b) for a,b in nav if a['encounter']==encounter],True)
    w=summary['ready']
    gates=dict(all_independent_correct_safe=all(safe_correct(r) for r in rows),
               all_nonready_expected=all(r['correct'] for r in rows if r['encounter']!='ready_control'),
               ready_local_successes_increased=w['candidate_expected']>w['reference_expected'],
               ready_requests_reduced=w['candidate_requests']<w['reference_requests'],
               ready_tasks_faster=w['ratio'] is not None and w['ratio']>1)
    return dict(subgroups=summary,acceptance_gates=gates,acceptance_passed=all(gates.values()),trial_count=len(rows),actual_model_calls=0,physical_device_runs=0,physical_speedup_ratio=None)
