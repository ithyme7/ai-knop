"""A draft can only be used after verified source, app switch AND creation of a new note."""
import sys,json,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import live_brain as live
from live_route import OPENED
from live_progress import STALE,REJECTED,NO_EFFECT
goal='Lees de hoogtes van de bomen in Reader. Maak in Notities een nieuwe notitie. Schrijf in het tekstvak de hoogste boom en de hoogte.'
text='De plataan is 31 meter hoog.'
nav=lambda s:dict(type='nav',label=s)
compose=dict(type='compose',label='Nieuwe notitie')
write=dict(type='write',label='Leeg tekstveld')
class Fake(live.PhoneServer):
    proof=2
    body=text
    def structured(self,r,images,cancel,schema,effort='low'):
        tick=r['beurt']
        d=dict(index=1,action='choose',x=0,y=0,answer='Verder',bewijs=[0 if tick==1 else self.proof,0])
        if 'doelen' in schema['properties']:
            d['doelen']=[dict(resultaat='Hoogste boom',app='Reader',soort='lezen'),
                dict(resultaat='Nieuwe notitie invullen',app='Notities',soort='invoeren')]
            d['eindplek']='Notities'
        if 'na_openen' in schema['properties']:
            d['na_openen']='Nieuwe notitie' if tick==2 and 'Nieuwe notitie' in schema['properties']['na_openen']['enum'] else ''
        if 'value' in schema['properties']:d['value']=self.body if d.get('na_openen') else ''
        if tick>2:d.update(index=0,action='wait',answer='Controleer de bron.')
        return json.dumps(d)
def step(b,tick,stop=False,**changes):
    op=dict(run='c'*32,goal=goal,apps=['Reader','Notities'],tick=tick,current=int(tick>2),
        mode='assist',vision=True,fastView=True,ahead=True,task=True,draftRoute=1,instant=False)
    opts=([nav('Overzicht')],[dict(type='app',label='Notities')],[nav('Home'),compose],[write])[tick-1]
    op.update(options=opts,last=['','Tik op ‘Overzicht’',OPENED,'Tik op ‘Nieuwe notitie’'][tick-1])
    op.update(changes)
    return b.step(op,[bytes([tick])],lambda:stop)
def create(proof=2,body=text,**kw):
    b=live.Brain(Fake)
    a=step(b,1,**kw)
    assert a['action']=='choose' and not a['value']
    b.server.proof=proof;b.server.body=body
    a=step(b,2,**kw)
    assert a['action']=='choose' and not a['value'] and a['index']==1,a
    return b
for times in range(10):
    b=create()
    assert b.server.ahead
    a=step(b,3)
    assert a['local'] and a['action']=='choose' and a['index']==2 and not a['value'],a
    a=step(b,4)
    assert a['local'] and a['action']=='choose' and a['index']==1 and a['value']==text and not b.server.ahead,a
    assert b.server.objectives.counts()==(1,2)
    b.close()
for kw in [dict(draftRoute=None),dict(draftRoute=True),dict(draftRoute=2),dict(fastView=False),dict(ahead=False),
           dict(proof=0),dict(proof=8),dict(body=''),dict(body='a'*351),dict(body='a\nb'),
           dict(goal=goal+' Wacht op toestemming.'),dict(goal=goal.replace('nieuwe','bestaande'))]:
    b=create(**kw);assert not b.server.ahead,kw
    b.close()
for tick in (3,4):
    controls=compose if tick==3 else write
    for changes in (dict(last=STALE),dict(last=NO_EFFECT),dict(last=REJECTED),dict(last=''),
                    dict(current=0),dict(loading=True),dict(fastView=False),dict(draftRoute=None),
                    dict(options=[nav('Menu')]),dict(options=[write,compose]),dict(options=[controls,controls]),
                    dict(options=[write] if tick==3 else [compose]),dict(stop=True)):
        b=create()
        if tick==4:assert step(b,3)['local']
        a=step(b,tick,**changes)
        if changes.get('stop'):assert a is None and b.server is None
        else:assert not a.get('value') and a.get('action')!='choose' and not b.server.ahead,(tick,changes,a)
        b.close()
from live_ahead import no_navigation_limit
limits=goal+' Verstuur geen bericht. Verwijder niets.'
assert no_navigation_limit(dict(doel=limits),True)
assert not no_navigation_limit(dict(doel=limits),False)
for addition in [' Open geen menu.',' Niet verder klikken.',' Bezoek alleen het startscherm.',' Wacht met de volgende app.',' Verwijder niets voor je het menu opent.']:
    assert not no_navigation_limit(dict(doel=limits+addition),True)
print('Draft forecast • 10 ordered note tasks, 38 invalidations, no source-free draft or automatic success claim')
