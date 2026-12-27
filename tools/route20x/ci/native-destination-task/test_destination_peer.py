"""Fixed observed-heading policy; no device, fixtures or real model."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'link-peer'))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'native-combined'))
from protocol import encode,decode
from destination_peer import DestinationPeer,GOAL,ANSWER,decision
base=dict(goal=GOAL,apps=['Routeproef Atlas'],current=0,mode='assist',vision=False,images=[],body=None,options=[],routeTitles=['Collecties'])
assert decision(base)==dict(action='done',index=0,answer=ANSWER)
checks=1
for options in ([],[dict(label='Collecties',type='nav')],[dict(label='Collecties',type='mark')],
        [dict(label='Help',type='nav')],[dict(label='collecties',type='mark')]):
    for titles in ([],['Details'],['Collecties'],['Collecties','Collecties']):
        expected= titles==['Collecties'] and not any(o['label'].casefold()=='collecties' for o in options)
        out=decision(dict(base,options=options,routeTitles=titles))
        assert out['action']==('done' if expected else 'ask')
        checks+=1
for field,value in (('goal','Ga naar Collecties'),('apps',['Andere app']),('current',True),('current',1),
                    ('mode','watch'),('vision',True),('images',['x']),('body',[1]),('options',None),
                    ('options',[None]),('routeTitles','Collecties'),('routeTitles',[False])):
    assert decision(dict(base,**{field:value})) is None
    checks+=1
key='a'*32;peer=DestinationPeer(key,4102444800);seq=0
def send(kind,**extra):
    global seq
    seq+=1
    frame=encode(dict(v=1,key=key,kind=kind,seq=seq,**extra))
    result=peer.receive(frame)
    assert peer.receive(frame)==result
    return decode(result)
assert send('link',client=66,controls=True,capture=False)['kind']=='ready';checks+=1
assert send('assistant',question=GOAL)['kind']=='advice';checks+=1
assert send('step',run='b'*32,tick=1,**base)['answer']==ANSWER;checks+=1
assert send('step',run='b'*32,tick=2,**dict(base,routeTitles=['Details']))['action']=='ask';checks+=1
assert send('stop')['kind']=='ack';checks+=1
print(f'Explicit destination peer: {checks} fixed observed-heading contracts passed.')
