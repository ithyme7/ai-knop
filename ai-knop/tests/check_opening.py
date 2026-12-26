"""Partial deterministic opening, full goal and source evidence intact."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
from live_brain import Brain,PhoneServer
from live_route import Opening
from live_progress import STALE,REJECTED,NO_EFFECT
def nav(label):return dict(type='nav',label=label)
class Server:
    def __init__(self):self.requests=[]
    def close(self):pass
    def ask(self,request,images,cancel):
        self.requests.append(request)
        return dict(action='wait',index=0,x=0,y=0,value='',answer='Ik controleer de resultaten.')
goal='Open het menu van Reader en ga naar de bibliotheek. Bekijk de drie titels en bepaal welke roman het langste is.'
def op(tick=1,**kw):
    d=dict(run='d'*32,tick=tick,goal=goal,apps=['Reader'],current=0,mode='assist',vision=True,fastView=True,
           ahead=True,task=True,last='',options=[nav('Kaart'),nav('Menu')])
    if tick==2:d.update(options=[nav('Bibliotheek'),nav('Details')],last='Tik op ‘Menu’')
    if tick==3:d.update(options=[nav('Home'),dict(type='review',label='De lange winter')],last='Tik op ‘Bibliotheek’')
    return dict(d,**kw)
def step(b,n,image=None,cancel=False,**kw):
    return b.step(op(n,**kw),[image or bytes([n])],lambda:cancel)
b=Brain(Server)
for i,index in enumerate((2,1),1):
    r=step(b,i);assert r['local'] and r['index']==index and not b.server.requests
r=step(b,3)
assert not r['local'] and len(b.server.requests)==1 and b.server.requests[0]['doel']==goal
assert len(b.progress.trail)==2 and b.progress.confirmed and b.opening is None
b.close()
for changed in [dict(ahead=False),dict(fastView=False),dict(loading=True),dict(last=STALE),dict(last=REJECTED),
                dict(last=NO_EFFECT),dict(last=''),dict(options=[nav('Bibliotheek'),nav('Bibliotheek')]),
                dict(options=[nav('Home')]),dict(options=[nav('Bibliotheek'),dict(type='input',label='Leeg zoekveld')]),
                dict(options=[dict(type='review',label='Bibliotheek')]),dict(image=b'\x01')]:
    b=Brain(Server);assert step(b,1)['local']
    assert not step(b,2,**changed)['local'] and b.opening is None,changed
    b.close()
for kwargs in [dict(task=False),dict(loading=True),dict(fastView=False),dict(ahead=False),dict(options=[nav('Menu'),nav('Menu')]),
               dict(options=[nav('Menu'),dict(type='review',label='Andere knop')]),dict(last=STALE),
               dict(apps=['Reader','Writer']),dict(goal='Open het menu van Writer. Bekijk de drie boeken.')]:
    b=Brain(Server);assert not step(b,1,**kwargs)['local'],kwargs;b.close()
for suffix in [' Doe dit niet.',' Maar alleen als de pagina leeg is.',' Of wacht.',' Stop zodra je de knop Menu ziet.',
               ' Open nooit een boek.',' Zonder een aanpassing.',' Vraag eerst mijn akkoord.',' Wijzig de titel.']:
    b=Brain(Server);assert not step(b,1,goal=goal+suffix)['local'],suffix;b.close()
for prefix in ['Open Instellingen','Open Thema','Open Nu kopen','Klik op Verwijderen','Open geen menu',
               'Open Meer opties en druk op OK','Open Menu en kies Menu','Open Menu en open onbekend']:
    b=Brain(Server);assert not step(b,1,goal=prefix+'. Bekijk de oude boeken.')['local'],prefix;b.close()
b=Brain(Server);assert step(b,1)['local'] and step(b,2,cancel=True) is None and b.opening is None
def no_image(b,tick,**kw):
    return b.step(op(tick,vision=False,instant=True,fastView=False,**kw),[],lambda:False)
b=Brain(Server)
for i,index in enumerate((2,1),1):
    r=no_image(b,i);assert r['local'] and r['index']==index and not b.server.requests
r=no_image(b,3,options=[nav('Home')])
assert not r['local'] and len(b.server.requests)==1 and b.server.requests[0]['doel']==goal
assert len(b.progress.trail)==2 and b.progress.confirmed
b.close()
for changed in [dict(ahead=False),dict(loading=True),dict(last=STALE),dict(last=REJECTED),
                dict(last=NO_EFFECT),dict(last=''),dict(options=[nav('Bibliotheek'),nav('Bibliotheek')]),
                dict(options=[nav('Home')]),dict(options=[nav('Bibliotheek'),dict(type='input',label='Leeg zoekveld')])]:
    b=Brain(Server);assert no_image(b,1)['local']
    assert not no_image(b,2,**changed)['local'] and b.opening is None,changed
    b.close()
b=Brain(Server)
assert not b.step(op(1,vision=False,instant=False,fastView=False),[],lambda:False)['local']
b.close()
class RouteServer(Server):
    def ask(self,request,images,cancel):
        self.requests.append(request)
        if request['beurt']<=2:
            label=('Menu','Bibliotheek')[request['beurt']-1]
            index=next(o['index'] for o in request['opties'] if o['label']==label)
            return dict(action='choose',index=index,x=0,y=0,value='',answer='Ik open '+label+'.')
        return dict(action='wait',index=0,x=0,y=0,value='',answer='Ik controleer de resultaten.')
for accelerated,expected_calls in ((False,3),(True,1)):
    b=Brain(RouteServer,accelerate=accelerated)
    for i in (1,2):assert no_image(b,i)['action']=='choose'
    no_image(b,3,options=[nav('Home')])
    assert len(b.server.requests)==expected_calls,(accelerated,b.server.requests)
    b.close()
for initial in ('Open eerst het menu van Reader','Tik eerst op het menu van Reader',
                'Ga eerst naar het menu van Reader'):
    b=Brain(Server)
    modified=initial+' en ga naar de bibliotheek. Bekijk de drie titels.'
    result=no_image(b,1,goal=modified)
    assert result['local'] and result['index']==2,initial
    b.close()
for modified in ('Open eerst het menu van Reader. Bekijk eerst de drie titels.',
                 'Open eerst het menu van Reader. Vraag eerst toestemming.',
                 'Open eerst het menu van Reader. Wijzig daarna de titel.'):
    b=Brain(Server);assert not no_image(b,1,goal=modified)['local'],modified;b.close()
for tail in ('zoek naar de nieuwste boeken', 'laat zien wat er staat', 'toon de beschikbare titels'):
    modified='Open het menu van Reader en '+tail+'.'
    for vision in (False,True):
        b=Brain(Server)
        r=step(b,1,goal=modified) if vision else no_image(b,1,goal=modified)
        assert r['local'] and r['index']==2 and not b.server.requests,(tail,vision,r)
        if vision:r=step(b,2,goal=modified,options=[nav('Home')])
        else:r=no_image(b,2,goal=modified,options=[nav('Home')])
        assert not r['local'] and b.server.requests[0]['doel']==modified
        b.close()
for tail in ('zoek eerst naar boeken','zoek naar boeken en verwijder ze',
             'laat zien wat er staat als de melding weg is'):
    b=Brain(Server)
    assert not no_image(b,1,goal='Open het menu van Reader en '+tail+'.')['local'],tail
    b.close()
class PhoneModel(PhoneServer):
    def __init__(self):super().__init__();self.requests=[]
    def structured(self,data,imgs,cancel,form,effort='low'):
        self.requests.append(data)
        result=dict(action='wait',index=0,x=0,y=0,value='',answer='Ik controleer de resultaten.',bewijs=[0])
        if 'doelen' in form['properties']:
            result.update(doelen=[dict(soort='lezen',app='Reader',resultaat='Bekijk de titels')],eindplek='')
        if 'na_openen' in form['properties']:result['na_openen']=''
        return json.dumps({k:result[k] for k in form['required']})
b=Brain(PhoneModel)
assert no_image(b,1)['local'] and no_image(b,2)['local']
assert not no_image(b,3,options=[nav('Home')])['local']
data=b.server.requests[0]
assert data['doel']==goal and len(b.progress.trail)==2
assert [entry['actie'] for entry in b.progress.trail]==['nav','nav']
assert [entry['keuze'] for entry in data['uitgevoerd']]==['Menu','Bibliotheek']
assert set(data['resultaatcontrole']['waarnemingen'])=={'1','2','3'}
b.close()
print('Opening path • verified ordered prefix, intact goal, 2 receipts, 38 invalidations and no local completion')
