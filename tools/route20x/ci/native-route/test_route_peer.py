import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'link-peer'))
from route_peer import GOAL,APP,RoutePeer,decision
from protocol import encode,decode

base=dict(goal=GOAL,apps=[APP],current=0,mode='assist',vision=False,images=[])
def nav(s,**more):return dict(type='nav',label=s,**more)
checks=0
def check(options,action,index,titles=None,**change):
    global checks
    q=dict(base,options=options,routeTitles=titles or [])
    q.update(change);r=decision(q)
    if action is None:assert r is None
    else:assert r['action']==action and r['index']==index
    checks+=1
check([nav('Help'),nav('Menu')],'choose',2)
check([nav('Menu'),nav('Help')],'choose',1)
check([nav('Bibliotheek'),nav('Help')],'choose',1)
check([nav('Help'),nav('Collecties')],'choose',2)
check([nav('Overzicht'),nav('Help')],'done',0,['Collecties'])
check([nav('Collecties'),nav('Help')],'choose',1,['Collecties'])
check([nav('Collecties'),nav('Collecties')],None,0)
check([nav('Menu',confirm=True),nav('Help')],None,0)
check([dict(type='named',label='Collecties'),nav('Help')],None,0)
check([nav('Menu archief'),nav('Help')],None,0)
check([nav('Help')],None,0,['Collecties','Collecties'])
for change in (dict(vision=True),dict(images=[10]),dict(goal='another task'),dict(apps=['Other']),
    dict(current=True),dict(mode='watch'),dict(body=[1,2])):
    check([nav('Menu'),nav('Help')],None,0,**change)
# An arbitrary last message does not create an observation.
check([],None,0,last='Collecties zichtbaar')
key='abcdef0123456789'*2
peer=RoutePeer(key,10000000000)
def frame(seq,kind,**payload):return encode(dict(v=1,key=key,seq=seq,kind=kind,**payload))
assert decode(peer.receive(frame(1,'link',client=66,controls=True,capture=False)))['kind']=='ready';checks+=1
assert decode(peer.receive(frame(2,'assistant',question=GOAL)))['apps']==[APP];checks+=1
req=frame(3,'step',run=key,tick=1,options=[nav('Help'),nav('Menu')],**base)
assert decode(peer.receive(req))['index']==2;checks+=1
assert decode(peer.receive(req))['index']==2 and len(peer.requests)==3;checks+=1
try:peer.receive(frame(5,'stop'))
except ValueError:checks+=1
else:raise AssertionError('sequence gap')
print(f'{checks} synthetic route peer controls passed; no graph or real model.')
