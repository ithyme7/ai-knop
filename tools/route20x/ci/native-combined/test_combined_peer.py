"""Wire policy contract, no device and no oracle."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'link-peer'))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'native-pair-task'))
from protocol import encode,decode
from combined_peer import CombinedPeer,READ,LIBRARY,COLLECTIONS
KEY='a'*32
peer=CombinedPeer(KEY,4102444800)
seq=0
def send(kind,**extra):
    global seq
    seq+=1
    frame=encode(dict(v=1,key=KEY,seq=seq,kind=kind,**extra))
    response=peer.receive(frame)
    assert peer.receive(frame)==response
    return decode(response)
def step(goal,options,titles=()):
    return send('step',goal=goal,run='b'*32,tick=1,apps=['Routeproef Atlas'],current=0,mode='assist',vision=False,images=[],body=None,options=options,routeTitles=list(titles))
assert send('link',client=66,controls=True,capture=False)['kind']=='ready'
for goal in (READ,LIBRARY,COLLECTIONS):
    assert send('assistant',question=goal)['kind']=='advice'
marks=[dict(label='Versie: 10.6.1',type='mark'),dict(label='Aantal: 123456',type='mark')]
assert step(READ,marks)['answer']=='Android geeft op dit scherm door: Versie: 10.6.1; Aantal: 123456.'
assert step(READ,marks[:1])['action']=='ask'
assert step(READ,marks+marks[:1])['action']=='ask'
assert step(READ,[dict(label='Versie: 10.6.1',type='nav'),marks[1]])['action']=='ask'
nav=[dict(label='Menu',type='nav'),dict(label='Collecties',type='nav')]
assert step(COLLECTIONS,nav)['index']==2
assert step(LIBRARY,nav)['index']==1
assert step(COLLECTIONS,[],['Collecties'])['action']=='done'
assert step(COLLECTIONS,[],['Details'])['action']=='ask'
assert step(COLLECTIONS,nav+nav[:1])['kind']=='error'
assert step('unapproved',marks)['kind']=='error'
assert send('stop')['kind']=='ack'
assert seq==len(peer.requests)==15
print('Mixed peer: 15 fixed wire contracts plus duplicate checks passed (no model/device).')
