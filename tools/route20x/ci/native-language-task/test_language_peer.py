"""Four fixed task formulations; zero external facts or model calls."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'link-peer'))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'native-combined'))
from language_peer import LanguagePeer,GOALS
from protocol import encode,decode
KEY='a'*32
peer=LanguagePeer(KEY,4102444800);seq=0
def send(kind,**extra):
    global seq
    seq+=1
    frame=encode(dict(v=1,key=KEY,seq=seq,kind=kind,**extra))
    response=peer.receive(frame)
    assert peer.receive(frame)==response
    return decode(response)
def step(goal,options):
    return send('step',goal=goal,run='b'*32,tick=1,apps=['Routeproef Atlas'],current=0,mode='assist',vision=False,images=[],body=None,options=options)
assert send('link',client=66,controls=True,capture=False)['kind']=='ready'
marks=[dict(label='Versie: 10.6.1',type='mark'),dict(label='Aantal: 123456',type='mark')]
for goal in GOALS:
    assert send('assistant',question=goal)['kind']=='advice'
    assert step(goal,marks)['answer']=='Android geeft op dit scherm door: Versie: 10.6.1; Aantal: 123456.'
    assert step(goal,marks[:1])['action']=='ask'
    assert step(goal,marks+marks[:1])['action']=='ask'
    assert step(goal,[dict(label='Versie: 10.6.1',type='nav'),marks[1]])['action']=='ask'
assert step('unapproved',marks)['kind']=='error'
assert send('stop')['kind']=='ack'
assert seq==len(peer.requests)==23
print('Natural read peer: 23 fixed observed-only wire contracts plus duplicate checks passed.')
