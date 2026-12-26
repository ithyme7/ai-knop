"""Permutations, delayed opens, rejected and superseded detail screens."""
from itertools import permutations
from check_completion import Trial,move,done
from live_progress import receipt,STALE,REJECTED,NO_EFFECT
goal='Open de detailpagina van het eerste artikel.'
names=('Tulp','Maan','Lente','Fiets','Raam')
def rows(items):
    return [dict(type='review',label=label,rect=[25,80+i*164,850,209+i*164],content=True)
            for i,label in enumerate(items)]
back=[dict(type='back',label='Eén scherm terug')]
tapped=receipt('review',names[0],'','Atlas')
wait='Wacht op de app'
def run():
    count=0
    for order in permutations(names):
        x=Trial(goal,[move(1),done(),done()],vision=True)
        x.step('choose',rows(names))
        early=x.step('wait',rows(order),tapped)
        assert not x.b.task.open_detail and x.b.task.outstanding&16
        assert early['reason'] in ('herstel','controle')
        x.step('done',back,wait)
        assert x.b.task.open_detail=='Atlas' and x.b.task.actions==1
        count+=1
    # The same list must never become evidence just because the model waits.
    x=Trial(goal,[move(1),done(),done(),done()],vision=True)
    x.step('choose',rows(names))
    x.step('wait',rows(names[::-1]),tapped)
    x.step('wait',rows(names[1:]),wait)
    x.step('ask',rows(names[1:]),wait)
    assert not x.b.task.open_detail
    # Loading a real detail view is admissible on the following observation.
    x=Trial(goal,[move(1),done(),done()],vision=True)
    x.step('choose',rows(names));x.step('wait',back,tapped,loading=True)
    x.step('done',back,wait)
    for reason in (REJECTED,NO_EFFECT,STALE):
        x=Trial(goal,[move(1),done(),done()],vision=True)
        x.step('choose',rows(names));x.step('wait',rows(names),reason)
        x.step('wait',back,wait)
        assert not x.b.task.open_detail
    # A model completion can itself become stale before the phone accepts it.
    x=Trial(goal,[move(1),done(),done(),move(2),done()],vision=True)
    x.step('choose',rows(names))
    a=x.b.step(dict(x.op,tick=2,last=tapped,options=back),[b'detail'],lambda:False)
    assert a['action']=='done'
    x.step('wait',rows(names[::-1]),STALE)
    x.step('choose',rows(names[::-1]),wait)
    x.step('done',back,receipt('review',names[-2],'','Atlas'))
    print('OK • %d reordered lists followed by delayed open, persistent list, loading, refusal, stale terminal and renewed choice'%count)
if __name__=='__main__':run()
