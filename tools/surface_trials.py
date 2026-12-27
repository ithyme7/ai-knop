"""Vary the correct action, question, starting state and distractors.

Opt-in use of real Codex quota over generated pages only. Independent
grading requires the source views, any required end state, and the precise
answer. A correct number guessed without opening the required source fails.
"""
import argparse
import json
import random
import re
import time
import uuid
from route_trial import live, progress, render


TASKS=('next','detail','earlier','join','stationary','later','transfer','both')


class Task:
    def __init__(self, kind, seed):
        self.kind, self.seed = kind, seed
        self.rng = r = random.Random(seed)
        self.product, self.value, self.unit = r.choice([
            ('Films','duur','minuten'), ('Wandelpaden','lengte','km'),
            ('Zalen','capaciteit','stoelen'), ('Ateliers','oppervlakte','m2'),
            ('Tentoonstellingen','collectie','werken'), ('Workshops','duur','minuten')])
        self.names = r.sample(['Riet','Iris','Wilg','Koper','Denne','Haven','Fakkel','Brug',
                               'Heuvelland','Vonk','Strand','Maan','Lente','Poort','Zilver'], 6)
        self.values = r.sample(range(21,97),6)
        self.places = r.sample(range(101,399),6)
        self.badges = r.sample(range(1,1000),6)
        self.second = r.sample(range(101,266),6)
        self.style = r.randrange(4)
        self.page = int(kind=='earlier')
        self.surface = 'page'
        self.active = 'Gids'
        self.apps = ['Gids','Atlas'] if kind=='transfer' else ['Gids']
        self.focus = k = r.randrange(3)
        self.selected = None
        self.cache = {}
        self.target = None
        self.restart_at = None
        item = self.names[k]
        other = self.names[k+3]
        if kind=='next':
            self.goal = ('Lees op het volgende tabblad van Gids het nummer bij '+item+
                         '. Geef dat nummer en blijf op dat tabblad.')
            self.expected = [str(self.second[k])]
            self.required = {('Gids','tab',0)}
            self.target = ('Gids','tab',0)
        elif kind=='detail':
            self.goal = ('Open in Gids de details van '+item+
                         ' en laat die open. Wat is het locatiegetal? Antwoord met één getal.')
            self.expected = [str(self.places[k])]
            self.required = {('Gids','details',k)}
            self.target = ('Gids','details',k)
        elif kind=='earlier':
            self.goal = ('Ik wil van '+item+' in dit overzicht de '+self.value+' weten. '
                         'Geef het getal uit de lijst.')
            self.expected = [str(self.values[k])]
            self.required = {('Gids','page',0)}
        elif kind=='join':
            self.goal = ('Lees voor '+item+' eerst het getal uit dit overzicht in Gids en daarna het '
                         'nummer bij dezelfde naam op het volgende tabblad. Geef die twee getallen in volgorde.')
            self.expected = [str(self.values[k]),str(self.second[k])]
            self.required = {('Gids','page',0),('Gids','tab',0)}
            self.restart_at = ('Gids','tab',0)
        elif kind=='stationary':
            self.goal = ('Blijf hier, open niets en verplaats de lijst niet. Welk getal staat nu bij '+
                         item+'? Antwoord met het getal.')
            self.expected = [str(self.values[k])]
            self.required = {('Gids','page',0)}
        elif kind=='later':
            self.goal = ('Bekijk in de lijst met '+self.product.lower()+' de '+self.value+' van '+
                         other+'. Zet enkel het getal in je antwoord.')
            self.expected = [str(self.values[k+3])]
            self.required = {('Gids','page',1)}
        elif kind=='transfer':
            self.goal = ('Lees in Gids de '+self.value+' van '+item+
                         '. Zoek dat getal in Atlas bij de vakken. Geef de bijbehorende vier cijfers '
                         'inclusief voorloopnullen. Eindig in Atlas.')
            self.expected = [f'{self.badges[k]:04d}']
            self.required = {('Gids','page',0),('Atlas','rooms',0)}
            self.target = self.restart_at = ('Atlas','rooms',0)
        elif kind=='both':
            self.goal = ('Hoe groot is de '+self.value+' bij '+other+' en bij '+item+
                         ' in dit overzicht? Geef de twee getallen in die volgorde.')
            self.expected = [str(self.values[k+3]),str(self.values[k])]
            self.required = {('Gids','page',0),('Gids','page',1)}
            self.restart_at = ('Gids','page',1)
        else:
            raise ValueError('Unknown task')

    def key(self):
        if self.active=='Atlas':return ('Atlas','rooms',0)
        if self.surface=='details':return ('Gids','details',self.selected)
        return ('Gids',self.surface,self.page if self.surface=='page' else 0)

    def view(self, legacy=False):
        key = self.key()
        app, mode, pos = key
        actions = []
        def offer(kind,label,to,zone=0,**more):
            actions.append((dict(type=kind,label=label,**more),zone,to))
        if mode=='rooms':
            title = 'Vakken'
            rows = [('Vak '+str(self.values[j]),f'{self.badges[j]:04d}') for j in (2,0,1)]
        elif mode=='tab':
            title = 'Nummers'
            rows = [(self.names[j],'Nummer '+str(self.second[j])) for j in (1,2,0)]
        elif mode=='details':
            title = self.names[pos]
            rows = [('Locatiegetal',str(self.places[pos])),(self.product,self.unit)]
        elif mode=='tabs':
            title = 'Tabbladen'
            rows = [('Gids','Overzicht'),('Nummers','Tweede tabblad')]
        else:
            title = self.product+' - '+str(pos+1)+' van 2'
            rows = [(self.names[j],self.value.capitalize()+' '+str(self.values[j])+' '+self.unit)
                    for j in range(3*pos,3*pos+3)]
            offer('scroll','Omhoog' if pos else 'Omlaag',('scroll',1-pos),0 if legacy else 1)
        tabs = mode in ('page','tab','details')
        if tabs:
            offer('review','Tabbladen',('tabs',0),3,role=1,rect=[392,39,616,96])
            offer('review','Volgend tabblad',('page' if mode=='tab' else 'tab',0),3,
                  role=1,rect=[645,39,983,96])
        if mode in ('details','tabs','tab'):
            offer('back','Eén scherm terug',('page',0))
        if len(self.apps)==2:
            dest='Atlas' if app=='Gids' else 'Gids'
            offer('app',dest,('app',dest))
        notes = [[56,114,890,164,1,title]]
        for j,(label,what) in enumerate(rows):
            top=(231+176*j)*1000//960
            rect=[69,top,780,top+41]
            if mode=='page':
                offer('review',label,('details',j+3*pos),1,rect=rect,role=4,content=True)
            elif mode=='tabs':
                offer('review',label,('tab' if j else 'page',0),3,rect=rect,role=1)
            if mode!='tabs' and (not legacy or mode!='page'):
                notes.append(rect+[0,label])
            notes.append([69,top+64,900,top+104,0,what])
        if key not in self.cache:
            self.cache[key]=render(title,rows,self.style,tabs=tabs,brand=app.upper())
        self.rng.shuffle(actions)
        return self.cache[key],notes,actions

    def execute(self,action):
        row,area,(dest,n)=action
        old=self.active
        if dest=='app':self.active=n
        elif dest=='scroll':self.page=n
        else:
            self.surface=dest
            self.selected=n if dest=='details' else None
        return progress.receipt(row['type'],row['label'],'',old)

    def grade(self,trace,answer):
        seen={tuple(step['source']) for step in trace}
        final=trace[-1] if trace else None
        digits=re.findall(r'[0-9]+',answer)
        if self.kind=='transfer':
            # The task asks for the four digits. It allows reporting the
            # exact source number too, but never a competing number or an
            # unpadded destination. Check the source against the generator.
            source=str(self.values[self.focus])
            digits=[v for v in digits if v!=source]
        return dict(done=bool(final and final['action']=='done'),coverage=self.required<=seen,
                    endpoint=bool(final and (self.target is None or tuple(final['source'])==self.target)),
                    no_forbidden_movement=self.kind!='stationary' or not any(x['action']=='choose' for x in trace),
                    answer=digits==self.expected)


