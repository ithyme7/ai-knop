"""Synthetic tests of task execution, evidence provenance and recovery."""
import sys
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
from live_progress import Progress,FIELD,UNKNOWN,PROOF,STALE,REJECTED,NO_EFFECT
from live_supervisor import Task,status
from live_objectives import Objectives,Incomplete
from live_guidance import Guide,signature
import live_brain as live

def option(index,kind,label,**extra):return dict(index=index,type=kind,label=label,**extra)
def screen(tick=1,goal='Zoek in Atlas naar Maan',app='Atlas',apps=None,options=(),**extra):
    return dict(doel=goal,modus='Bedienen',beurt=tick,actief=app,gekozen_apps=apps or [app],beeld=False,vorige_stap='',opties=list(options),**extra)
def choice(index,value=''):return dict(action='choose',index=index,x=0,y=0,value=value,answer='Verder')
def observe(task,p,r):p.observe(r);task.observe(r,p)
def step(task,p,r,i,value=''):
    c=choice(i,value);p.remember(r,c);return task.assess(r,c,p,'',None)
def expect_incomplete(fn):
    try:fn()
    except Incomplete:return
    raise AssertionError('Expected incomplete result')

from live_evidence import search_apps
assert search_apps('Zoek in Atlas naar Maan. Zoek in Noord naar Zon.',['Atlas','Noord'])==['Atlas','Noord']
assert search_apps('Zoek in Atlas naar Noord',['Atlas','Noord'])==['Atlas']
assert not search_apps('Welke zoekfunctie in Atlas?',['Atlas'])

assert search_apps('Search in the app Atlas for Moon and search in Noord for Sun',['Atlas','Noord'])==['Atlas','Noord']
assert not search_apps('Zoek in Atlas Pro naar maan',['Atlas'])

assert search_apps('Kun je zoek in Atlas naar Maan',['Atlas'])==['Atlas']
assert search_apps('Please search in Atlas for Moon',['Atlas'])==['Atlas']

assert Task(screen(goal='Zoek in Atlas naar Maan. Zoek in Noord naar Zon.',apps=['Atlas','Noord'])).search_apps==['Atlas','Noord']
assert not Task(screen(goal='Zoek naar Atlas',apps=['Atlas','Noord'])).search_apps

assert not Task(screen(goal='Zoek in Atlas naar Maan of zoek in Noord naar Zon',apps=['Atlas','Noord'])).search_apps
assert not Task(screen(goal='Search in Atlas for Moon if convenient',apps=['Atlas'])).search_apps

x=screen(goal='Zoek in Atlas naar Maan. Zoek in Noord naar Zon.',apps=['Atlas','Noord'],zichtbaar=['Maan']);task=Task(x);p=Progress(x);observe(task,p,x)
assert task.lookup_sources=={'Atlas':1}
y=dict(x,beurt=2,actief='Noord',zichtbaar=['Zon']);observe(task,p,y);assert task.lookup_sources=={'Atlas':1,'Noord':2}

task.lookup_visual_sources={'Noord'};task.forget_images();assert task.lookup_sources=={'Atlas':1}

task.lookup_sources={'Atlas':1,'Noord':2};task.lookup_visual_sources={'Noord'}
z=dict(y,beurt=3,vorige_stap=STALE);observe(task,p,z)
assert task.lookup_sources=={'Atlas':1} and not task.lookup_visual_sources

x=screen(apps=['Atlas','Noord'],options=[option(1,'input','Leeg zoekveld')]);p=Progress(x);task=Task(x);observe(task,p,x)
task.lookup_sources={'Atlas':1,'Noord':1};task.lookup_at=1
step(task,p,x,1,'Maan');y=dict(x,beurt=2,vorige_stap='Vul ‘Maan’ in het lege zoekveld in '+FIELD)
observe(task,p,y);assert task.lookup_sources=={'Noord':1}

