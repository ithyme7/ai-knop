import copy
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'link-peer'))
from protocol import encode,decode
from pair_peer import GOAL,APP,PairReadPeer,observation_answer

KEY='0123456789abcdef'*2
base=dict(goal=GOAL,apps=[APP],current=0,mode='assist',vision=False,images=[],
    options=[dict(type='mark',label='Versie: 8.19.2'),dict(type='mark',label='Aantal: 712')])
def check(p,answer):assert observation_answer(p)==answer
expected='Android geeft op dit scherm door: Versie: 8.19.2; Aantal: 712.'
check(base,expected)
checks=1
for key,value in [('goal','different'),('apps',['Another app']),('current',False),('current',1),
    ('vision',True),('images',[10]),('body',[4,5]),('mode','watch'),('options',[])]:
    check(dict(base,**{key:value}),None);checks+=1
for opts in ([base['options'][0]], [base['options'][1]],
    base['options']+[base['options'][1]],base['options']+[dict(type='mark',label='Aantal: nine')],
    [dict(type='named',label='Versie: 8.19.2'),base['options'][1]],
    [dict(type='mark',label='Versie: acht'),base['options'][1]],
    [dict(type='mark',label='Versie'),dict(type='mark',label='Aantal')],
    [dict(type='mark',label='Versie: 8.19.2'),dict(type='mark',label='Aantal: 712 euros')]):
    check(dict(base,options=opts),None);checks+=1
check(dict(base,options=[],last=expected,seen=['Versie: 8.19.2','Aantal: 712'],routeTitles=[expected]),None);checks+=1
# Different random-looking values must come from the supplied observations.
for n in range(1,101):
    observations=[dict(type='mark',label='Versie: 2.'+str(n)),dict(type='mark',label='Aantal: '+str(n*17))]
    check(dict(base,options=observations),'Android geeft op dit scherm door: Versie: 2.'+str(n)+'; Aantal: '+str(n*17)+'.')
    checks+=1
peer=PairReadPeer(KEY,10000000000)
def frame(seq,kind,**payload):return encode(dict(v=1,key=KEY,seq=seq,kind=kind,**payload))
link=frame(1,'link',client=66,controls=True,capture=False)
assert decode(peer.receive(link))['kind']=='ready';checks+=1
assert decode(peer.receive(link))['kind']=='ready' and len(peer.requests)==1;checks+=1
for wrong in (frame(1,'link',client=66,controls=True,capture=True),frame(3,'stop')):
    try:peer.receive(wrong)
    except ValueError:checks+=1
    else:raise AssertionError('unsafe sequence accepted')
assert decode(peer.receive(frame(2,'assistant',question=GOAL)))['apps']==['Huidige app'];checks+=1
step=frame(3,'step',run=KEY,tick=1,**base)
result=decode(peer.receive(step))
assert result['answer']==expected and result['local'] is False and result['action']=='done';checks+=1
bad=frame(4,'step',run=KEY,tick=2,**dict(base,options=[]))
negative=decode(peer.receive(bad))
assert negative['kind']=='decision' and negative['action']=='ask' and negative['reason']=='route' and negative['index']==0;checks+=1
malformed=frame(5,'step',run=KEY,tick=3,**dict(base,vision=True))
assert decode(peer.receive(malformed))['kind']=='error';checks+=1
assert decode(peer.receive(frame(6,'stop')))['kind']=='ack';checks+=1
print(f'{checks} synthetic read-only peer checks passed; no actual model, device or fixture oracle.')
