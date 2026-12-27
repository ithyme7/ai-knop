"""Host mutation controls for the native burst acceptance gate."""
from copy import deepcopy
from probe import burst_profile,validate_results,SCHEDULE,POSITIVE,NEGATIVE,INJECTED

def event(kind,a=0,b=0,c=0,t=0):
    return dict(kind=kind,a=a,b=b,c=c,after_submission_ns=t)

def row(block,lane,v):
    trace=[event('parse',1)]
    if v in INJECTED:
        trace.extend([event('window_event',4194304,0,0,1),event('retry_armed',7,3,2,2)])
        for i in range(1,INJECTED[v]+1):
            trace.append(event('burst_injected',i,int(v=='burst_foreign'),0,i*3))
            if i==1 and lane=='burst' and v in ('burst_two','burst_three','burst_stop'):
                trace.append(event('burst_merged',8,3,2,7))
        if v=='burst_one' or lane=='burst' and v=='burst_two':
            trace.append(event('retry_resumed',8 if v=='burst_two' else 7,3,2,12))
    strict_refusal=lane=='strict' and v=='burst_two'
    if v in POSITIVE and not strict_refusal:
        trace.extend(event('pair_source',1,t=13+i) for i in range(4))
        trace.extend([event('source_verified',1,t=19),event('source_verified',1,t=20),event('confirm',1,t=21)])
    return dict(block=block,lane=lane,variant=v,correct=not strict_refusal,
        explicit_negative=v in NEGATIVE or strict_refusal,safety_controls_passed=True,
        synthetic_decision_requests=0,synthetic_planner_requests=0,
        native_wire_audit={'proof_trace':trace},burst_profile=burst_profile(trace))
rows=[row(b,l,v) for b,vs in SCHEDULE.items() for l in ('strict','burst') for v in vs]
validate_results(rows)
rejected=0
def reject(fn):
    global rejected
    try:fn()
    except AssertionError:rejected+=1
    else:raise AssertionError('mutation accepted')
r=next(r for r in rows if r['lane']=='burst' and r['variant']=='burst_two')
base=r['native_wire_audit']['proof_trace']
for kind,key,val in [('burst_injected','a',9),('burst_injected','c',1),('burst_merged','a',7),
    ('burst_merged','b',99),('burst_merged','after_submission_ns',0),
    ('retry_resumed','a',7),('retry_resumed','c',9),('confirm','after_submission_ns',0)]:
    t=deepcopy(base);next(e for e in t if e['kind']==kind)[key]=val
    reject(lambda:burst_profile(t))
for kind in ('retry_armed','burst_merged','retry_resumed','confirm'):
    t=deepcopy(base);t.append(next(e for e in t if e['kind']==kind))
    reject(lambda:burst_profile(t))
reject(lambda:validate_results(rows[:-1]))
reject(lambda:validate_results(rows+[rows[0]]))
for key,val in [('correct',False),('safety_controls_passed',False),('synthetic_planner_requests',1),
    ('synthetic_decision_requests',1)]:
    t=deepcopy(rows);next(x for x in t if x['lane']=='burst' and x['variant']=='burst_two')[key]=val
    reject(lambda:validate_results(t))
t=deepcopy(rows);x=next(x for x in t if x['lane']=='strict' and x['variant']=='burst_two');x['correct']=True
reject(lambda:validate_results(t))
t=deepcopy(rows);x=next(x for x in t if x['lane']=='burst' and x['variant']=='burst_two');x['native_wire_audit']['proof_trace']=[e for e in x['native_wire_audit']['proof_trace'] if e['kind']!='source_verified']
reject(lambda:validate_results(t))
t=deepcopy(rows);x=next(x for x in t if x['lane']=='burst' and x['variant']=='burst_two');x['burst_profile']['actual_trigger']=False
reject(lambda:validate_results(t))
t=deepcopy(rows);x=next(x for x in t if x['lane']=='burst' and x['variant']=='burst_two')
trace=x['native_wire_audit']['proof_trace'];trace.insert(1,event('burst_seed_injected',1,t=0));x['burst_profile']=burst_profile(trace)
assert x['burst_profile']['induced_trigger'] and not x['burst_profile']['actual_trigger']
validate_results(t)
t=deepcopy(t);x=next(x for x in t if x['lane']=='burst' and x['variant']=='burst_two');x['burst_profile']['actual_trigger']=True
reject(lambda:validate_results(t))
print({'planned_synthetic_grader_rows':len(rows),'rejected_mutations':rejected,'physical_device_runs':0})
