"""Replanning on changing, synthetic Android frames. --model uses the real
Codex connection with invented UI only. Never starts an app or a tap."""
import json,secrets,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import live_brain as live
from live_progress import receipt,NO_EFFECT,STALE
from live_route import conditions,terminal

class Inspector:
    def __init__(self):
        self.worker=live.Server() if '--model' in sys.argv else None
        self.sent=[]
    def close(self):
        if self.worker:self.worker.close()
    def ask(self,r,images,cancel):
        assert not images
        self.sent.append(r)
        if self.worker:return self.worker.ask(r,images,cancel)
        return reply(r,want[0])

def reply(r,which):
    idx=0 if which in ('done','ask') else next(o['index'] for o in r['opties'] if o['label']==which)
    return live.decision(json.dumps(dict(index=idx,action='choose' if idx else which,
        value='',answer='Ik controleer het volgende scherm.',x=0,y=0)),r)

def denied(r,which):
    try:reply(r,which)
    except live.LiveError:return
    raise AssertionError('not denied: '+which)

def start(goal):
    global brain,base,n
    n=0
    brain=live.Brain(Inspector)
    base=dict(run=secrets.token_hex(16),goal=goal,mode='assist',vision=False,apps=['Leeszaal'],
              current=0,instant=True)

def step(last,names,*expected):
    global want,n
    want=expected
    n+=1
    options=[dict(type='scroll' if name in ('Omlaag','Omhoog') else 'nav',label=name) for name in names]
    tick=dict(base,tick=n,options=options,last=last)
    begin=time.monotonic()
    a=brain.step(tick,[],lambda:False)
    if a['action']=='choose':
        o=options[a['index']-1];got=o['label']
        ack=receipt(o['type'],got,'','Leeszaal')
    else:got=a['action'];ack=''
    print(n,got,'local' if a['local'] else 'model',round(1000*(time.monotonic()-begin)),'ms',flush=True)
    assert got in expected,(got,expected)
    return got,ack

for sentence in ['Stop zodra je Kaart en Details ziet.','Open Menu. Stop als Kaart en Details zichtbaar zijn.']:
    assert terminal(sentence)==('Kaart','Details')
    r=dict(doel=sentence,modus='Bedienen',opties=[dict(type='nav',index=i+1,label=x) for i,x in enumerate(['Details','Help','Kaart'])])
    protected=conditions(r)
    assert [o['type'] for o in protected['opties']]==['indicator','nav','indicator']
    denied(protected,'Kaart');denied(protected,'Details')
for sentence in ['Wacht op de app.','Stop zodra je Menu of Details ziet.','Stop als je niet Menu ziet.',
                 'Stop als je Vandaag en Vandaag ziet.','Stop zodra je een foto ziet.']:
    assert not terminal(sentence),sentence

g='Open de Bibliotheek en kies daarna Collecties. Stop zodra je Info ziet.'
start(g)
try:
    _,last=step('',['Help','Bibliotheek'],'Bibliotheek')
    assert not brain.server.sent
    # Either the menu or scrolling is plausible. Make the model's first
    # choice fail and reorder the same options. The next step must adapt.
    first,_=step(last,['Meer opties','Omlaag'],'Meer opties','Omlaag')
    r=brain.server.sent[-1]
    assert r['uitgevoerd'][0]['keuze']=='Bibliotheek' and r['nog_niet_zichtbaar']==['Info']
    denied(r,'done')
    second=({'Omlaag','Meer opties'}-{first}).pop()
    _,last=step(NO_EFFECT+' Kies een andere aanpak of vraag hulp.',['Omlaag','Meer opties'],second)
    r=brain.server.sent[-1]
    assert r['bijsturen'] and r['uitgevoerd'][-1]['effect']=='geen verandering'
    denied(r,first)
    assert [o['index'] for o in r['opties'] if o['label']==first][0] not in live.response_schema(r)['properties']['index']['enum']
    _,last=step(last,['Collecties','Startpagina'],'Collecties')
    step(last,['Info','Help'],'done')
    assert [v['keuze'] for v in brain.progress.trail]==['Bibliotheek',first,second,'Collecties']
    assert len(brain.server.sent)==2
finally:brain.close()
assert brain.progress is None and brain.server is None

start('Ik wil het uiterlijk van deze app aanpassen. Breng me naar de plek voor kleurinstellingen. Stop zodra je de knop Thema ziet.')
try:
    _,last=step('',['Bibliotheek','Menu','Zoeken'],'Menu')
    _,old=step(last,['Instellingen','Geschiedenis','Help'],'Instellingen')
    _,last=step(STALE+' Beoordeel dit scherm opnieuw.',['Bibliotheek','Meer opties'],'Meer opties')
    r=brain.server.sent[-1]
    assert len(r['uitgevoerd'])==1 and r['uitgevoerd'][0]['keuze']=='Menu' and r['bijsturen']
    _,last=step(last,['Info','Weergave','Taal'],'Weergave')
    step(last,['Thema','Details'],'done')
    assert [v['keuze'] for v in brain.progress.trail]==['Menu','Meer opties','Weergave']
finally:brain.close()

if '--model' not in sys.argv:
    # A model-chosen detour can reconnect to the explicit path. There is
    # still no pre-authorized click at a fixed index or screen position.
    for path in ('Omlaag','Meer opties'):
        start(g)
        _,last=step('',['Bibliotheek'],'Bibliotheek')
        _,last=step(last,['Startpagina',path],path)
        _,last=step(last,['Help','Collecties'],'Collecties')
        step(last,['Info'],'done')
        assert len(brain.server.sent)==1
        brain.close()
    start(g)
    _,last=step('',['Bibliotheek'],'Bibliotheek')
    step(last,['Help','Omlaag'],'Omlaag')
    assert brain.step(dict(base,tick=3,options=[],last='Scroll omlaag'),[],lambda:True) is None
    assert brain.progress is None
    start('Vind de openingstijden en stop zodra je Info ziet.')
    step('',['Help'],'Help')
    assert 'uitgevoerd' not in brain.server.sent[0]
    brain.close()
    start('Vind de uitleg over weergave.')
    last=''
    for i in range(2):
        _,last=step(last,['Menu','Meer opties'],'Menu')
        _,last=step(last,['Home','Taal'],'Home')
    step(last,['Meer opties','Menu'],'Meer opties')
    r=brain.server.sent[-1]
    assert 'twee keer' in r['bijsturen']
    denied(r,'Menu')
    brain.close()
print('Adaptive continuation, interrupted action, failed detour, evidence and isolation OK')
