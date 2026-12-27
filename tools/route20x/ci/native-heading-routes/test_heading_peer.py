"""Fixed observed-only policy and strict frame checks, no device."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'link-peer'))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'native-combined'))
from heading_peer import HeadingPeer,COLLECTIONS
from protocol import encode,decode
KEY='a'*32
peer=HeadingPeer(KEY,4102444800)
seq=0
def send(kind,**extra):
    global seq
    seq+=1
    frame=encode(dict(v=1,key=KEY,seq=seq,kind=kind,**extra))
    response=peer.receive(frame)
    assert peer.receive(frame)==response
    return decode(response)
def step(options,titles):
    return send('step',goal=COLLECTIONS,run='b'*32,tick=1,apps=['Routeproef Atlas'],current=0,mode='assist',vision=False,images=[],body=None,options=options,routeTitles=['Collecties'] if 'Collecties' in titles else [],fixtureHeadings=titles)
def nav(*labels):return [dict(label=label,type='nav') for label in labels]
assert send('link',client=66,controls=True,capture=False)['kind']=='ready'
assert send('assistant',question=COLLECTIONS)['kind']=='advice'
for rows in (nav('Menu','Ontdekken','Help'),nav('Help','Ontdekken','Menu')):
    for title,label in (('Overzicht','Menu'),('Verkennen','Ontdekken')):
        response=step(rows,[title])
        assert response['action']=='choose' and rows[response['index']-1]['label']==label
    for titles in ([],['Details'],['Overzicht','Verkennen']):
        assert step(rows,titles)['action']=='ask'
assert step(nav('Verkennen','Help'),['Informatie'])['index']==1
assert step(nav('Help','Collecties','Info'),['Bibliotheek'])['index']==2
assert step(nav('Overzicht','Help'),['Collecties'])['action']=='done'
assert step(nav('Menu','Menu'),['Overzicht'])['kind']=='error'
assert send('stop')['kind']=='ack'
assert seq==len(peer.requests)==17
print('Heading peer: 17 fixed wire contracts plus duplicate checks passed (no model/device).')
