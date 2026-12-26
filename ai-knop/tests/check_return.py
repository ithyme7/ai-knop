"""Conditional return to a shuffled list. Real supervisor, model fixture."""
import sys,json,time,itertools,statistics
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import live_brain as live
import live_return as route
from live_progress import receipt,REJECTED,NO_EFFECT,STALE
goal='Vergelijk de titels in de Gids aan de hand van de gegevens. Open de detailpagina van de winnaar.'
names=['Lage wolken','Saffier','Koraal','De vuurtoren']
def entries(vals):
    return [dict(type='review',label=t,content=True,rect=[48,30+i*130,940,140+i*130])
            for i,t in enumerate(vals)]
back=dict(type='back',label='Eén scherm terug')
other=dict(type='app',label='Archief')
nav=dict(type='nav',label='Info')
class Sim(live.PhoneServer):
    calls=0
    skip=False
    def structured(self,r,images,cancel,schema,effort='low'):
        self.calls+=1
        i=r['beurt']
        if i==1:
            assert 'teruglijst' not in r
            opt=next(o for o in r['opties'] if o['label']==names[0])
            d=dict(action='browse',index=opt['index'],x=0,y=0,answer='Gegevens controleren',
                doelen=[dict(resultaat='Titels vergelijken',app='Gids',soort='lezen'),
                        dict(resultaat='De juiste detailpagina openen',app='Gids',soort='openen')],
                eindplek='Gids',bewijs=[0,0])
        elif i==2:
            d=dict(action='choose',index=1,x=0,y=0,answer='Terug naar de titels.',bewijs=[0,0])
        else:
            d=dict(action='wait',index=0,x=0,y=0,answer='Controle van een nieuwe versie.',bewijs=[0,0])
        if 'na_openen' in schema['properties']:
            d['na_openen']=''
            if i==2 and r.get('teruglijst') and not self.skip:
                labels=r['teruglijst']
                assert names[0] not in labels.values()
                d['na_openen']=next(code for code,label in labels.items() if label==names[2])
        if 'value' in schema['properties']:d['value']=''
        return json.dumps(d)
def send(b,i,items,last,g=goal,stop=False,**kw):
    op=dict(run='a'*32,goal=g,mode='assist',vision=True,fastView=True,task=True,apps=['Gids','Archief'],
            ahead=True,current=0,options=items,tick=i,last=last)
    op.update(kw)
    return b.step(op,[bytes([i])],lambda:stop)
def prepare(order=names,expect=True,g=goal,last=None,skip=False,detail=None):
    b=live.Brain(Sim)
    a=send(b,1,entries(order)+[back,other],'',g)
    assert a['action']=='choose' and not a['local'] and order[a['index']-1]==names[0],a
    b.server.skip=skip
    if detail is None:detail=[back,other]
    a=send(b,2,detail,last if last is not None else receipt('review',names[0],'','Gids'),g)
    assert (isinstance(b.server.ahead,route.AfterBack))==expect,(a,g,b.server.ahead)
    return b

clock=[]
for before in itertools.permutations(names):
    for after in itertools.permutations(names):
        b=prepare(before)
        opts=[nav]+entries(after)+[back,other]
        t=time.perf_counter_ns()
        a=send(b,3,opts,'Eén scherm terug')
        clock.append((time.perf_counter_ns()-t)/1e6)
        assert a['local'] and a['action']=='choose' and a['browse'] is True,a
        assert opts[a['index']-1]['label']==names[2] and not a['value']
        assert b.server.calls==2 and b.server.ahead is None and b.server.listing is None
        assert 'vensterbeeld' not in b.server.observed.facts[3]
        # An alternative is never itself a finish, even if its title is right.
        next_=send(b,4,[back,other],receipt('review',names[2],'','Gids'))
        assert not next_['local'] and b.server.calls==3
        b.close()
print('Return •',len(clock),'list orders, scoped, one fewer model call, median %.4f ms, p95 %.4f ms'%(statistics.median(clock),sorted(clock)[int(.95*len(clock))]))
reject=0
for last in [REJECTED,STALE,NO_EFFECT,'','Tik op iets anders']:
    prepare(last=last,expect=False).close()
    reject+=1
for suffix in [' Doe dit niet automatisch.', ' Klik niet op titels.', ' Wacht na teruggaan.', ' Bekijk alleen het startscherm.',
               ' Open het eerste resultaat.', ' Schrijf daarna een notitie.']:
    prepare(expect=False,g=goal+suffix).close()
    reject+=1
for kw in (dict(skip=True),dict(detail=[back,other,*entries(names)]),dict(detail=[back,back,other])):
    prepare(expect=False,**kw).close()
    reject+=1
