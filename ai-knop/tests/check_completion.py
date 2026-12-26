"""Vary wording, button order, service outages and loading across the same goal.

Only synthesized controls and a deterministic decision provider. A correct
result is checked against the state of the fake phone, not against its answer.
"""
from pathlib import Path
import sys,time,itertools
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import live_brain as live
from live_route import OPENED
from live_progress import FIELD,PROOF,REJECTED,STALE,NO_EFFECT,UNKNOWN,receipt
from live_supervisor import status
from live_objectives import Objectives
def nav(name):
    return dict(type='nav',label=name)
def move(index,value=''):
    return dict(action='choose',index=index,x=0,y=0,value=value,answer='ik ga verder')
def done(text='Gevonden.'):
    return status('done',text,'')
def ask(reason='route'):
    return status('ask','Nu ben jij aan zet. Tik zelf op de knop.',reason)
class Script(live.Server):
    replies=[]
    def ask(self,r,images,cancel):
        a=Script.replies.pop(0)
        if isinstance(a,Exception):raise a
        return dict(a)
class Trial:
    def __init__(self,goal,answers,vision=False):
        self.b=live.Brain(Script,accelerate=False)
        self.op=dict(run='d'*32,goal=goal,apps=['Atlas'],mode='assist',vision=vision,task=True,current=0)
        Script.replies=list(answers)
        self.terminal=False
    def step(self,action,options,last='',**more):
        assert not self.terminal
        tick=self.b.tick+1
        op=dict(self.op,tick=tick,last=last,options=options)
        op.update(more)
        r=self.b.step(op,[b'frame'+bytes([tick])] if op['vision'] else [],lambda:False)
        if action!=r['action']:raise AssertionError((action,r,self.op['goal'],tick,self.b.task.notes))
        if r['action']=='done':
            self.terminal=True
            assert not Script.replies
        return r
goals=['Zoek een schilderij op van Vincent van Gogh','Vind een foto van een appelboom',
    'Zoek een dier dat goed kan zwemmen in Atlas','Open de galerij en zoek een afbeelding',
    'Ik wil een artikel over wolken opzoeken','Wil je voor mij een bibliotheek vinden?',
    'Open Atlas, zoek naar bergen','Kun je het interieur van een vuurtoren opzoeken?',
    'Zoek in Atlas naar een uitkijktoren','Vind een foto van een rode tram',
    'Zoek naar een broek die past bij het weer','Zoek op Atlas naar wandelpaden']
terms=['Vincent van Gogh','appelboom','een dier dat goed kan zwemmen','een afbeelding','wolken','bibliotheek',
       'bergen','interieur van een vuurtoren','uitkijktoren','rode tram','broek die past bij het weer','wandelpaden']
home=[nav('Zoeken'),nav('Help')]
empty=[dict(type='input',label='Leeg zoekveld')]
content=[dict(type='review',label='Een dag in de bergen',content=True,rect=[25,100,900,450])]
choices=[done(),ask(),done('Nu ben jij aan zet. Typ zelf de zoekterm.'),live.InvalidSelection(),live.TemporaryFailure()]
def main():
    before=time.monotonic();n=0
    for goal,first,reverse in itertools.product(goals,choices,(False,True)):
        idx=2 if reverse else 1
        public=home[::-1] if reverse else home
        value=terms[goals.index(goal)]
        assert value in goal
        job=Trial(goal,[first,move(idx),done(),move(1,value),done(),done()])
        reply=job.step('wait',public,OPENED)
        assert not job.b.task.lookup_at and reply['reason'] in ('herstel','verbinding')
        assert job.step('choose',public,'Wacht op de app')['index']==idx
        job.step('wait',empty,receipt('nav','Zoeken','','Atlas'))
        assert job.b.task.search_pending['Atlas']=='veld'
        assert job.step('choose',empty,'Wacht op de app')['value']==value
        job.step('wait',[nav('Menu')],receipt('input','Leeg zoekveld',value,'Atlas')+' '+FIELD)
        assert job.b.task.search_pending['Atlas']=='invoer'
        job.step('done',[nav('Zoekresultaten')],'Wacht op de app '+PROOF[0])
        assert job.terminal and job.b.task.lookup_at==6
        n+=1
    print('OK •',n,'completion journeys with 12 phrasings, 5 premature or failed first calls, 2 layouts, %.2f s'%(time.monotonic()-before))
    goal='Vind een foto van bergen'
    j=Trial(goal,[done(),done(),done()],vision=True)
    j.step('wait',home,OPENED)
    j.step('wait',[nav('Zoeken')],'Vul ‘bergen’ in het lege zoekveld in '+FIELD)
    j.step('done',content,'Wacht op de app '+UNKNOWN)
    j=Trial(goal,[done(),done()],vision=True)
    j.step('wait',[],OPENED,loading=True)
    j.step('done',[], 'Zoek ‘bergen’ in Atlas '+UNKNOWN)
    j=Trial('Zoek het boek ‘Vuursteen’ in Atlas',[done()])
    j.step('done',[nav('Bibliotheek')],seen=['Vuursteen'])
    j=Trial(goal,[done(),done()])
    j.step('inspect',home,OPENED,canInspect=True)
    j.step('done',content,vision=True)
    for problem in (REJECTED,STALE,NO_EFFECT):
        j=Trial(goal,[move(1),done(),done()])
        j.step('choose',home)
        j.step('wait',home,problem)
        j.step('done',[nav('Zoekresultaten')],'Wacht op de app '+PROOF[1])
    j=Trial('Open Atlas en controleer de details',[done(),done()])
    j.step('wait',home,OPENED,loading=True)
    assert j.b.diagnostics()[0]&512
    j.step('done',[nav('Details')],'Wacht op de app')
    for why in ('toegang','veiligheid'):
        j=Trial(goal,[ask(why)])
        assert j.step('ask',home,OPENED,canInspect=True).get('reason')==why
    j=Trial('Tik op Zoeken',[move(1),done()])
    j.step('choose',home)
    j.step('done',empty,receipt('nav','Zoeken','','Atlas'))
    j=Trial('Waar zit de zoekknop?',[done()])
    j.step('done',home)
    j=Trial('Open het eerste resultaat',[done('Nu ben jij aan zet. Tik zelf op het resultaat.')])
    j.step('wait',home,OPENED)
    j=Trial('Lees de huidige tekst',[done('Nu ben jij aan zet. Tik zelf op het resultaat.')])
    j.step('wait',home,OPENED)
    j=Trial('Waar zit de zoekknop?',[done('Tik op Zoeken om het veld te tonen.')])
    j.step('done',home,OPENED)
    facts=Objectives();facts.typed=True
    facts.observe(dict(actief='Atlas',vorige_stap='',beurt=1,opties=[],beeld=True,bezig_met_laden=True))
    assert not facts.supports(dict(app='Atlas',soort='lezen'),1)
    print('OK • empty vs useful images, literal targets, no loading proof, real refusals, scoped image request and action-specific completion')
if __name__=='__main__':main()
