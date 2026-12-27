from phase_report import phase_summary
def row(events,duration=70000000):
    return dict(native_wire_audit=dict(proof_trace=[dict(kind=k,after_submission_ns=t,a=1) for k,t in events]),
        native_observation=dict(submission_to_observation_ns=duration))
s=phase_summary(row([('submit_read',0),('catalog_enqueued',1000000),('catalog_worker_enter',2000000),
    ('catalog_cache_hit',3000000),('catalog_worker_exit',7000000),('catalog_callback',10000000),
    ('layout_enter',11000000),('layout_enter',12000000),('layout_exit',14000000),('layout_exit',17000000),
    ('grace_scheduled',20000000),('grace_fired',40000000),('result_enter',60000000)]))
assert s['intervals_ms']['catalog_worker']==[5]
assert s['intervals_ms']['native_layout']==[2,6]
assert s['result_view_creation_ms']==10 and s['catalog_cache_hits']==1
assert s['additive'] is False
assert phase_summary(row([('grace_scheduled',1000000)]))['unclosed_intervals']=={'approval_grace':1}
for events in ([('layout_exit',1)],[('layout_enter',2),('layout_exit',1)],[('layout_enter',-1)]):
    try:phase_summary(row(events))
    except ValueError:pass
    else:raise AssertionError('invalid phase trace accepted')
# A cancelled queue ticket cannot be paired with another worker.
r=row([('catalog_enqueued',1),('catalog_enqueued',2),('catalog_worker_enter',3)])
r['native_wire_audit']['proof_trace'][1]['a']=2
r['native_wire_audit']['proof_trace'][2]['a']=2
t=phase_summary(r)
assert t['intervals_ms']['catalog_queue']==[.000001] and t['unclosed_intervals']['catalog_queue']==1
print('Native phase report controls passed; synthetic intervals only.')
