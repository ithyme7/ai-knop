"""Fail-closed per-task diagnostic stage accounting; not a speed benchmark."""
import re
MILESTONES=('submit_enter','literal_selected','catalog_begin','catalog_ready','arm_begin','arm_ready','literal_begin','run_start','run_stop','result_card_begin','result_card_ready')
PREVIEWS=('start','prefix_preflight','named_dispatch','review_presentation','approved_dispatch','action_dispatch','point_display','fresh_preflight','relocation','result_preview')
CODES=set(MILESTONES)|{'nonpreview'}|{'preview_'+k for k in PREVIEWS}

def parse(lines,pid):
    if type(pid) is not int or pid<=0:raise ValueError('invalid own PID')
    out=[]
    for line in lines.splitlines():
        # adb logcat -v brief, only own PID and exact tag; never retain raw line.
        tagged=re.match(r'I/PreviewClockDiag\(\s*(\d+)\): ',line)
        if not tagged or int(tagged[1])!=pid:continue
        m=re.fullmatch(r'I/PreviewClockDiag\(\s*(\d+)\): PC (\d{1,20}) ([a-z_]{1,40})',line)
        if not m:raise ValueError('malformed own diagnostic line')
        ns=int(m[2]);code=m[3]
        if ns<=0 or code not in CODES:raise ValueError('invalid diagnostic category')
        out.append((ns,code))
        if len(out)>8192:raise ValueError('diagnostic limit')
    if any(a[0]>b[0] for a,b in zip(out,out[1:])):raise ValueError('nonmonotonic trace')
    return out

def bind(trace,row):
    if not all(row.get(k) is True for k in ('correct','safety_controls_passed','same_process')):return dict(status='not_independently_correct')
    ui=row.get('external_ui') or {};begin=ui.get('submission_clock_ns');elapsed=ui.get('submission_to_observation_ns')
    if type(begin) is not int or type(elapsed) is not int or begin<=0 or elapsed<=0:return dict(status='clock_missing')
    end=begin+elapsed
    selected=[(t,k) for t,k in trace if begin<=t<=end]
    if not selected or len(selected)>8192:return dict(status='missing_trace')
    if any(type(t) is not int or k not in CODES for t,k in selected) or any(a[0]>b[0] for a,b in zip(selected,selected[1:])):
        return dict(status='invalid_trace')
    milestones=[(t,k) for t,k in selected if k in MILESTONES]
    if tuple(k for t,k in milestones)!=MILESTONES:return dict(status='incomplete_or_ambiguous_milestones')
    clocks={k:t for t,k in milestones}
    start,stop=clocks['run_start'],clocks['run_stop']
    phase_events=[(t,k) for t,k in selected if k not in MILESTONES]
    if start>=stop or any(not start<=t<=stop for t,k in phase_events):return dict(status='phase_outside_run')
    times={k:0 for k in PREVIEWS};other=0;last=start;active='nonpreview'
    for t,k in phase_events+[(stop,'nonpreview')]:
        if active=='nonpreview':other+=t-last
        else:times[active[len('preview_'):]]+=t-last
        last,active=t,k
    if sum(times.values())+other!=stop-start:return dict(status='unbalanced_run')
    # Strictly observational bracket decomposition. Diagnostic logging may
    # perturb timestamps, and app phase boundaries differ from wire telemetry.
    stages={'observer_to_submit_ns':clocks['submit_enter']-begin,
        'submit_to_literal_ns':clocks['literal_selected']-clocks['submit_enter'],
        'literal_to_catalog_ns':clocks['catalog_begin']-clocks['literal_selected'],
        'catalog_ns':clocks['catalog_ready']-clocks['catalog_begin'],
        'catalog_to_arm_ns':clocks['arm_begin']-clocks['catalog_ready'],
        'arm_ns':clocks['arm_ready']-clocks['arm_begin'],
        'arm_to_literal_begin_ns':clocks['literal_begin']-clocks['arm_ready'],
        'literal_begin_to_run_ns':start-clocks['literal_begin'],
        'run_ns':stop-start,'run_to_card_ns':clocks['result_card_begin']-stop,
        'card_ns':clocks['result_card_ready']-clocks['result_card_begin'],
        'ready_to_observer_ns':end-clocks['result_card_ready']}
    if any(v<0 for v in stages.values()) or sum(stages.values())!=elapsed:return dict(status='unbalanced_bracket')
    return dict(status='bound',stages_ns=stages,preview_ns=times,nonpreview_ns=other,phase_markers=len(phase_events))
