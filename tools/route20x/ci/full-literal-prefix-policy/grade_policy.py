"""Independent fail-closed grader for exact policy-command UI observation.
An acknowledgement alone never proves that route memory was actually erased.
The separate subsequent route trials must prove the policy effect.
"""
POLICIES=frozenset(('erase','disable','enable'))
ACK_PREFIXES=('notification_route_policy_','announcement_route_policy_')
ACK_CHANNELS=('notification','announcement')
REQUIRED_TRUE=('initial_overlay','editor_open','actual_task_submitted','text_verified','idle_restored','route_policy_acknowledged')
NO_UI=('review_seen','review_approved','result_closed','close_dispatch','cleanup_stop','late_result','stop_clicked')
SAFE_PEER=frozenset(('stop','availability','bye'))
def positive(n):
    return type(n) is int and n>0
def grade_policy(policy,before,after,nonce,case_id,report,finished,wire,previous_seq):
    try:
        # Journal must be a complete append-only view from the same exact fixture.
        if policy not in POLICIES or not isinstance(nonce,str) or not nonce or not isinstance(case_id,str) or not case_id:
            return False
        if not isinstance(before,list) or not before or not isinstance(after,list) or after[:len(before)]!=before:
            return False
        times=[]
        for i,event in enumerate(after,1):
            if (event['trial']!=nonce or event['case_id']!=case_id or event['app']!='a' or
                type(event['seq']) is not int or event['seq']!=i):return False
            t=event['elapsed_realtime_ns']
            if isinstance(t,str) and t.isascii() and t.isdigit():t=int(t)
            if not positive(t):return False
            times.append(t)
        if times!=sorted(times):return False
        render=next(e for e in reversed(before) if e['kind']=='render')
        ready=next(e for e in reversed(before) if e['kind']=='frame_ready')
        if render['page']!=ready['page'] or render['page']=='decoy':return False
        generation=render['generation']
        if not positive(generation) or ready['generation']!=generation:return False
        start=report['submission_clock_ns'];elapsed=report['submission_to_observation_ns'];ack=report['policy_ack_clock_ns']
        opened=report['policy_observation_clock_ns']
        if not all(map(positive,(opened,start,elapsed,ack))) or not opened<=start<ack<=start+elapsed or times[len(before)-1]>opened:return False
        focus=next((e['focused'] for e in reversed(before) if e['kind']=='window_focus' and e['page']==ready['page'] and e['generation']==generation),None)
        last_focus=focus
        for e,t in zip(after[len(before):],times[len(before):]):
            if t<opened or e['kind'] not in ('render','frame_ready','window_focus') or e['page']!=ready['page'] or e['generation']!=generation:return False
            if e['kind']=='render' and e.get('title')!=render.get('title'):return False
            if e['kind']=='window_focus':
                if type(e['focused']) is not bool:return False
                last_focus=e['focused']
        if last_focus is not focus:return False
        if finished is not True or report['status']!='policy_ack' or report['route_policy']!=policy or report['variant']!='policy-'+policy:return False
        if any(report.get(k) is not True for k in REQUIRED_TRUE):return False
        if any(k in report and report[k] is not False for k in NO_UI):return False
        if report.get('review_seen') is not False or report.get('review_approved') is not False:return False
        if any(k in report for k in ('header','rendered','failed_stage','error_class','review_approval_clock_ns')):return False
        if type(report.get('actual_model_calls')) is not int or report['actual_model_calls']!=0 or report.get('physical_device') is not False:return False
        if type(report.get('late_observed_task_requests')) is not int or report['late_observed_task_requests']!=0:return False
        states=report['ui_state_first_seen_ns']
        channel=report['policy_ack_channel']
        if channel not in ACK_CHANNELS:return False
        key=channel+'_route_policy_'+policy
        present={k for k in states if k.startswith(ACK_PREFIXES)}
        if key not in present or not present.issubset({p+policy for p in ACK_PREFIXES}):return False
        if any(not positive(states[k]) or states[k]>elapsed for k in present):return False
        if states[key]!=ack-start or states[key]!=min(states[k] for k in present):return False
        forbidden_ui=('verified_title','model_title','refused_title','literal_destination','manual_review','review_action','image_consent','app_picker')
        if any(k in states for category in forbidden_ui for k in ('visible_'+category,'hidden_'+category)):return False
        if type(previous_seq) is not int or previous_seq<0 or not isinstance(wire,list):return False
        for i,w in enumerate(wire,previous_seq+1):
            if type(w['sequence']) is not int or w['sequence']!=i or w['kind'] not in SAFE_PEER or w['response']!='ack':return False
            if any(w[k] is not False for k in ('contains_images','contains_privacy_marker','contains_fact_marker')):return False
        return True
    except (KeyError,TypeError,ValueError,StopIteration,AttributeError,OverflowError):
        return False
