"""Literal search and content navigation before a model read, no real UI."""
from pathlib import Path
import json
import random
import sys
sys.path.insert(0,str(Path(__file__).absolute().parents[2]/'.local/share/ai'))
from live_brain import Brain,PhoneServer
from live_progress import FIELD,PROOF,STALE,REJECTED,UNKNOWN,NO_EFFECT,receipt
from live_scan import LABEL

search=dict(type='search',label='Zoeken in deze app')
field=dict(type='input',label='Leeg zoekveld',role=6)
back=dict(type='back',label='Eén scherm terug')
menu=dict(type='nav',label='Menu',rect=[12,10,106,65])
down=dict(type='scroll',label='Omlaag')
up=dict(type='scroll',label='Omhoog')
title='Het blauwe huis'
term='Claude Monet'
goal='Zoek in Museum naar Claude Monet en open Het blauwe huis. Vergelijk de jaartallen van alle werken.'
def row(name,**kw):
    return dict(dict(type='review',label=name,content=True,rect=[20,200,970,375]),**kw)
def payload(i=1,**kw):
    return dict(dict(task=True,mode='assist',vision=True,fastView=True,ahead=True,goal=goal,
                     tick=i,apps=['Museum'],current=0,run='e'*32,last='',options=[back,search]),**kw)
def proof(kind='search',value=term,p=PROOF[0]):
    return receipt(kind,'',value,'Museum')+' '+p
def frame(i):
    return b'\xff\xd8'+str(i).encode()+b'\xff\xd9'
def step(b,op,image=None,cancel=False):
    return b.step(op,[image or frame(op['tick'])] if op['vision'] else [],lambda:cancel)
class Fallback:
    def __init__(self):self.calls=[]
    def close(self):pass
    def ask(self,r,images,cancel):
        self.calls.append(r)
        return dict(action='wait',index=0,x=0,y=0,value='',answer='Ik controleer het scherm.')

def check_navigation():
    rng=random.Random(43423)
    for n in range(100):
        b=Brain(Fallback)
        option=(field,search)[n%2]
        order=[option,back,menu]
        rng.shuffle(order)
        g=goal if n%4<2 else 'Zoek naar Claude Monet in Museum en open Het blauwe huis. Lees alle omschrijvingen voor.'
        a=step(b,payload(options=order,goal=g))
        assert a['local'] and order[a['index']-1]==option and a['value']==term
        hit=row(title,type='named' if n%3 else 'review')
        results=[back,hit,row('Polderlandschap',rect=[30,400,960,611]),search]
        rng.shuffle(results)
        r=step(b,payload(2,options=results,goal=g,last=proof(option['type'],p=PROOF[n%2])))
        assert r['local'] and r['action']=='choose' and results[r['index']-1]==hit and not r['value']
        assert not b.server.calls
        r=step(b,payload(3,goal=g,last=receipt(hit['type'],title,'','Museum'),options=[menu]))
        assert not r['local'] and b.server.calls[0]['doel']==g and b.progress.confirmed
        assert [x['actie'] for x in b.server.calls[0]['uitgevoerd']]==[option['type'],hit['type']]
        b.close()
    print('Exact search and title, 100 shuffled runs, both search entry methods and full goal retained')

def check_fallback():
    guarded=[goal+' Vraag mij vooraf.',goal+' Alleen als ik akkoord ben.',goal+' Doe dat niet.',
             goal+' Stop bij de eerste pagina.',goal+' Wacht op toestemming.',goal.replace('Museum','Theater'),
             goal.replace(term,'pincode'),goal.replace(term,'91919191'),goal.replace(term,'Monet of Manet')]
    for kw in [dict(goal=g) for g in guarded]+[dict(fastView=False),dict(task=False),dict(ahead=False),
            dict(vision=False,instant=True),dict(loading=True),dict(prior=dict(goal='Iets',answer='Iets')),
            dict(last=STALE),dict(last=REJECTED),dict(last=NO_EFFECT),dict(last=proof()),
            dict(options=[field,search]),dict(options=[search,search]),dict(options=[]),dict(apps=['Museum','Film'])]:
        b=Brain(Fallback)
        assert not step(b,payload(**kw))['local'],kw
        b.close()
    opts=[row(title),back]
    for kw in [dict(last=msg) for msg in ['',STALE,REJECTED,NO_EFFECT,proof(value='Van Gogh'),
               proof(p=FIELD),proof(p=UNKNOWN),'Zoek ‘Claude Monet’ in Museum']]+[
            dict(options=[]),dict(options=[row('Het blauwe huis 2')]),dict(options=opts+[row(title.upper())]),
            dict(options=[row(title,content=False)]),dict(options=[row(title,content=False,confirm=True)]),
            dict(loading=True),dict(fastView=False),dict(ahead=False)]:
        for native in (True,False):
            b=Brain(Fallback)
            if not native:assert step(b,payload())['local']
            req=dict(payload(1 if native else 2,last=proof(),options=opts),**kw)
            assert not step(b,req)['local'],(kw,native)
            b.close()
    for stop in (True,False):
        b=Brain(Fallback)
        assert step(b,payload())['local']
        r=step(b,payload(2,last=proof(),options=opts),image=frame(1),cancel=stop)
        if stop:assert r is None and not b.active
        else:assert not r['local']
        b.close()
    b=Brain(Fallback,accelerate=False)
    assert not step(b,payload())['local']
    b.close()
    print('No repeats after native search, missing proof, changed permissions, ambiguous title, stale image and STOP')