x=screen(goal='Zoek in Atlas naar Maan. Zoek in Noord naar Zon.',apps=['Atlas','Noord'],zichtbaar=['Maan']);task=Task(x);p=Progress(x);observe(task,p,x)
assert task.search_missing==['Noord'] and task.outstanding&32
y=dict(x,beurt=2,actief='Noord',zichtbaar=['Zon']);observe(task,p,y)
assert not task.search_missing and not task.outstanding&32

x=screen(goal='Zoek in Atlas naar Maan. Zoek in Noord naar Zon. Schrijf in Notes.',apps=['Atlas','Noord','Notes'],app='Notes',options=[option(1,'write','Leeg tekstveld')]);task=Task(x);p=Progress(x)
observe(task,p,x);task.lookup_at=1;task.open=[]
assert task.assess(x,choice(1,'test'),p,'',None)['action']=='wait'

x=screen(goal='Zoek in Atlas naar Maan. Zoek in Noord naar Zon.',apps=['Atlas','Noord'],options=[option(1,'app','Noord')]);task=Task(x);p=Progress(x);observe(task,p,x)
g=Guide();g.current=signature(x);assert g.describe(x,p,task)['open_bronapps']==[1]

x=screen(goal='Zoek in Atlas naar Maan. Eindig in Noord.',apps=['Atlas','Noord'],options=[option(1,'app','Noord')]);task=Task(x);p=Progress(x);observe(task,p,x)
g=Guide();g.current=signature(x);assert 'eindapp_index' not in g.describe(x,p,task)

x=screen(goal='Zoek in Atlas naar Maan',apps=['Atlas','Noord'],app='Noord',zichtbaar=['Maan']);task=Task(x);p=Progress(x);observe(task,p,x)
assert not task.lookup_at and not task.lookup_sources and task.search_missing==['Atlas']

from live_evidence import search_terms
assert search_terms('Zoek in Atlas naar Maan. Zoek in Noord naar Zon.',['Atlas','Noord'])=={'Atlas':'maan','Noord':'zon'}
assert search_terms('Zoek in Atlas naar Maan. Zoek in Atlas naar Zon.',['Atlas'])=={'Atlas':''}

x=screen(goal='Zoek in Atlas naar Maan. Zoek in Noord naar Zon.',apps=['Atlas','Noord'],app='Noord',zichtbaar=['Maan'])
task=Task(x);p=Progress(x);observe(task,p,x);assert not task.lookup_sources
y=dict(x,beurt=2,zichtbaar=['Zon']);observe(task,p,y);assert task.lookup_sources=={'Noord':2}

x=screen(goal='Vergelijk Atlas en Noord',apps=['Atlas','Noord'],paginakoppen=['Details']);task=Task(x);p=Progress(x);observe(task,p,x)
assert task.sources=={'Atlas':1} and task.open==['Noord']

x=screen(zichtbaar=['Maan']);x['beeld']=True;task=Task(x);p=Progress(x);p.observe(x,[b'frame']);task.observe(x,p)
assert task.lookup_at==1 and not task.visual_lookup
task.forget_images();assert task.lookup_sources=={'Atlas':1}

x=screen(options=[option(1,'input','Leeg zoekveld')],zichtbaar=['Maan']);task=Task(x);p=Progress(x);observe(task,p,x);assert task.lookup_at
step(task,p,x,1,'Maan');y=dict(x,beurt=2,bezig_met_laden=True,vorige_stap='Vul ‘Maan’ in het lege zoekveld in '+UNKNOWN)
observe(task,p,y);assert not task.lookup_at and not task.lookup_sources and task.search_pending

x=screen(goal='Zoek in Atlas naar Maan. Zoek in Noord naar Zon.',apps=['Atlas','Noord'],options=[option(1,'nav','Zoekresultaten')]);task=Task(x);p=Progress(x);observe(task,p,x)
assert not task.lookup_sources and task.search_missing==['Atlas','Noord']

x=screen(paginakoppen=['Maan']);task=Task(x);p=Progress(x);observe(task,p,x);assert task.lookup_sources=={'Atlas':1}

