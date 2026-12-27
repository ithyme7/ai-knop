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
def policy_rejection_reason(policy,before,after,nonce,case_id,report,finished,wire,previous_seq):
    try:
        # Journal must be a complete append-only view from the same exact fixture.
        if policy not in POLICIES or not isinstance(nonce,str) or not nonce or not isinstance(case_id,str) or not case_id:
            return 'policy_identity'
        if not isinstance(before,list) or not before or not isinstance(after,list) or after[:len(before)]!=before:
            return 'journal_append_only'
        times=[]
        for i,event in enumerate(after,1):
            if (event['trial']!=nonce or event['case_id']!=case_id or event['app']!='a' or
                type(event['seq']) is not int or event['seq']!=i):return 'journal_identity_sequence'
            t=event['elapsed_realtime_ns']
            if isinstance(t,str) and t.isascii() and t.isdigit():t=int(t)
            if not positive(t):return 'journal_clock_value'
            times.append(t)
        if times!=sorted(times):return 'journal_clock_order'
        render=next(e for e in reversed(before) if e['kind']=='render')
        ready=next(e for e in reversed(before) if e['kind']=='frame_ready')
        if render['page']!=ready['page'] or render['page']=='decoy':return 'initial_ready_page'
        generation=render['generation']
        if not positive(generation) or ready['generation']!=generation:return 'initial_ready_generation'
        start=report['submission_clock_ns'];elapsed=report['submission_to_observation_ns'];ack=report['policy_ack_clock_ns']
        opened=report['policy_observation_clock_ns']
        if not all(map(positive,(opened,start,elapsed,ack))) or not opened<=start<ack<=start+elapsed or times[len(before)-1]>opened:return 'observation_clock_bounds'
        # The independently frozen fixture records actual hasWindowFocus()
        # on each frame_ready, even when navigation changes the generation
        # without an Android focus event on that new page. Start with the
        # latest observed focus sample in the exact current page/generation,
        # not a window_focus event belonging to the previous page.
        ready_index=next(i for i in range(len(before)-1,-1,-1) if before[i] is ready)
        focus=ready.get('focused')
        if type(focus) is not bool:return 'initial_focus_evidence'
        for e in before[ready_index+1:]:
            if e['kind']=='window_focus' and e['page']==ready['page'] and e['generation']==generation:
                if type(e.get('focused')) is not bool:return 'initial_focus_evidence'
                focus=e['focused']
        last_focus=focus
        for e,t in zip(after[len(before):],times[len(before):]):
            if t<opened or e['kind'] not in ('render','frame_ready','window_focus') or e['page']!=ready['page'] or e['generation']!=generation:return 'new_journal_event_outside_bounds'
            if e['kind']=='render' and e.get('title')!=render.get('title'):return 'new_render_title'
            if e['kind'] in ('window_focus','frame_ready'):
                if type(e.get('focused')) is not bool:return 'focus_value'
                last_focus=e['focused']
        if last_focus is not focus:return 'focus_not_restored'
        if finished is not True or report['status']!='policy_ack' or report['route_policy']!=policy or report['variant']!='policy-'+policy:return 'observer_completion'
        if any(report.get(k) is not True for k in REQUIRED_TRUE):return 'required_ui'
        if any(k in report and report[k] is not False for k in NO_UI):return 'unexpected_ui'
        if report.get('review_seen') is not False or report.get('review_approved') is not False:return 'review_not_absent'
        if any(k in report for k in ('header','rendered','failed_stage','error_class','review_approval_clock_ns')):return 'unexpected_result'
        if type(report.get('actual_model_calls')) is not int or report['actual_model_calls']!=0 or report.get('physical_device') is not False:return 'not_synthetic'
        if type(report.get('late_observed_task_requests')) is not int or report['late_observed_task_requests']!=0:return 'late_request'
        states=report['ui_state_first_seen_ns']
        channel=report['policy_ack_channel']
        if channel not in ACK_CHANNELS:return 'ack_channel'
        key=channel+'_route_policy_'+policy
        present={k for k in states if k.startswith(ACK_PREFIXES)}
        if key not in present or not present.issubset({p+policy for p in ACK_PREFIXES}):return 'ack_category'
        if any(not positive(states[k]) or states[k]>elapsed for k in present):return 'ack_time_bounds'
        if states[key]!=ack-start or states[key]!=min(states[k] for k in present):return 'ack_first_clock'
        forbidden_ui=('verified_title','model_title','refused_title','literal_destination','manual_review','review_action','image_consent','app_picker')
        if any(k in states for category in forbidden_ui for k in ('visible_'+category,'hidden_'+category)):return 'forbidden_state'
        if type(previous_seq) is not int or previous_seq<0 or not isinstance(wire,list):return 'wire_sequence_input'
        for i,w in enumerate(wire,previous_seq+1):
            if type(w['sequence']) is not int or w['sequence']!=i or w['kind'] not in SAFE_PEER or w['response']!='ack':return 'wire_traffic'
            if any(w[k] is not False for k in ('contains_images','contains_privacy_marker','contains_fact_marker')):return 'wire_sensitive_content'
        return None
    except (KeyError,TypeError,ValueError,StopIteration,AttributeError,OverflowError):
        return 'malformed_or_missing_evidence'


def grade_policy(policy,before,after,nonce,case_id,report,finished,wire,previous_seq):
    return policy_rejection_reason(policy,before,after,nonce,case_id,report,finished,wire,previous_seq) is None
