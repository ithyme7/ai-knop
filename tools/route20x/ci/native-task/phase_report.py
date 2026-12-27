"""Summarize categorical native diagnostic timestamps, in milliseconds.
Intervals may be nested or overlap (catalogue work runs on a worker).
Never add all interval totals to estimate end-to-end time.
"""
INTERVALS={
    'catalog_queue':('catalog_enqueued','catalog_worker_enter'),
    'catalog_worker':('catalog_worker_enter','catalog_worker_exit'),
    'catalog_callback_queue':('catalog_worker_exit','catalog_callback'),
    'approval_grace':('grace_scheduled','grace_fired'),
    'agent_preview_delay':('agent_preview_scheduled','agent_preview_fired'),
    'pinned_root':('pinned_root_enter','pinned_root_exit'),
    'native_layout':('layout_enter','layout_exit'),
}
def phase_summary(row):
    trace=row['native_wire_audit']['proof_trace']
    native_ns=row['native_observation']['submission_to_observation_ns']
    if type(native_ns) is not int or native_ns<0:raise ValueError('bad native duration')
    if not isinstance(trace,list):raise ValueError('bad phase list')
    previous=-1;starts={k:[] for k in INTERVALS};out={k:[] for k in INTERVALS}
    catalog_starts={k:{} for k in INTERVALS if k.startswith('catalog_')}
    milestones={}
    for e in trace:
        t=e['after_submission_ns'];kind=e['kind']
        if type(t) is not int or t<0 or t<previous:raise ValueError('nonmonotonic trace')
        previous=t
        for label,(start,end) in INTERVALS.items():
            if label in catalog_starts:
                if kind not in (start,end):continue
                ticket=e.get('a')
                if type(ticket) is not int or ticket<=0:raise ValueError('bad catalogue ticket')
                pending=catalog_starts[label]
                if kind==start:
                    if ticket in pending:raise ValueError('duplicate catalogue phase')
                    pending[ticket]=t;continue
                if ticket not in pending:raise ValueError('catalogue phase end without start: '+label)
                at=pending.pop(ticket)
                if t<at:raise ValueError('negative catalogue interval')
                out[label].append(round((t-at)/1e6,6))
            elif kind==start:starts[label].append(t)
            elif kind==end:
                if not starts[label]:raise ValueError('phase end without start: '+label)
                # Same-thread nesting for layouts/root and FIFO for worker
                # dispatch. One catalogue worker and one foreground trial.
                at=starts[label].pop(-1 if label in ('pinned_root','native_layout') else 0)
                if t<at:raise ValueError('negative interval')
                out[label].append(round((t-at)/1e6,6))
        if kind in ('submit_read','composer_submit','schedule_enter','panel_begin','agent_start','agent_preview_fired','result_enter','confirm'):
            milestones.setdefault(kind,[]).append(round(t/1e6,6))
    result=milestones.get('result_enter',[])
    return dict(intervals_ms=out,unclosed_intervals={**{k:len(v) for k,v in starts.items() if v},
            **{k:len(v) for k,v in catalog_starts.items() if v}},
        milestones_ms=milestones,catalog_cache_hits=sum(e['kind']=='catalog_cache_hit' for e in trace),
        result_view_creation_ms=round(native_ns/1e6-result[-1],6) if result and result[-1]<=native_ns/1e6 else None,
        measured_native_duration_ms=round(native_ns/1e6,6),
        additive=False,actual_model_calls=0,physical_device=False)