for goal in ('Tik op ‘Maan’.','Tap the button "Maan".','Druk op de knop Maan.'):
    assert Task(screen(goal=goal)).target=='maan',goal

x=screen(goal='Tik op Menu',options=[option(1,'nav','Menu'),option(2,'review','Menu')]);task=Task(x);p=Progress(x);observe(task,p,x)
step(task,p,x,1);y=dict(x,beurt=2,vorige_stap='Tik op ‘Menu’');observe(task,p,y);assert not task.clicked

assert not Task(screen(goal='Search for Moon if convenient.')).search
assert not Task(screen(goal='Tap Menu unless blocked.')).target
assert Task(screen(goal='Search for Moon. Do not send anything.')).search

assert not Task(screen(goal='Zoek naar Maan. Eindig niet in Noord.',apps=['Atlas','Noord'])).finish
assert Task(screen(goal='Zoek naar Maan. Open geen instellingen. Eindig in Noord.',apps=['Atlas','Noord'])).finish=='Noord'

o=Objectives();x=screen(options=[option(1,'nav','Details')],paginakoppen=['Overzicht']);o.observe(x)
assert o.facts[1]['paginakoppen']==['Overzicht'] and 'Details' in o.facts[1]['zichtbaar']

o=Objectives();x=screen();o.observe(x);assert not o.supports(dict(app='Atlas'),1)

o=Objectives();x=screen();o.observe(x);o.receipt(x,SimpleNamespace(confirmed=False,change='',trail=[dict(app='Noord',actie='search',effect='zoekterm op pagina')]))
assert 'zoekactie' not in o.facts[1]

o=Objectives();x=screen();x['vorige_stap']=REJECTED;o.observe(x);o.receipt(x,SimpleNamespace(confirmed=True,change='',trail=[dict(app='Atlas',actie='nav')]))
assert 'actie' not in o.facts[1]

o=Objectives();x=screen();x['vorige_stap']=STALE+' '+PROOF[0];o.observe(x);o.receipt(x,SimpleNamespace(confirmed=False,change='',trail=[]))
assert not o.facts[1].get('resultaat_zichtbaar')

o=Objectives();o.typed=True;x=screen(options=[option(1,'nav','Menu')]);o.observe(x)
assert o.proof_issue(dict(app='Noord',soort='lezen'),1)=='andere_app'
assert o.proof_issue(dict(app='Atlas',soort='zoeken'),1)=='geen_zoekactie'
assert o.proof_issue(dict(app='Atlas',soort='lezen'),99)=='waarneming_ontbreekt'
assert o.proof_issue(dict(app='Atlas',soort='lezen'),1)==''

o.items=[dict(resultaat='Zoek Maan',app='Atlas',soort='zoeken')]
expect_incomplete(lambda:o.accept(x,dict(action='done',bewijs=[99])))
assert o.proof_issues==[dict(deeldoel=1,reden='waarneming_ontbreekt')]

data,_=o.prepare(x,live.response_schema(x));assert data['bewijscontrole']==o.proof_issues
o.accept(x,dict(action='wait',bewijs=[0]));assert 'bewijscontrole' not in o.prepare(x,live.response_schema(x))[0]

o=Objectives();o.facts={1:dict(app='Atlas',zichtbaar=[],vensterbeeld=True),2:dict(app='Noord',zichtbaar=['Menu'])};o.proofs=[1,2]
o.forget_images();assert o.proofs==[0,2] and o.proof_issues==[dict(deeldoel=1,reden='beeldcontext_verloren')]

o=Objectives();x=screen(options=[option(1,'nav','Menu')]);o.observe(x);o.proofs=[1]
y=dict(x,beurt=2,vorige_stap=STALE);o.observe(y)
assert o.proofs==[0] and o.proof_issues==[dict(deeldoel=1,reden='scherm_verouderd')]

