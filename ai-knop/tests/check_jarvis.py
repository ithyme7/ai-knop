"""Verify independent terminal evidence and interruption with synthetic observations."""
import random,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
from live_brain import Brain,PhoneServer,LiveError
from live_progress import NO_EFFECT,STALE,REJECTED

class Recorder(PhoneServer):
    def __init__(self):
        super().__init__()
        self.calls=[]
    def ask(self,request,images,cancel):
        self.calls.append(request)
        return dict(action='wait',index=0,x=0,y=0,value='',answer='Ik controleer de huidige pagina.')
    def structured(self,*a,**kw):
        raise AssertionError('No model access in an offline test')

path='Open de Bibliotheek en ga daar naar Collecties. Stop zodra je de knop Meer opties ziet.'
entry='Open de Bibliotheek.'
def frame(goal,tick,labels,last='',vision=True,**kw):
    return dict(dict(run='c'*32,goal=goal,apps=['Reader'],current=0,tick=tick,task=True,mode='assist',
        last=last,instant=not vision,vision=vision,fastView=vision,ahead=True,
        options=[dict(label=k,type='nav') for k in labels]),**kw)
def step(b,f,image=None,stop=False):
    return b.step(f,[image or b'test'+bytes([f['tick']])] if f['vision'] else [],lambda:stop)
def tap(name):return 'Tik op ‘'+name+'’'
def chosen(f,r,name):
    assert r['action']=='choose' and r['local'] and f['options'][r['index']-1]['label']==name,(r,name)

rng=random.Random(310)
for vision in [False,True]:
    for at in (0,1,2):
        for run in range(50):
            b=Brain(Recorder)
            previous=''
            for i,target in enumerate(['Bibliotheek','Collecties','Meer opties']):
                opts=['Help','Kaart','Zoeken',target]
                if i==at and at<2:opts.append('Meer opties')
                rng.shuffle(opts)
                f=frame(path,i+1,opts,previous,vision)
                r=step(b,f)
                assert not b.server.calls
                if i==at:
                    assert r['action']=='done' and r['local'] and 'Meer opties' in r['answer']
                    assert len(b.progress.trail)==at
                    break
                chosen(f,r,target)
                previous=tap(target)
            b.close()
    for title in (True,False):
        b=Brain(Recorder)
        f=frame(entry,1,['Bibliotheek'],vision=vision)
        chosen(f,step(b,f),'Bibliotheek')
        f=frame(entry,2,['Help','Home','Bibliotheek'],tap('Bibliotheek'),vision)
        if title:f['routeTitles']=['Bibliotheek']
        r=step(b,f)
        if title:
            assert r['action']=='done' and r['local'] and 'paginatitel' in r['answer'] and not b.server.calls
        else:
            assert not r['local'] and r['action']=='wait'
            assert b.server.calls[0]['doel']==entry and b.progress.trail[-1]['keuze']=='Bibliotheek'
        b.close()
    for stop_at in range(3):
        b=Brain(Recorder)
        for t,(opts,last) in enumerate([(['Bibliotheek'],''),(['Collecties'],tap('Bibliotheek')),(['Meer opties'],tap('Collecties'))]):
            r=step(b,frame(path,t+1,opts,last,vision),stop=t==stop_at)
            if t==stop_at:
                assert r is None and b.route is None and b.server is None
                break

for change in [dict(fastView=False),dict(ahead=False),dict(last=STALE),dict(last=NO_EFFECT),dict(last=REJECTED),
               dict(last=''),dict(loading=True),dict(last=tap('Help')),dict(options=[dict(type='nav',label='Collecties')]*2)]:
    b=Brain(Recorder)
    f=frame(path,1,['Bibliotheek'])
    chosen(f,step(b,f),'Bibliotheek')
    f=frame(path,2,['Collecties'],tap('Bibliotheek'))
    f.update(change)
    assert not step(b,f)['local'] and len(b.server.calls)==1,change
    b.close()
for invalid in ([],['Help'],['Bibliotheek','Bibliotheek'],['Bibliotheek',None],['Onbekende app'],'Bibliotheek',{}):
    b=Brain(Recorder)
    try:step(b,frame(entry,1,['Bibliotheek'],routeTitles=invalid))
    except LiveError:pass
    else:raise AssertionError(invalid)
    b.close()
for invalid in ('Tik op Reader en kies Menu.','Open Menu en stop zodra je de knop Menu ziet.',
                'Open Bibliotheek en kies Collecties zonder te tikken.'):
    b=Brain(Recorder)
    assert not step(b,frame(invalid,1,['Menu','Bibliotheek']))['local']
    b.close()
print('OK | 300 shuffled routes with early and final markers, title, unexpected page, STOP, scope and stale receipts')
