"""Synthetic interaction intelligence and evidence checks (no real phone or model)."""
import sys,json,random
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import live_brain as live
from live_progress import Progress,receipt,STALE,REJECTED,NO_EFFECT,FIELD,PROOF
from live_supervisor import Task
from live_objectives import Objectives
from live_route import OPENED

def option(index,kind,label,**extra):return dict(index=index,type=kind,label=label,**extra)
def screen(tick=1,goal='Zoek in Atlas de juiste pagina',app='Atlas',apps=None,options=(),**extra):
    return dict(doel=goal,modus='Bedienen',beurt=tick,actief=app,gekozen_apps=apps or [app],beeld=False,vorige_stap='',opties=list(options),**extra)
def choice(index):return dict(action='choose',index=index,x=0,y=0,value='',answer='Volgende stap')
def observe(task,p,r):p.observe(r);task.observe(r,p)

from live_guidance import Guide,signature,MAX_SCREENS
r=screen(options=[option(1,'nav','Menu'),option(2,'nav','Help'),option(3,'review','Private synthetic row')])
g=Guide();p=Progress(r);g.observe(r,p)
assert signature(r)==signature(dict(r,opties=list(reversed(r['opties']))))
assert 'Private synthetic row' not in repr(g.screens)
for i in range(100):g.observe(dict(r,zichtbaar=[str(i)]),p)
assert len(g.screens)==MAX_SCREENS

r=screen(options=[option(1,'nav','Menu')]);g=Guide();p=Progress(r)
p.observe(r);g.observe(r,p);p.remember(r,choice(1));g.remember(r,choice(1))
a=signature(r);s=dict(r,beurt=2,vorige_stap='Tik op ‘Menu’',opties=[option(1,'nav','Overzicht')])
p.observe(s);g.observe(s,p);assert g.edges[(a,('nav','Menu'))]==signature(s)

g.remember(s,choice(1));p.remember(s,choice(1));t=dict(s,beurt=3,vorige_stap=NO_EFFECT)
p.observe(t);g.observe(t,p);assert g.failed[(signature(s),('nav','Overzicht'))]==1
assert (signature(s),('nav','Overzicht')) not in g.edges

g=Guide();p=Progress(r);p.observe(r);g.observe(r,p);p.remember(r,choice(1));g.remember(r,choice(1))
loading=dict(s,bezig_met_laden=True);p.observe(loading);g.observe(loading,p);assert not g.edges

g=Guide();g.current=signature(r);g.edges[(g.current,('nav','Menu'))]=signature(s);g.remember(r,choice(1))
g.observe(dict(r,vorige_stap=REJECTED),SimpleNamespace(confirmed=False,change='rejected'))
assert not g.edges and g.failed

g.current=signature(r);g.remember(r,choice(1));g.observe(s,SimpleNamespace(confirmed=True,change=''))
assert not g.failed and g.edges

r2=dict(r,opties=[option(2,'nav','Menu'),option(1,'nav','Help')]);g.current=signature(r2);g.edges[(g.current,('nav','Menu'))]=signature(s)
assert g.alternatives(r2,SimpleNamespace(forbidden=set()))==[dict(index=2,route='bezocht'),dict(index=1,route='onbekend')]
assert g.alternatives(r2,SimpleNamespace(forbidden={2}))==[dict(index=1,route='onbekend')]

g=Guide();g.observe(r,SimpleNamespace(confirmed=False,change=''));g.observe(s,SimpleNamespace(confirmed=False,change=''))
g.edges[(signature(r),('nav','Menu'))]=signature(s)
for i in range(MAX_SCREENS):g.observe(dict(r,zichtbaar=[str(i)]),SimpleNamespace(confirmed=False,change=''))
assert not g.edges and len(g.screens)==MAX_SCREENS

g=Guide();v=dict(r,beeld=True);a=SimpleNamespace(last_frame=(b'x'*32,),confirmed=False,change='');g.observe(v,a);first=g.current
a.last_frame=(b'y'*32,);g.observe(v,a);assert first!=g.current and len(g.screens)==2

assert not g.alternatives(dict(v,modus='Meekijken'),SimpleNamespace(forbidden=set()))
assert not g.alternatives(dict(v,bezig_met_laden=True),SimpleNamespace(forbidden=set()))

g=Guide();g.current=signature(r);dest=signature(s);end=signature(dict(s,opties=[option(1,'nav','Details')]))
g.edges[(g.current,('nav','Menu'))]=dest;g.edges[(dest,('nav','Overzicht'))]=end
assert g.path(r,SimpleNamespace(forbidden=set()),lambda x:x==end)==dict(index=1,stappen=2)
assert g.path(r,SimpleNamespace(forbidden={1}),lambda x:x==end) is None