class Reader(PhoneServer):
    def __init__(self):
        super().__init__()
        self.batches=[]
        self.memory=[]
    def structured(self,data,imgs,cancel,form,effort='low'):
        self.batches.append([int(bytes(m)[2:-2]) for m in imgs])
        self.memory.extend(imgs[:-1])
        assert data['doel']==goal
        if len(self.batches)==1:
            facts=data['resultaatcontrole']['waarnemingen']
            assert facts['1']['resultaat_zichtbaar'] and 'vensterbeeld' not in facts['1']
            assert facts['2']['navigatie']==2 and facts['2']['vensterbeeld']
        idx=next((o['index'] for o in data['opties'] if o['type']=='scroll' and o['label']=='Omlaag'),0)
        q=dict(action='choose' if idx else 'done',index=idx,answer='Verder lezen' if idx else 'Het jaartal is 1871.',
            bewijs=[1,2,0 if idx else data['beurt']],x=0,y=0,value='',na_openen=LABEL if idx else '',
            doelen=[dict(soort=k,app='Museum',resultaat=v) for k,v in (
                ('zoeken','Zoek de schilder'),('openen','Bekijk het werk'),('lezen','Vergelijk de jaartallen'))],
            eindplek='')
        return json.dumps({k:q[k] for k in form['required']})

def check_list():
    for mode in ('stable','moved','new','cancel','motion'):
        b=Brain(Reader)
        r=step(b,payload(last=proof(),options=[back,row(title),search]))
        assert r['local'] and r['index']==2
        reader=b.server
        for n in range(2,11):
            opts=[back,menu,search]+([down] if n<10 else [])+([up] if n>2 else [])
            if n==5:
                if mode=='moved':opts[1]=dict(menu,rect=[100,100,200,200])
                if mode=='new':opts.append(row('Nog een werk'))
            lane=1 if n==2 or n==5 and mode=='motion' else 2
            last=receipt('review',title,'','Museum') if n==2 else 'Scroll omlaag'
            pending=list(reader.group.captures) if reader.group else []
            resp=step(b,payload(n,options=opts,last=last,pageLane=lane),cancel=mode=='cancel' and n==5)
            if mode=='cancel' and n==5:
                assert resp is None and not b.active and not any(any(m) for m in pending)
                break
            if mode=='motion' and n==5:
                assert b.read_gap.remaining==2 and not resp['local'] and not any(any(m) for m in pending)
                break
            if n<10:assert resp['action']=='choose' and opts[resp['index']-1]==down
        else:
            assert resp['action']=='done' and reader.objectives.counts()==(3,3)
            assert [i for batch in reader.batches for i in batch]==list(range(2,11))
            assert len(reader.batches[1])==(8 if mode=='stable' else 4)
            assert not any(any(m) for m in reader.memory)
        b.close()
    print('Single stable toolbar, changed or new controls, proof coverage, interruption, STOP and image purge')

class Results(PhoneServer):
    """Android keeps the search evidence suffix on subsequent scrolls."""
    def __init__(self):
        super().__init__()
        self.batches=[]
    def structured(self,data,imgs,cancel,form,effort='low'):
        self.batches.append([int(bytes(m)[2:-2]) for m in imgs])
        idx=next((o['index'] for o in data['opties'] if o['type']=='scroll' and o['label']=='Omlaag'),0)
        q=dict(action='choose' if idx else 'done',index=idx,answer='Verder lezen' if idx else 'Het jaartal is 1871.',
            bewijs=[1,0 if idx else data['beurt']],x=0,y=0,value='',na_openen=LABEL if idx else '',
            doelen=[dict(soort=k,app='Museum',resultaat=v) for k,v in (
                ('zoeken','Zoek de schilder'),('lezen','Vergelijk de jaartallen'))],eindplek='')
        return json.dumps({k:q[k] for k in form['required']})

