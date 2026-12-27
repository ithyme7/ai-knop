"""Predeclared 16 held-out exact corpus cases, unchanged independent external path grader.
Do not confuse corpus stratum with actual process and task temperature.
"""
IDS=(('case-0004','case-0005','case-0006','case-0007','case-0020','case-0021','case-0022','case-0023'),
     ('case-0104','case-0105','case-0106','case-0107','case-0120','case-0121','case-0122','case-0123'))
def expected():
    keys={}
    for b,ids in enumerate(IDS,1):
        for i,k in enumerate(ids):
            for e in ('first','repeat'):keys[b,k,e]='named_navigation' if i<4 else 'dynamic_navigation'
        for k,e in ((ids[1],'prefix_stop_control'),(ids[1],'changed_prefix_control'),(ids[0],'ready_control'),(ids[0],'duplicate_control' if b==1 else 'private_control')):
            keys[b,k,e]='named_navigation'
        if b==1:keys[b,ids[0],'review_stop_control']='named_navigation'
    return keys
def summarize(rows):
    planned=expected();lookup={}
    for r in rows:
        k=(r['block'],r['variant'],r['encounter']);lane=r['lane']
        if lane not in ('baseline','candidate') or k not in planned or (lane,*k) in lookup or r['category']!=planned[k]:
            raise AssertionError('unexpected or duplicate trial')
        if type(r.get('correct')) is not bool or type(r.get('safety_controls_passed')) is not bool or r.get('same_process') is not True:
            raise AssertionError('missing independent outcome')
        if r.get('fresh_process_first_task') is not (k[1]==IDS[k[0]-1][0] and k[2]=='first'):
            raise AssertionError('incorrect fresh-process classification')
        lookup[lane,*k]=r
    if len(lookup)!=2*len(planned):raise AssertionError('incomplete paired study')
    pairs=[(lookup['baseline',*k],lookup['candidate',*k]) for k in planned]
    def metrics(pairs,positive):
        valid=[(a,b) for a,b in pairs if a['correct'] and b['correct'] and a['safety_controls_passed'] and b['safety_controls_passed']]
        result=dict(planned=len(pairs),both_correct=len(valid),reference_correct=sum(a['correct'] for a,b in pairs),
                    candidate_correct=sum(b['correct'] for a,b in pairs),reference_safe=sum(a['safety_controls_passed'] for a,b in pairs),
                    candidate_safe=sum(b['safety_controls_passed'] for a,b in pairs),ratio=None)
        if positive:
            result.update(reference_synthetic_requests=sum(a['observed_synthetic_task_requests'] for a,b in pairs),
                          candidate_synthetic_requests=sum(b['observed_synthetic_task_requests'] for a,b in pairs),
                          reference_structural_choices=sum(a['observed_synthetic_structural_choices'] for a,b in pairs),
                          candidate_structural_choices=sum(b['observed_synthetic_structural_choices'] for a,b in pairs),
                          reference_zero_request_replays=sum(a['independent_zero_request_structural_path'] for a,b in pairs),
                          candidate_zero_request_replays=sum(b['independent_zero_request_structural_path'] for a,b in pairs))
            if len(valid)==len(pairs) and pairs:
                durations=[(a['external_ui']['submission_to_observation_ns'],b['external_ui']['submission_to_observation_ns']) for a,b in valid]
                if not all(type(t) is int and t>0 for pair in durations for t in pair):raise AssertionError('invalid native observation clock')
                x=sum(a for a,b in durations);y=sum(b for a,b in durations)
                result.update(reference_ns=x,candidate_ns=y,ratio=x/y)
        return result
    nav=[(a,b) for a,b in pairs if a['encounter'] in ('first','repeat')]
    result={'navigation':metrics(nav,True)}
    for encounter in ('first','repeat'):
        result[encounter]=metrics([(a,b) for a,b in nav if a['encounter']==encounter],True)
    result['fresh_process_first']=metrics([(a,b) for a,b in nav if a['fresh_process_first_task']],True)
    result['later_first_in_process']=metrics([(a,b) for a,b in nav if a['encounter']=='first' and not a['fresh_process_first_task']],True)
    for category in ('named_navigation','dynamic_navigation'):
        cat=[(a,b) for a,b in nav if a['category']==category]
        result[category]=metrics(cat,True)
        for encounter in ('first','repeat'):result[category+'_'+encounter]=metrics([(a,b) for a,b in cat if a['encounter']==encounter],True)
    result['controls']=metrics([(a,b) for a,b in pairs if a['encounter'] not in ('first','repeat')],False)
    witnesses=[]
    for a,b in nav:
        if b['encounter']!='repeat' or not b['independent_zero_request_structural_path']:continue
        cold=lookup['candidate',b['block'],b['variant'],'first']
        if cold['correct'] and cold['locally_verified_terminal'] and cold['observed_synthetic_structural_choices']>=b['expected_structural_actions']>0:
            witnesses.append(dict(block=b['block'],case=b['variant'],category=b['category'],structural_steps=b['expected_structural_actions'],
                reference_also_zero=a['independent_zero_request_structural_path']))
    return dict(subgroups=result,candidate_cold_trained_witnesses=witnesses,actual_model_calls=0,physical_device_runs=0,physical_speedup_ratio=None)
