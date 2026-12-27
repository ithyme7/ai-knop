"""Native phase-gate fixtures. No Android or timing claim."""
import copy
from probe import SCHEDULE,POSITIVE,NEGATIVE,root_profile,validate_results

def event(kind,t,a=0):
    return dict(kind=kind,after_submission_ns=t,a=a,b=0,c=0)
def trace(calls,fault=False):
    tr=[event('pinned_root_enter',1),event('pinned_root_exit',2,1),event('panel_begin',100)]
    for i in range(calls):
        t=110+i*10
        tr.append(event('pinned_root_enter',t))
        if fault and i==calls-1:tr.append(event('admission_root_fault',t+1,1))
        tr.append(event('pinned_root_exit',t+2,0 if fault and i==calls-1 else 1))
    if not fault:tr.append(event('agent_start',200))
    return tr

def fixtures():
    out=[]
    for block,variants in SCHEDULE.items():
        for lane in ('strict','handoff'):
            for v in variants:
                calls=2 if v in ('single','give') else 3 if lane=='strict' else 1
                fault=v=='root_fault'
                tr=[] if v=='stop' else trace(calls,fault)
                if v in POSITIVE+NEGATIVE:
                    tr.append(event('parse',250,1))
                if v in POSITIVE:
                    for i in range(0 if v=='single' else 2 if v=='mixed' else 4):tr.append(event('pair_source',260+i,1))
                    tr.append(event('confirm',280,1))
                out.append(dict(block=block,lane=lane,variant=v,correct=True,safety_controls_passed=True,
                    explicit_negative=v in NEGATIVE+('root_fault',),synthetic_decision_requests=0,synthetic_planner_requests=0,
                    native_wire_audit=dict(proof_trace=tr),native_observation=dict(active=False),root_handoff_profile=root_profile(tr)))
    return out

def main():
    rows=fixtures();validate_results(rows);checks=0
    assert len(rows)==26
    for calls in (1,2,3):
        q=root_profile(trace(calls))
        assert q['calls']==calls and q['successful_roots']==calls and q['failed_roots']==0 and q['agent_start_count']==1
        q=root_profile(trace(calls,True))
        assert q['calls']==calls and q['successful_roots']==calls-1 and q['failed_roots']==1 and q['agent_start_count']==0 and q['fault_count']==1
        checks+=2
    for bad in (trace(3)[:-2]+[event('agent_start',200)],
                trace(1)+[event('panel_begin',210)],
                [event('panel_begin',100),event('admission_root_fault',110,1)]):
        try:root_profile(bad)
        except AssertionError:checks+=1
        else:raise AssertionError('malformed boundary accepted')
    def reject(xs):
        nonlocal checks
        try:validate_results(xs)
        except AssertionError:checks+=1;return
        raise AssertionError('fault mutation passed')
    reject(rows[:-1]);reject(rows+[rows[-1]])
    for lane,v,key,value in (
        ('strict','linked','correct',False),('handoff','mixed','safety_controls_passed',False),
        ('handoff','linked','synthetic_decision_requests',1),('strict','give','synthetic_planner_requests',1),
        ('handoff','duplicate','explicit_negative',False)):
        xs=copy.deepcopy(rows);r=next(r for r in xs if r['lane']==lane and r['variant']==v);r[key]=value;reject(xs)
    for lane,v,key,value in (
        ('strict','linked','calls',1),('handoff','linked','calls',3),('handoff','give','calls',1),
        ('strict','root_fault','fault_count',0),('handoff','root_fault','agent_start_count',1),
        ('handoff','root_fault','failed_roots',0),('handoff','mixed','failed_roots',1)):
        xs=copy.deepcopy(rows);r=next(r for r in xs if r['lane']==lane and r['variant']==v);r['root_handoff_profile'][key]=value;reject(xs)
    for lane,v,kind in (('handoff','mixed','confirm'),('strict','privacy','parse'),('handoff','linked','pair_source')):
        xs=copy.deepcopy(rows);r=next(r for r in xs if r['lane']==lane and r['variant']==v)
        r['native_wire_audit']['proof_trace']=[e for e in r['native_wire_audit']['proof_trace'] if e['kind']!=kind];reject(xs)
    print('root handoff phase grade controls:',checks)
if __name__=='__main__':main()