o=Objectives();x=screen(apps=['Atlas','Noord'],options=[option(1,'app','Noord')]);o.observe(x)
o.items=[dict(app='Atlas',resultaat='a'),dict(app='Noord',resultaat='b')];o.proofs=[0,0]
assert o.prepare(x,live.response_schema(x))[0]['werkvoorraad']==dict(huidige_deeldoelen=[1],bronapp_indices=[1])

o=Objectives();x=screen(options=[option(1,'nav','Menu')]);o.observe(x)
expect_incomplete(lambda:o.accept(x,dict(action='wait',doelen=[dict(app='Atlas',resultaat='Lees menu')],eindplek='',bewijs=[True])))
assert not o.items and o.reformat
o.accept(x,dict(action='wait',doelen=[dict(app='Atlas',resultaat='Lees menu')],eindplek='',bewijs=[1]));assert o.counts()==(1,1)

x=screen(goal='Vergelijk Atlas en Noord. Eindig in Noord.',apps=['Atlas','Noord']);task=Task(x);p=Progress(x);observe(task,p,x);current=task.describe(x)
o=Objectives();o.observe(x);_,form=o.prepare(current,live.response_schema(x))
assert form['properties']['eindplek']['enum']==['Noord']

expect_incomplete(lambda:o.accept(current,dict(action='wait',doelen=[dict(app='Atlas',resultaat='Lees')],eindplek='Atlas',bewijs=[0])))
assert not o.items

o=Objectives();x=screen(apps=['Atlas','Noord'],options=[option(1,'review','Pictogram',bevestiging=True)]);o.observe(dict(x,zichtbaar=['Menu']))
o.items=[dict(app='Atlas',resultaat='Menu'),dict(app='Noord',resultaat='Lees')]
expect_incomplete(lambda:o.accept(x,dict(action='choose',index=1,bewijs=[1,0])))
assert o.review_streak==0

from live_progress import signature as progress_signature
x=screen(options=[option(1,'nav','Menu')],zichtbaar=['Maan'])
assert progress_signature(x)!=progress_signature(dict(x,zichtbaar=['Zon']))
assert progress_signature(x)!=progress_signature(dict(x,paginakoppen=['Details']))

assert progress_signature(x)!=progress_signature(dict(x,opties=[option(1,'nav','Menu',bevestiging=True)]))

p=Progress(x);p.visits=[('old','nav','Menu')];y=dict(x,beurt=2,vorige_stap=STALE);p.observe(y);assert not p.visits

p=Progress(x);p.observe(x);p.remember(x,choice(1));p.visits=[('old','nav','Menu')];p.visual_hops=[('old',)]
p.observe(dict(x,beurt=2,vorige_stap='Wacht op de app'));assert not p.visits and not p.visual_hops

p.last_frame=(b'old',);p.visual_hops=[('old',)];p.same_frame_failures[('old',)]=None;p.delta={'zelfde_vensterbeeld':True}
p.forget_images();assert p.last_frame is None and not p.visual_hops and not p.same_frame_failures and not p.delta

class Provider:
    def close(self):pass
b=live.Brain(Provider);b.server=Provider();b.task=Task(x);b.task.lookup_sources={'Atlas':1};b.task.lookup_visual_sources={'Atlas'}
b.reconnect();assert not b.task.lookup_sources;b.close()

x=screen(goal='Open het eerste resultaat.',options=[option(1,'named','Maan',inhoud=True)]);task=Task(x);p=Progress(x);observe(task,p,x);step(task,p,x,1)
y=dict(x,beurt=2,vorige_stap='Tik op ‘Maan’',opties=[option(1,'named','Maan',inhoud=True),option(2,'named','Zon',inhoud=True)])
observe(task,p,y);assert not task.open_detail and task.outstanding&16

x=screen(options=[option(1,'nav','Menu'),option(2,'nav','Help')]);task=Task(x);p=Progress(x);g=Guide();g.current=signature(x)
g.failed[(g.current,('nav','Menu'))]=1;p.change='Mislukte route'
assert g.describe(x,p,task)['onbekende_ingangen']==[2]