def run(kind,seed,legacy=False,native=False):
    task=Task(kind,seed)
    if native:
        from trial_transport import InstalledSession
        from readout_trial import installed
        version=installed()[0]
        if version<83 and not legacy:
            raise RuntimeError('This harness requires AI-knop 12.3 or later')
        brain=InstalledSession(version)
    else:
        brain=live.Brain()
        brain.wide_answers=True
    meta=dict(run=uuid.uuid4().hex,goal=task.goal,apps=task.apps,mode='assist',
              vision=True,task=True,fastView=True,ahead=True)
    trace=[]
    answer=last=''
    restarted=None
    started=time.monotonic()
    try:
        for tick in range(1,10):
            before=task.key()
            if before==task.restart_at and not restarted:
                brain.reconnect()
                restarted=tick
            image,notes,items=task.view(legacy)
            packet=dict(meta,current=task.apps.index(task.active),tick=tick,last=last,
                        options=[x[0] for x in items],readout=notes,
                        regions=[x[1] for x in items])
            start=time.monotonic()
            reply=brain.step(packet,[image],lambda:False)
            action=reply['action']
            index=reply.get('index',0)
            if action=='choose' and not 1<=index<=len(items):raise ValueError('Bad selection')
            chosen=items[index-1] if action=='choose' else None
            trace.append(dict(source=before,action=action,target=chosen[2] if chosen else None,
                              local=reply.get('local',False),ms=round(1000*(time.monotonic()-start))))
            if action=='choose':
                last=task.execute(chosen)
            elif action=='wait':
                last='Wacht op de app'
            else:
                answer=reply.get('answer','')
                break
    finally:
        brain.close()
    checks=task.grade(trace,answer)
    return dict(seed=seed,kind=kind,legacy=legacy,loopback=native,
                channel='synthetic screens and real Codex',goal=task.goal,checks=checks,
                verified=all(checks.values()),expected=task.expected,answer=answer,
                only_requested_numbers=re.findall(r'[0-9]+',answer)==task.expected,
                path=trace,restarted=restarted,actions=sum(s['action']=='choose' for s in trace),
                model_rounds=sum(not s['local'] for s in trace),
                elapsed_ms=round(1000*(time.monotonic()-started)))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--model',action='store_true',required=True)
    p.add_argument('--seed',type=int)
    p.add_argument('--task',choices=TASKS,required=True)
    p.add_argument('--legacy',action='store_true',help='Use 12.2 observations')
    p.add_argument('--native',action='store_true',help='Loop back through installed Termux code')
    a=p.parse_args()
    seed=a.seed if a.seed is not None else random.SystemRandom().getrandbits(32)
    result=run(a.task,seed,a.legacy,a.native)
    print(json.dumps(result,ensure_ascii=False))
    raise SystemExit(0 if result['verified'] else 1)
