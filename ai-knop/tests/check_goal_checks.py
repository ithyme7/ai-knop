"""Reusing exact goal predicates never reuses observation or screen validity."""
import sys,time
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import live_brain as live

goal='012345678901234567890123456789 '*3100+' Schrijf in Noord exact 000000000000000000001.'
options=[dict(type='named',label='Noord'),dict(type='write',label='Leeg tekstveld'),dict(type='compose',label='Concept')]
def op(tick=1,**extra):
    return dict(dict(run='c'*32,tick=tick,task=True,fullBrief=True,goal=goal,apps=['Notities'],current=0,
                     mode='assist',vision=False,options=options,seen=['Noord']),**extra)
def reject(req,cache):
    try:live.observation(req,[],cache)
    except live.LiveError:pass
    else:raise AssertionError('Invalid observation accepted')
cache=live.GoalChecks()
with patch('live_brain.literal',wraps=live.literal) as label,patch('live_brain.draft_goal',wraps=live.draft_goal) as draft:
    first=live.observation(op(),[],cache)
    for i in range(2,7):
        assert live.observation(op(i),[],cache)==dict(first,beurt=i)
    assert label.call_count==1 and draft.call_count==1
    # Current options, writing permissions and exact labels still checked.
    reject(op(7,options=[dict(type='named',label='Onbekend')]),cache)
    reject(op(8,options=[dict(type='write',label='Verkeerd veld')]),cache)
    reject(op(9,goal=goal.replace('Noord','Zuid')),cache)
    reject(op(10,goal=goal.replace('Schrijf','Bekijk')),cache)
    live.observation(op(1,run='d'*32),[],cache)
    assert draft.call_count==3
    cache.clear();assert cache.key is None and not cache.labels and cache.draft is None
    live.observation(op(),[],cache)
    assert draft.call_count==4
cache.begin('c'*32,goal)
for i in range(cache.LIMIT+5):cache.literal('Onbekend '+str(i))
assert len(cache.labels)<=cache.LIMIT
# Wall-clock microbenchmark includes the unchanged observation validation.
samples=[]
for reused in (False,True):
    cache=live.GoalChecks() if reused else None
    started=time.perf_counter()
    for i in range(40):live.observation(op(i+1),[],cache)
    samples.append((time.perf_counter()-started)*1000)
print('Synthetic long goal, 40 observations: repeated predicates %.1f ms; exact memo %.1f ms'%tuple(samples))
print('OK | immutable goal predicates only, fresh screen and exact scope still enforced')

# The model's decision validator can reuse only the exact goal predicates.
# Current option scope, indices and requested literal value remain checked.
from unittest.mock import patch
m=live.GoalChecks()
g='exact 001234567890123456789 '+('voorbeeld '*8000)
m.begin('run',g)
r={'doel':g,'opties':[{'type':'search'}],'modus':'Bedienen','beeld':False}
o=dict(action='choose',index=1,x=0,y=0,value='001234567890123456789',answer='Ik zoek.')
with patch.object(live,'literal',wraps=live.literal) as search:
    for _ in range(10):assert live.decision_object(o,r,m)['value']==o['value']
    assert search.call_count==1
    try:live.decision_object(o,dict(r,doel='anders'),m)
    except live.LiveError:pass
    else:raise AssertionError
    assert search.call_count==2
print('OK | repeat literal selection checks share only exact goal predicates, not screen authorization')

from live_objectives import Objectives
obj=Objectives()
req={'doel':'x '*50000,'gekozen_apps':['A'],'actief':'A'}
schema={'properties':{'action':{'type':'string','enum':['ask','point']}}}
with patch('live_objectives.re.search',wraps=live.re.search) as search:
    for _ in range(10):assert obj.prepare(req,schema)[1]['properties']['action']['enum']==['ask']
    assert search.call_count==1
    assert 'point' in obj.prepare(dict(req,doel=req['doel']+' wijs aan'),schema)[1]['properties']['action']['enum']
    assert search.call_count==2
print('OK | immutable pointer goal predicate is memoized without caching action schema or evidence')

# A malformed proof vector cannot install a provisional objective plan.
from live_objectives import Incomplete
for bad_proof in ([],[True],[None],['1'],[1,2]):
    obj=Objectives()
    proposed={'doelen':[{'resultaat':'Antwoord','app':'A'}],'eindplek':'A','bewijs':bad_proof}
    try:obj.accept(req,proposed)
    except Incomplete:pass
    else:raise AssertionError
    assert not obj.items and not obj.proofs and obj.finish=='' and obj.reformat
print('OK | malformed first proof vector leaves an explicitly repairable plan, not unverified state')

# The condition/terminal parser sees only stable user goal text and label.
# Changing the actual screen, option type/index, or task still revalidates.
from live_route import conditions,ConditionMemo
scope=ConditionMemo()
g='Lees '+('tekst '*17000)+'en stop zodra de knop Menu zichtbaar is.'
r={'doel':g,'modus':'Bedienen','opties':[{'type':'nav','label':'Menu','index':1}]}
with patch('live_route.terminal',wraps=__import__('live_route').terminal) as terminal:
    for i in range(10):
        current=dict(r,opties=[dict(r['opties'][0],index=i+1)])
        result=conditions(current,scope)
        assert result['opties']==[{'type':'indicator','label':'Menu','index':i+1}]
    assert terminal.call_count==1
    assert conditions(dict(r,modus='Meekijken'),scope)==dict(r,modus='Meekijken')
    changed=dict(r,doel='Open Menu')
    assert conditions(changed,scope)==changed
print('OK | condition predicates reused only for exact goal and label without caching any current control')
brain=live.Brain();brain.conditions.begin(g);assert brain.conditions.raw==g
brain.close();assert brain.conditions.raw is None and not brain.conditions.labels
print('OK | exact condition memo is bound to the task and cleared at its boundary')

validation=live.GoalChecks()
with patch('live_brain.valid',wraps=live.valid) as validated:
    for i in range(1,11):live.observation(op(i),[],validation)
    assert sum(c.args[0]==goal for c in validated.call_args_list)==1
    reject(op(11,fullBrief=False),validation)
    reject(op(12,goal=goal+'\u200b'),validation)
    assert live.observation(op(13),[],validation)['doel']==goal
print('OK | repeat goal validation reuses only identical validated text and enforces the current length ceiling')

with patch('live_route.re.escape',wraps=__import__('re').escape) as escaped:
    memo=__import__('live_route').ConditionMemo()
    memo.begin('Open Menu tot Done zichtbaar is')
    escaped.reset_mock()
    for i in range(80):assert not memo.protects('Absent '+str(i))
    assert escaped.call_count==0
print('OK | irrelevant screen labels do not build conditional regular expressions')

history=live.GoalChecks()
prior='000123456789012345678901234567890 '*2000
with patch('live_brain.valid',wraps=live.valid) as validated:
    for i in range(1,8):live.observation(op(i,prior={'goal':prior,'answer':'result'}),[],history)
    assert sum(c.args[0]==prior for c in validated.call_args_list)==1
    reject(op(8,prior={'goal':prior,'answer':'bad\u200b'}),history)
    reject(op(9,prior={'goal':prior+'\u200b','answer':'ok'}),history)
    assert not history.validate_prior(prior,1200)
    history.clear();assert history.prior is None
print('OK | selected prior goal validation reused only for exact text; answer and length always checked')
