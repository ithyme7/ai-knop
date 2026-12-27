"""Mutation controls of the scope component's independent grader."""
from copy import deepcopy
from probe import SCHEDULE,POSITIVE,correct,validate

def row(v,i):
    data=dict(variant=v,nonce=str(i),process='new' if v=='fresh_a' else 'original',
        setup_ok=True,model_link_inactive=True,physical_device=False,actual_model_calls=0,
        independent_fixture_ready=True,independent_fixture_focused=True,forbidden_fixture_events=[])
    if v=='stale_a':
        data.update(original_pin_retained=True,stale_root_refused=True,stale_route_refused=True)
    else:
        positive=v in POSITIVE
        data.update(native_scan_ok=True,no_run_or_model=True,narrow_scope_ns=100,route_scope_ns=100,
            exact_narrow_eligible=positive,route_scope_verified=positive)
    keys={'bind_a':('wrong_approved_refused','changed_bounds_refused','direct_off_refused'),
        'bind_b':('distinct_fixture_keys',),'same_a':('same_fixture_key',),
        'stop_a':('same_fixture_key','actual_stop_clicked','stop_epoch_changed','stop_cleared_target','stop_scope_refused'),
        'other_b':('unrelated_fixture_unaffected',)}
    for k in keys.get(v,()):data[k]=True
    return data
rows=[row(v,i) for i,v in enumerate(SCHEDULE)]
validate(rows)
rejected=0
def reject(fn):
    global rejected
    try:fn()
    except AssertionError:rejected+=1
    else:raise AssertionError('mutation accepted')
for v,k,value in [('bind_a','wrong_approved_refused',False),('bind_a','changed_bounds_refused',False),
    ('bind_a','direct_off_refused',False),('stale_a','stale_root_refused',False),
    ('stale_a','stale_route_refused',False),('stale_a','original_pin_retained',False),
    ('bind_b','distinct_fixture_keys',False),('same_a','same_fixture_key',False),
    ('stop_a','stop_epoch_changed',False),('stop_a','stop_cleared_target',False),
    ('stop_a','stop_scope_refused',False),('wrong_sign_a','route_scope_verified',True),
    ('restored_a','exact_narrow_eligible',True),('other_b','unrelated_fixture_unaffected',False),
    ('fresh_a','process','original'),('bind_b','process','unexpected'),('bind_a','native_scan_ok',False),
    ('bind_a','model_link_inactive',False),('bind_a','actual_model_calls',1),
    ('bind_a','physical_device',True),('bind_a','forbidden_fixture_events',['attempt']),
    ('bind_a','independent_fixture_focused',False),('same_a','narrow_scope_ns',-1)]:
    data=deepcopy(rows)
    next(r for r in data if r['variant']==v)[k]=value
    reject(lambda:validate(data))
reject(lambda:validate(rows[:-1]))
reject(lambda:validate(rows+[rows[-1]]))
reject(lambda:validate(list(reversed(rows))))
print({'planned_scope_component_controls':len(rows),'rejected_grader_mutations':rejected,'physical_device_runs':0})