task=Task(screen(goal='Tik op Details'));g.current=signature(r);g.screens[g.current]=2
hint=g.describe(r,SimpleNamespace(forbidden=set(),change=''),task)
assert hint['bekende_route']==dict(index=1,stappen=2) and 'routegeheugen' in hint

class Fake:
    def __init__(self):self.seen=[]
    def ask(self,r,images,cancel):self.seen.append(r);return choice(1)
    def close(self):pass
b=live.Brain(Fake,accelerate=False)
wire=dict(run='a'*32,tick=1,goal='Tik op Menu',apps=['Atlas'],current=0,mode='assist',vision=False,task=True,last='',options=[dict(type='nav',label='Menu')])
assert b.step(wire,[],lambda:False)['index']==1
assert b.guide is not None
b.close();assert b.guide is None

assert 'geen toestemming' in live.RULES and 'routegeheugen' in live.RULES

g=Guide();g.observe(r,SimpleNamespace(confirmed=False,change=''));g.observe(v,a);g.forget_images()
assert list(g.screens)==[signature(r)] and g.current is None and not g.pending

g=Guide();target=Task(screen(goal='Tik op Maan'))
x=screen(goal='Tik op Maan',options=[option(1,'named','Maan',bevestiging=True)])
g.current=signature(x);assert g.describe(x,SimpleNamespace(forbidden=set(),change=''),target)['letterlijke_doelknop']==1
assert not g.exact(dict(x,opties=x['opties']+[option(2,'review','Maan')]),SimpleNamespace(forbidden=set()),target)

assert g.duplicates(screen(options=[option(1,'nav','Menu'),option(2,'review','menu'),option(3,'nav','Help')]))==[[1,2]]

assert g.icons(screen(options=[option(1,'review','Pictogram'),option(2,'nav','Menu')]))==[1]

x=screen(options=[option(1,'review','Maan',inhoud=True),option(2,'review','Keuze',bevestiging=True),option(3,'named','Meer',inhoud=True)])
assert g.content(x,SimpleNamespace(forbidden={3}))==[1]

x=screen(options=[option(1,'search','Zoeken in deze app'),option(2,'input','Leeg zoekveld',rol='leeg veld met focus'),option(3,'nav','Zoeken')])
assert g.search_options(x,SimpleNamespace(forbidden={3}))==[dict(index=1,soort='appzoeken'),dict(index=2,soort='veld',focus=True)]

task=Task(screen(goal='Vergelijk Atlas en Noord. Eindig in Atlas.',apps=['Atlas','Noord']));task.open=['Noord']
x=screen(app='Atlas',apps=['Atlas','Noord'],options=[option(1,'app','Noord')]);g.current=signature(x)
assert g.describe(x,SimpleNamespace(forbidden=set(),change=''),task)['open_bronapps']==[1]

x=screen(options=[option(1,'nav','Menu')],paginakoppen=['Details']);g.current=signature(x)
assert g.describe(x,SimpleNamespace(forbidden=set(),change=''),task)['bevestigde_paginatitels']==['Details']

assert g.describe(dict(x,modus='Meekijken'),SimpleNamespace(forbidden=set(),change=''),task)=={}

x=screen(options=[option(1,'scroll','Omlaag'),option(2,'scroll','Omhoog')]);g.current=signature(x)
assert g.describe(x,SimpleNamespace(forbidden={2},change='',missing=['Maan']),Task(x))['scrollmogelijkheden']==[1]

assert all(k in live.RULES for k in ('gelijke_labels','naamloze_pictogrammen','zoekmogelijkheden','open_bronapps','bevestigde_paginatitels'))

x=screen(goal='Zoek naar Maan',options=[option(1,'input','Leeg zoekveld')]);p=Progress(x);task=Task(x)
observe(task,p,x);p.remember(x,dict(choice(1),value='Maan'));task.assess(x,dict(choice(1),value='Maan'),p,'',None)
y=dict(x,beurt=2,vorige_stap='Vul ‘Maan’ in het lege zoekveld in '+FIELD,zichtbaar=['Maan']);observe(task,p,y)
assert not task.lookup_at and task.search_pending

task.lookup_at=1;task.visual_lookup=True;observe(task,p,y)
assert not task.lookup_at and not task.visual_lookup