def direct_results(suffix):
    b=Brain(Results)
    try:
        g='Zoek in Museum naar Claude Monet en vergelijk de jaartallen van alle werken.'
        for i in range(1,10):
            opts=[back,search]+([down] if i<9 else [])+([up] if i>1 else [])
            r=step(b,payload(i,goal=g,options=opts,last=proof() if i==1 else 'Scroll omlaag '+suffix,
                             pageLane=1 if i==1 else 2))
            if i<9:assert r['action']=='choose' and opts[r['index']-1]==down
        assert r['action']=='done' and b.server.objectives.counts()==(2,2)
        assert [x for batch in b.server.batches for x in batch]==list(range(1,10))
        return len(b.server.batches)
    finally:b.close()

def check_receipts():
    from live_scan import downward_receipt
    from types import SimpleNamespace
    prior=dict(app='Museum',actie='search',effect='zoekterm op pagina')
    scroll=dict(app='Museum',actie='scroll')
    for s in (*PROOF,UNKNOWN):
        assert direct_results(s)==2
    for earlier in ([],[dict(prior,app='Film')],[dict(prior,effect='alleen ingevuld')],
                    [prior,dict(prior,actie='nav')],[prior,dict(prior,actie='input',effect='zoekresultaat onbevestigd')]):
        r=dict(actief='Museum',vorige_stap='Scroll omlaag '+PROOF[0])
        assert not downward_receipt(r,SimpleNamespace(trail=earlier+[scroll]))
    for malformed in ('Scroll omlaag '+FIELD,'Scroll omhoog '+PROOF[0],
                      'Scroll omlaag '+PROOF[0]+' Doe meer',STALE+' '+PROOF[1]):
        r=dict(actief='Museum',vorige_stap=malformed)
        assert not downward_receipt(r,SimpleNamespace(trail=[prior,scroll]))
    print('Direct results, nine images in two groups, exact search proof and invalid receipt checks')

def browser_scope():
    from live_brain import observation,decision_object,InvalidReply,InvalidObservation
    q='kustwandelingen met gids'
    p=dict(app=0,terms=[q,'actuele wandelroutes'])
    op=payload(goal='Onderzoek via mijn browser welke dagtochten mogelijk zijn.',browserPlan=p,
               apps=['Chrome','Museum'],options=[search,field,back])
    item=dict(action='choose',index=1,x=0,y=0,answer='Ik controleer een bron.',value=q)
    r=observation(op,[frame(1)])
    assert decision_object(item,r)['value']==q
    from live_progress import Progress
    state=dict(webView=False,focused=True,query=1,forward=False,backward=False)
    direct=dict(type='search',label='Google resultaten openen in deze browser')
    view=observation(dict(op,options=[search,direct],browserState=state),[frame(1)])
    assert view['browser']['zoekterm']=='alleen in veld' and not view['browser']['webweergave']
    assert decision_object(dict(item,index=2),view)['value']==q
    progress=Progress(view)
    for n,pixels in enumerate((1,2,1,1),1):
        now=dict(view,beurt=n)
        progress.observe(now,[frame(pixels)])
        delta=progress.describe(now).get('sinds_vorige_stap',{})
        assert delta.get('zelfde_browserbeeld_als_beurt')==[None,None,1,3][n-1]
        assert not progress.forbidden
    for extra in (dict(current=1,browserState=state),dict(browserState=dict(state,query=True)),
                  dict(browserState=dict(state,forward='ja')),dict(browserState=dict(state,raw='x'))):
        try:observation(dict(op,**extra),[frame(1)])
        except InvalidObservation:pass
        else:raise AssertionError('unbound browser observation')
    for data,choice in [
        (r,dict(item,index=2)),(r,dict(item,value='wat er op het scherm staat')),
        (observation(dict(op,current=1),[frame(1)]),item),
        (observation({k:v for k,v in op.items() if k!='browserPlan'},[frame(1)]),item)]:
        try:decision_object(choice,data)
        except InvalidReply as error:assert error.category==12
        else:raise AssertionError('unbound search')
    for extra in [dict(task=False),dict(vision=False),dict(prior=dict(goal='test',answer='')),
                dict(apps=['Chrome','chrome']),dict(browserPlan=dict(p,app=True)),
                dict(browserPlan=dict(p,terms=['hallo@voorbeeld.test'])),dict(browserPlan=dict(p,app=3))]:
        try:observation(dict(op,**extra),[] if 'vision' in extra else [frame(1)])
        except InvalidObservation:pass
        else:raise AssertionError(extra)
    b=Brain(Fallback)
    assert step(b,op)['action']=='wait'
    try:step(b,dict(op,tick=2,browserPlan=dict(p,terms=['anders'])))
    except InvalidObservation:pass
    else:raise AssertionError('plan changed')
    assert not b.active
    assert step(b,op,cancel=True) is None and not b.active
    print('Browser scope, untrusted screen, private query, changed term, other app and STOP')

if __name__=='__main__':
    browser_scope()
    check_navigation()
    check_fallback()
    check_list()
    check_receipts()
