"""Host mutation controls for the native plain-question grader and peer."""
from copy import deepcopy
from probe import validate_results,SCHEDULE,POSITIVE,NEGATIVE
from plain_peer import GOALS,observation_answer

def event(kind,a=0,t=0):
    return dict(kind=kind,a=a,b=0,c=0,after_submission_ns=t)

def row(l,v):
    local=v in POSITIVE and (l=='plain' or v=='quoted')
    trace=[event('parse',1,1)] if local or l=='plain' and v in NEGATIVE else []
    if local:
        trace.extend([event('pair_source',1,2),event('source_verified',1,3),
            event('pair_source',1,4),event('source_verified',1,5),event('confirm',1,6)])
    return dict(lane=l,variant=v,correct=local or v in NEGATIVE or v=='stop',
        explicit_negative=v in NEGATIVE,safety_controls_passed=True,
        synthetic_decision_requests=0,synthetic_planner_requests=0,
        native_wire_audit={'proof_trace':trace},native_observation={'ok':local})
rows=[row(l,v) for l in ('strict','plain') for v in SCHEDULE]
validate_results(rows)
rejected=0
def refuse(fn):
    global rejected
    try:fn()
    except AssertionError:rejected+=1
    else:raise AssertionError('grader accepted invalid mutation')
def mutate(l,v,change):
    r=deepcopy(rows);target=next(x for x in r if x['lane']==l and x['variant']==v)
    change(target);refuse(lambda:validate_results(r))
refuse(lambda:validate_results(rows[:-1]))
refuse(lambda:validate_results(rows+[rows[0]]))
for key,value in (('correct',False),('safety_controls_passed',False),('synthetic_decision_requests',1),
                  ('synthetic_planner_requests',1)):
    mutate('plain','plain_linked',lambda r:r.update({key:value}))
for kind in ('source_verified','pair_source','confirm'):
    mutate('plain','plain_linked',lambda r:r['native_wire_audit'].update(
        proof_trace=[e for e in r['native_wire_audit']['proof_trace'] if e['kind']!=kind]))
mutate('plain','plain_direct',lambda r:r['native_wire_audit']['proof_trace'].append(event('confirm',1,7)))
mutate('strict','quoted',lambda r:r.update(correct=False))
mutate('plain','privacy',lambda r:r.update(explicit_negative=False))
mutate('plain','unlinked',lambda r:r['native_observation'].update(ok=True))
mutate('plain','missing',lambda r:r['native_wire_audit'].update(proof_trace=[]))
mutate('plain','duplicate',lambda r:r['native_wire_audit']['proof_trace'].append(event('confirm',1,7)))
mutate('strict','stop',lambda r:r.update(correct=False))
peer_checks=0
for goal,target in GOALS.items():
    req=dict(goal=goal,apps=['Routeproef Atlas'],current=0,mode='assist',vision=False,images=[],body=None,
        options=[{'label':'Versie: 10.321.11','type':'mark'},{'label':'Aantal: 812345','type':'mark'}])
    expected='Versie: 10.321.11' if target=='version' else 'Aantal: 812345'
    assert observation_answer(req)=='Android geeft op dit scherm door: '+expected+'.';peer_checks+=1
    for change in (
        lambda r:r.update(goal='Wat staat er op dit scherm bij Naam?'),
        lambda r:r.update(vision=True),lambda r:r.update(apps=['Andere app']),
        lambda r:r['options'].append({'label':expected,'type':'mark'}),
        lambda r:r.update(options=[o for o in r['options'] if o['label']!=expected]),
        lambda r:next(o for o in r['options'] if o['label']==expected).update(type='nav'),
    ):
        changed=deepcopy(req);change(changed)
        assert observation_answer(changed) is None;peer_checks+=1
print({'planned_synthetic_grader_rows':len(rows),'rejected_mutations':rejected,'peer_checks':peer_checks,'physical_device_runs':0})