for change in [dict(last=STALE),dict(last=NO_EFFECT),dict(last=REJECTED),dict(current=1),dict(last=''),
      dict(fastView=False),dict(ahead=False),dict(loading=True),dict(items=entries(names+['Etna'])),
      dict(items=entries(names+[names[2]])),dict(items=entries(names+[names[2].lower()])),
      dict(items=entries(names[:-1])),dict(items=entries(names[:-1]+['Etna'])),
      dict(items=entries(names)+[dict(type='review',label='Onbekend')]),
      dict(items=entries(names)+[dict(type='review',label='Pictogram')]),
      dict(items=entries(names)+[dict(type='input',label='Leeg zoekveld')]),
      dict(items=entries(names)+[dict(type='nav',label=names[2])]),
      dict(items=[dict(o,content=(i!=2)) for i,o in enumerate(entries(names))]),
      dict(items=[dict(o,content=False) for o in entries(names)])]:
    b=prepare()
    data=dict(items=entries(names),last='Eén scherm terug');data.update(change)
    a=send(b,3,**data)
    assert not a['local'] and a['action']!='choose',(change,a)
    assert b.server.ahead is None
    b.close()
    reject+=1
b=prepare();assert send(b,3,entries(names),'Eén scherm terug',stop=True) is None
assert b.server is None
print('Return •',reject,'scope and stale rejections, STOP, no blind index and no automatic completion')

# Android adds a fixed search action even to a passive list. It must not
# act as a row, block a verified return or authorize editing.
search=dict(type='search',label='Zoeken in deze app')
group_goal='Open de detailpagina van elk van de vier titels in Gids. Vergelijk de jaartallen en geef het oudste werk.'
class Compare(live.PhoneServer):
    early=False
    def __init__(self):
        super().__init__()
        self.calls=[]
    def structured(self,r,images,cancel,schema,effort='low'):
        tick=r['beurt']
        self.calls.append(tick)
        complete=tick==8 or self.early and tick==2
        data=dict(action='done' if complete else 'wait',answer='Ik controleer de werken.',index=0,x=0,y=0,
                  value='',na_openen='',bewijs=[tick if complete else 0])
        if 'doelen' in schema['properties']:
            data.update(doelen=[dict(resultaat='Vergelijk alle vier titels',app='Gids',soort='lezen')],eindplek='')
        if tick==1:
            data.update(action='browse',index=next(o['index'] for o in r['opties'] if o['label']==names[0]))
        if not complete and tick in (2,4,6) and r.get('teruglijst'):
            left=r['teruglijst']
            assert set(left.values())==set(names[tick//2:])
            code=next(k for k,v in left.items() if v==names[tick//2])
            data.update(action='choose',index=next(o['index'] for o in r['opties'] if o['type']=='back'),
                        na_openen=code)
        return json.dumps({k:data[k] for k in schema['required']})

def compare_step(b,tick,order,**kw):
    detail=tick%2==0
    opts=([search,back] if detail else [search,*entries(order),back])
    last=receipt('review',names[tick//2-1],'','Gids') if detail else '' if tick==1 else 'Eén scherm terug'
    data=dict(items=opts,last=last,g=group_goal,apps=['Gids'])
    data.update(kw)
    return send(b,tick,**data)

def compare_lists():
    import random
    rng=random.Random(831)
    order=names.copy()
    for _ in range(100):
        b=live.Brain(Compare)
        for t in range(1,9):
            rng.shuffle(order)
            res=compare_step(b,t,order)
            assert b.details.remaining()==4-t//2
            assert res['local']==(t in (3,5,7))
            if t%2:
                assert res['action']=='choose' and order[res['index']-2]==names[t//2]
            elif t<8:
                assert res['action']=='choose' and res['index']==2
            else:
                assert res['action']=='done' and b.server.calls==[1,2,4,6,8]
        b.close()
        assert b.details is None
    b=live.Brain(Compare)
    compare_step(b,1,names)
    b.server.early=True
    assert compare_step(b,2,names)['action']=='wait' and b.details.remaining()==3
    assert b.task.outstanding & 16
    b.close()
    for kw in [dict(last=STALE),dict(last=NO_EFFECT),dict(last=REJECTED),dict(items=[search,*entries(names),back])]:
        b=live.Brain(Compare)
        compare_step(b,1,names)
        compare_step(b,2,names,**kw)
        assert b.details.remaining()==4
        b.close()
    b=live.Brain(Compare)
    compare_step(b,1,names)
    assert compare_step(b,2,names,loading=True)['action']=='wait' and b.details.remaining()==4
    compare_step(b,3,names,items=[search,back],last='Wacht op de app')
    assert b.details.remaining()==3
    b.reconnect()
    assert b.details.remaining()==4
    b.close()
    for kw in [dict(items=entries(names)+[search,search]),dict(fastView=False),dict(last=STALE),
               dict(items=[*entries(names),dict(type='input',label='Leeg zoekveld')]),
               dict(items=entries(names[1:]+['Vervangen'])),dict(items=entries(names+[names[0]]))]:
        b=live.Brain(Compare)
        for t in range(1,5):compare_step(b,t,names)
        assert not compare_step(b,5,names,**kw)['local']
        b.close()
    b=live.Brain(Compare)
    for t in range(1,7):compare_step(b,t,names)
    assert compare_step(b,7,names,stop=True) is None and b.details is None and not b.active
    print('100 four-detail tasks in five model decisions each, early done, loading, wrong list, reconnect and STOP')
compare_lists()