from live_progress import UNKNOWN
z=dict(y,beurt=3,vorige_stap='Wacht op de app '+UNKNOWN,zichtbaar=['Maan'])
observe(task,p,z);assert not task.lookup_at

o=Objectives();o.typed=True;x=screen(options=[],paginakoppen=['Details']);o.observe(x)
assert o.facts[1]['zichtbaar']==['Details']
assert o.supports(dict(app='Atlas',soort='lezen'),1)

x=screen(options=[option(1,'named','Maan'),option(2,'review','Private synthetic content')]);o.observe(x)
assert o.facts[1]['zichtbaar']==['Maan']

g=Guide();g.remember(x,choice(1));assert g.pending is None
g.current=signature(x);g.remember(dict(x,bezig_met_laden=True),choice(1));assert g.pending is None
g.remember(x,choice(True));assert g.pending is None

x=screen(options=[option(1,'nav','Menu',bevestiging=True)]);g=Guide();g.current=signature(x);g.remember(x,choice(1));assert not g.pending

for typ in ('search','input'):
    x=screen(options=[option(1,typ,'Zoeken')]);g.current=signature(x);g.remember(x,choice(1));assert not g.pending

x=screen(options=[option(1,'app','Noord')],apps=['Atlas','Noord']);g=Guide();g.current=signature(x)
dest=signature(screen(app='Noord'));g.edges[(g.current,('app','Noord'))]=dest
assert g.path(x,SimpleNamespace(forbidden=set()),lambda p:p==dest) is None

task=Task(screen(goal='Tik op Details'));task.limits.rules=[{'synthetic':'constraint'}]
g=Guide();g.current=signature(r);end=signature(dict(r,opties=[option(1,'nav','Details')]))
g.edges[(g.current,('nav','Menu'))]=end
assert 'bekende_route' not in g.describe(r,SimpleNamespace(forbidden=set(),change=''),task)

g=Guide();g.current=signature(r);g.remember(r,choice(1))
g.observe(dict(r,beeld=True),SimpleNamespace(confirmed=True,change='',last_frame=None));assert not g.edges

g=Guide();g.current=signature(r);key=(g.current,('nav','Menu'));g.edges[key]=signature(s);g.remember(r,choice(1))
g.observe(dict(r,vorige_stap=STALE),SimpleNamespace(confirmed=False,change='stale'));assert key not in g.edges

x=screen(options=[option(1,'nav','Menu'),option(2,'review','Menu')]);g.current=signature(x);g.remember(x,choice(1));assert not g.pending

x=screen(options=[option(1,'search','Zoeken',bevestiging=True),option(2,'input','Leeg zoekveld')])
assert g.search_options(x,SimpleNamespace(forbidden=set()))==[dict(index=2,soort='veld',focus=False)]

x=screen(options=[option(1,'nav','Zoekresultaten')]);x.update(beeld=True,vorige_stap='test '+UNKNOWN)
o=Objectives();o.typed=True;o.observe(x);o.facts[1]['zoekactie']=1
assert not o.supports(dict(app='Atlas',soort='zoeken'),1)

o=Objectives();o.typed=True;x=screen();o.observe(x);o.facts[1]['zoekactie']=1
y=dict(x,beurt=2,vorige_stap=STALE);o.observe(y);o.receipt(y,SimpleNamespace(confirmed=False,change='stale',trail=[]));assert 'zoekactie' not in o.facts[2]

o=Objectives();o.typed=True;x=screen();o.observe(x);o.facts[1]['navigatie']=1
y=dict(x,beurt=2,vorige_stap=REJECTED);o.observe(y);o.receipt(y,SimpleNamespace(confirmed=False,change='reject',trail=[]));assert 'navigatie' not in o.facts[2]

assert Task(screen(goal='Please tap on the button Menu.')).target=='menu'
assert not Task(screen(goal="Don't tap Menu")).target

assert Task(screen(goal='Please search for the Moon')).search
assert Task(screen(goal='Look up the weather')).search
assert not Task(screen(goal='Find the search field')).search

assert Task(screen(goal='Open the first search result')).require_detail
assert not Task(screen(goal='Show the search results')).require_detail

task=Task(screen(goal='Show me where the search button is'));assert task.point and not task.search

assert Task(screen(goal='Compare Atlas and Noord',apps=['Atlas','Noord'])).required==['Atlas','Noord']
assert not Task(screen(goal='Compare Atlas or Noord',apps=['Atlas','Noord'])).required

assert Task(screen(goal='Compare Atlas and Noord. Finish in Atlas.',apps=['Atlas','Noord'])).finish=='Atlas'
