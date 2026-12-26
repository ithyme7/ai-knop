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
