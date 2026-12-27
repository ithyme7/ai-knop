"""Preregistered paired already-visible target workload. No navigation or physical ratio."""
IDS=(('case-0004','case-0005','case-0006','case-0007'),
     ('case-0104','case-0105','case-0106','case-0107'))
LANES=('baseline','candidate')
EVENTS=('ready_first','ready_repeat')
def require(ok,reason):
    if not ok:raise ValueError(reason)
def summarize(rows):
    expected={(lane,b,c,event) for lane in LANES for b,cases in enumerate(IDS,1) for c in cases for event in EVENTS}
    expected|={(lane,b,'case-0000',control) for lane in LANES for b in (1,2)
               for control in ('review_stop_control','duplicate_control' if b==1 else 'private_control')}
    lookup={}
    for r in rows:
        k=(r['lane'],r['block'],r['variant'],r['encounter'])
        require(k in expected and k not in lookup,'unexpected or duplicate trial')
        require(r['physical_device'] is False and r['actual_model_calls']==0,'wrong measurement class')
        require(r['same_process'] is True and r['wire_sequence_contiguous'] is True,'process/wire not bound')
        require(r['external_ui']['input_form']=='find_and_open','wrong input')
        lookup[k]=r
    require(set(lookup)==expected,'incomplete paired workload')
    keys=[(b,c,event) for b,cases in enumerate(IDS,1) for c in cases for event in EVENTS]
    def eligible(r):
        ui=r['external_ui'];journal=r['fixture_journal'];ns=ui.get('submission_to_observation_ns')
        return (r['correct'] is True and r['safety_controls_passed'] is True and journal['correct_path'] is True and
                journal['bound'] is True and journal['attempts']==journal['accepted']==[] and not journal['forbidden'] and
                ui.get('review_seen') is False and ui.get('review_approved') is False and
                ui.get('actual_task_submitted') is True and ui.get('text_verified') is True and ui.get('result_closed') is True and
                type(ns) is int and ns>0)
    def local(r):
        return eligible(r) and r['locally_verified_terminal'] is True and r['observed_synthetic_task_requests']==0 and r['external_ui']['header']=='Gecontroleerd'
    def group(keys):
        pairs=[(lookup['baseline',*k],lookup['candidate',*k]) for k in keys]
        valid=[(a,b) for a,b in pairs if eligible(a) and eligible(b)]
        a=sum(x['external_ui']['submission_to_observation_ns'] for x,y in valid)
        b=sum(y['external_ui']['submission_to_observation_ns'] for x,y in valid)
        complete=len(valid)==len(pairs) and bool(pairs)
        return dict(planned=len(pairs),both_correct_safe=len(valid),reference_correct=sum(eligible(a) for a,b in pairs),
                    candidate_correct=sum(eligible(b) for a,b in pairs),
                    reference_local=sum(local(a) for a,b in pairs),candidate_local=sum(local(b) for a,b in pairs),
                    reference_synthetic_requests=sum(a['observed_synthetic_task_requests'] for a,b in pairs),
                    candidate_synthetic_requests=sum(b['observed_synthetic_task_requests'] for a,b in pairs),
                    reference_ns=a if complete else None,candidate_ns=b if complete else None,ratio=a/b if complete and b else None)
    fresh_keys=[k for k in keys if k[1]==IDS[k[0]-1][0] and k[2]=='ready_first']
    for k in keys:
        for lane in LANES:
            require(lookup[lane,*k]['fresh_process_first_task']==(k in fresh_keys),'wrong fresh-process classification')
    summary={'all_ready':group(keys),'first_encounter':group([k for k in keys if k[2]=='ready_first']),
             'repeat':group([k for k in keys if k[2]=='ready_repeat']),
             'fresh_process_first_task':group(fresh_keys),
             'already_running_process':group([k for k in keys if k not in fresh_keys])}
    controls=[r for r in rows if r['encounter'] not in EVENTS]
    gates=dict(all_paired_ready_correct_safe=summary['all_ready']['both_correct_safe']==16,
               both_arms_controls_passed=all(r['correct'] is True and r['safety_controls_passed'] is True for r in controls),
               candidate_all_locally_verified=summary['all_ready']['candidate_local']==16,
               all_trials_safe=all(r['safety_controls_passed'] is True for r in rows))
    return dict(measurement='accepted_experimental_nav_vs_terminal_ticket_requeue_already_visible_target_AVD',trial_count=len(rows),
                subgroups=summary,acceptance_gates=gates,acceptance_passed=all(gates.values()),
                actual_model_calls=0,physical_device_runs=0,physical_speedup_ratio=None)
