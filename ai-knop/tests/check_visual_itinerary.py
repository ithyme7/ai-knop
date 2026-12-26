"""Explicit multi-app routes reuse only fresh, confirmed Android observations."""
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import live_brain as live
from live_route import OPENED

GOAL='Open Bibliotheek, open Atlas, open Collecties. Stop zodra je Help ziet.'
class Model:
    def __init__(self):self.calls=[]
    def close(self):pass
    def ask(self,request,images,cancel):
        self.calls.append(request)
        return dict(action='wait',index=0,x=0,y=0,value='',answer='Ik controleer de stap.')

def op(tick,**change):
    fields=[(0,'', [('nav','Bibliotheek')]),
            (0,'Tik op ‘Bibliotheek’',[('app','Atlas')]),
            (1,OPENED,[('nav','Collecties')]),
            (1,'Tik op ‘Collecties’',[('nav','Help')])]
    current,last,items=fields[tick-1]
    result=dict(run='a'*32,tick=tick,goal=GOAL,mode='assist',vision=True,task=True,
                ahead=True,fastView=True,apps=['Reader','Atlas'],current=current,last=last,
                options=[dict(type=t,label=s) for t,s in items])
    result.update(change)
    return result

def step(brain,tick,image=None,**change):
    return brain.step(op(tick,**change),[image or ('beeld'+str(tick)).encode()],lambda:False)

b=live.Brain(Model)
for n in (1,2,3):
    result=step(b,n)
    assert result['local'] and result['action']=='choose' and not b.server.calls,(n,result)
result=step(b,4)
assert result['local'] and result['action']=='done' and not b.server.calls
b.close()
class Baseline(Model):
    def ask(self,request,images,cancel):
        self.calls.append(request)
        done=request['beurt']==4
        return dict(action='done' if done else 'choose',index=0 if done else 1,
                    x=0,y=0,value='',answer='Ik zie Help.' if done else 'Volgende stap.')
b=live.Brain(Baseline,accelerate=False)
for n in (1,2,3):assert step(b,n)['action']=='choose'
assert step(b,4)['action']=='done' and len(b.server.calls)==4
b.close()

for changes in (dict(loading=True),dict(last=''),
                dict(options=[dict(type='app',label='Atlas')]*2)):
    b=live.Brain(Model);assert step(b,1)['local']
    assert not step(b,2,**changes)['local'] and len(b.server.calls)==1,changes
    b.close()
b=live.Brain(Model);assert step(b,1)['local']
assert not step(b,2,image=b'beeld1')['local'] and len(b.server.calls)==1
b.close()
for changes in (dict(fastView=False),dict(ahead=False),dict(loading=True),
                dict(goal=GOAL+' Verwijder daarna alles.')):
    b=live.Brain(Model);assert not step(b,1,**changes)['local'],changes;b.close()
b=live.Brain(Model);assert step(b,1)['local']
assert b.step(op(2),[b'beeld2'],lambda:True) is None
assert b.server is None and b.itinerary is None
print('Visual itinerary: three confirmed actions, zero model calls, safe fallback and STOP OK')
