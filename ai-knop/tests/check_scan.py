"""Model-requested visual groups, tested over the real mobile supervisor."""
from pathlib import Path
import math,sys,json
sys.path.insert(0,str(Path(__file__).absolute().parents[2]/'.local/share/ai'))
import live_brain as live, live_scan as scan
from live_progress import STALE,REJECTED,NO_EFFECT
goal='Welke combinatie van activiteiten op dit scherm duurt samen het kortst? Bekijk alle beschikbare paren.'
def frame(i):return b'\xff\xd8'+str(i).encode()+b'\xff\xd9'
def op(k,n=10,**kw):
    opts=[dict(type='scroll',label='Omlaag')] if k<n else []
    if k>1:opts.append(dict(type='scroll',label='Omhoog'))
    opts.append(dict(type='nav',label='Menu'))
    return dict(dict(run='c'*32,tick=k,mode='assist',task=True,vision=True,instant=False,fastView=True,ahead=True,
            pageLane=1 if k==1 else 2,goal=goal,apps=['Gids'],current=0,options=opts,
            last='Scroll omlaag' if k>1 else ''),**kw)
class Agent(live.PhoneServer):
    def __init__(self):
        super().__init__();self.calls=[];self.memory=[]
        self.kind='lezen';self.request=True;self.stopped=False;self.click=False
    def structured(self,data,imgs,cancel,form,effort='low'):
        i=data['beurt'];d=form['properties']
        self.calls.append([bytes(b) for b in imgs])
        if len(imgs)>1:
            self.memory.extend(imgs[:-1])
            assert data['schermdelen']['volgorde']==list(range(i-len(imgs)+1,i+1))
        else:assert 'schermdelen' not in data
        down=scan.down(data);nav=next((x['index'] for x in data['opties'] if x['type']=='nav'),0)
        use=bool(down and 'na_openen' in d and scan.LABEL in d['na_openen']['enum'] and self.request)
        if use:assert 'Lees verder' in data['vervolgstap']
        q=dict(action='choose' if down else 'done',index=down or 0,answer='Verder lezen' if down else 'De kortste is pad A.',
            bewijs=[0 if down else i],x=0,y=0)
        if self.click and len(imgs)>1:q.update(action='choose',index=nav,bewijs=[0])
        if 'na_openen' in d:
            target=getattr(self,'target',scan.LABEL) if use else ''
            assert target in d['na_openen']['enum']
            q['na_openen']=target
        if 'value' in d:q['value']=''
        if 'doelen' in d:q.update(doelen=[dict(soort=self.kind,app='Gids',resultaat='Bepaal kortste paar')],eindplek='')
        return json.dumps(q)
def go(b,k,n=10,**kw):return b.step(op(k,n,**kw),[frame(k)],lambda:False)
for extra in (' Stop alvast.', ' Maximaal 1 scherm.', ' Pauzeer bij een foto.', ' Na één beweging.'):
    assert not scan.permitted(live.observation(op(1,goal=goal+extra),[frame(1)]))
for output in ('Antwoord met alleen getallen.', 'Reageer alleen met de naam.', 'ANTWOORD ALLEEN MET JSON'):
    question=goal+' '+output
    request=live.observation(op(1,goal=question),[frame(1)])
    assert scan.permitted(request) and request['doel']==question
    for limit in (' Lees alleen de inleiding.', ' Stop bij de grens.', ' Scroll één keer.', ' Niet bewegen.'):
        assert scan.motion_limited(goal+limit+' '+output)
for clause in ('Antwoord alleen met wat in beeld is.', 'Antwoord met alleen de zichtbare inhoud.',
               'Reageer met alleen de eerste rij.', 'Antwoord met alleen tekst en klik dan op Menu.',
               'Antwoord alleen met een getal. Stop na één scherm.', 'Antwoord met alleen getallen en wacht.',
               'Antwoord met alleen het totaal, zonder verder te scrollen.', 'Lees alleen paragraaf A.'):
    assert scan.motion_limited(goal+' '+clause)
# A requested read length is a ceiling. Check each observation and
# return all confirmed views once, even when reaching the end early.
for target,limit in scan.BOUNDS.items():
    for chrome,end in ((False,14),(True,14),(False,3)):
        agent=Agent();agent.target=target;b=live.Brain(lambda:agent)
        try:
            for i in range(1,end+1):
                options=op(i,end)['options']
                response=go(b,i,end,options=options if chrome else options[:-1])
                assert response['action']==('done' if i==end else 'choose')
            bound=min(limit,scan.MAX_VIEWS) if chrome else limit
            assert len(agent.calls)==1+math.ceil((end-1)/bound)
            assert all(len(batch)<=bound for batch in agent.calls)
            assert [x for batch in agent.calls for x in batch]==[frame(i) for i in range(1,end+1)]
            assert not any(any(m) for m in agent.memory)
        finally:b.close()
total=calls=0
for n in range(2,30):
    agent=Agent();b=live.Brain(lambda:agent)
    try:
        for i in range(1,n+1):
            t=go(b,i,n)
            assert t['action']==('done' if i==n else 'choose'),(n,i,t)
            if t['action']=='choose':assert t['index']==1
            if t['local']:assert i>1 and i<n
        assert [x for batch in agent.calls for x in batch]==[frame(i) for i in range(1,n+1)]
        assert len(agent.calls)==1+math.ceil((n-1)/4),(n,agent.calls)
        assert not any(any(m) for m in agent.memory)
        total+=n;calls+=len(agent.calls)
    finally:b.close()
print('Forward reading •',total,'observations in 28 ordinary tasks,',calls,'simulated model calls; exact image order and purge')
count=rounds=0
for n in (2,3,5,6,8,9,10,14,16,17,18,23,26,29,39):
    agent=Agent();b=live.Brain(lambda:agent)
    try:
        for i in range(1,n+1):
            t=go(b,i,n,options=op(i,n)['options'][:-1])
            assert t['action']==('done' if i==n else 'choose'),(n,i,t)
            assert t['action']!='choose' or t['index']==1
            if t['local']:assert i>1 and i<n
        assert [x for batch in agent.calls for x in batch]==[frame(i) for i in range(1,n+1)]
        assert all(len(batch)<=8 for batch in agent.calls)
        assert len(agent.calls)==1+math.ceil((n-1)/8),(n,agent.calls)
        assert not any(any(m) for m in agent.memory)
        count+=n;rounds+=len(agent.calls)
    finally:b.close()
for when in (2,4,5,7,9):
    agent=Agent();b=live.Brain(lambda:agent)
    try:
        for i in range(1,max(when,5)+1):
            t=go(b,i,20,options=op(i,20)['options'] if i>=when else op(i,20)['options'][:-1])
        assert len(agent.calls[1])==max(4,when-1)
        assert not any(any(m) for m in agent.memory)
    finally:b.close()
print('Scroll only •',count,'observations with independent coverage checks and',rounds,'simulated decisions')
for change in (dict(pageLane=1),dict(last=STALE),dict(last=NO_EFFECT),dict(last=REJECTED),dict(last=''),
               dict(loading=True),dict(ahead=False),dict(options=[dict(type='scroll',label='Omlaag')]*2)):
    a=Agent();b=live.Brain(lambda:a)
    go(b,1);go(b,2);buf=a.group.captures[0]
    t=go(b,3,**change)
    assert not t['local'] and not any(buf),change
    if change.get('loading') or change.get('last')!=None or 'pageLane' in change or 'ahead' in change:
        assert len(a.calls[-1])==1
    b.close()
for mode in ('stop','expired','single','refused','click','no_proof','scope','view','late','absent'):
    a=Agent();b=live.Brain(lambda:a)
    if mode=='single':a.request=False
    if mode=='refused':a.kind='openen'
    if mode=='click':a.click=True
    go(b,1)
    if mode in ('single','refused'):
        assert not go(b,2)['local']
    else:
        assert go(b,2)['local'];buf=a.group.captures[0]
        if mode=='stop':assert b.step(op(3),[frame(3)],lambda:True) is None
        if mode=='expired':
            b.until=0
            try:go(b,3);raise AssertionError()
            except live.LiveError:pass
        if mode=='no_proof':
            assert not b.step(op(3),[frame(2)],lambda:False)['local'] and len(a.calls[-1])==1
        if mode in ('scope','view','late'):
            try:go(b,3,**{'scope':dict(apps=['Anders']),'view':dict(fastView=False),'late':dict(pageLane=True)}[mode]);raise AssertionError()
            except live.LiveError:pass
        if mode=='absent':
            p=op(3);p.pop('pageLane')
            assert not b.step(p,[frame(3)],lambda:False)['local'] and len(a.calls[-1])==1
        if mode=='click':
            t=go(b,3,3);assert t['action']=='wait' and t['index']==0,t
        assert not any(buf)
    b.close()
for extra in ('Scrol eenmaal.','Tik op de eerste.','Lees alleen dit scherm.', 'Stop bij de knop.','Wacht totdat ik ja zeg.', 'Niet omlaag.'):
    a=Agent();b=live.Brain(lambda:a)
    go(b,1,goal=goal+' '+extra)
    assert not a.group or not a.group.next
    b.close()
print('Visual scope • STOP, latency, duplicate scenes, missing movement, conditional commands and no tap from a group OK')

def lines(n):
    return [[20,90,550,140,1,'Meetpunt'],[120,300,740,330,0,'Aantal %04d'%n]]
class ReadoutAgent(Agent):
    def __init__(self):
        super().__init__()
        self.parts=[]
        self.fault=False
    def structured(self,data,imgs,cancel,form,effort='low'):
        order=data.get('schermdelen',{}).get('volgorde',[data['beurt']])
        if getattr(self,'duplicate',False) and data['beurt']==3:
            assert imgs==[frame(2)] and order==[3]
        else:assert imgs==[frame(i) for i in order]
        notes=data.get('schermdelen',{}).get('leesregels',[])
        for page in notes:
            assert set(page)=={'beurt','regels'}
            assert page['beurt'] in order[:-1]
            assert [list(row) for row in page['regels']]==lines(page['beurt'])
        self.parts.append((order,[part['beurt'] for part in notes]))
        if self.fault and len(imgs)>1:raise live.TemporaryFailure()
        return super().structured(data,imgs,cancel,form,effort)
for cap in range(2,9):
    a=ReadoutAgent();a.target='lees:'+str(cap)
    b=live.Brain(lambda:a)
    n=2+cap
    try:
        for i in range(1,n+1):
            kw=dict(options=op(i,n)['options'][:-1])
            if i!=4:kw.update(readout=lines(i))
            r=go(b,i,n,**kw)
            assert r['action']==('done' if i==n else 'choose')
            if r.get('local'):assert i not in a.observed.excerpts
        assert a.parts[1]==(list(range(2,cap+2)),[i for i in range(2,cap+1) if i!=4])
        assert 4 not in a.observed.excerpts
        assert len(a.observed.excerpts)<=8 and len(a.observed.facts)<=32
        assert cap in a.observed.excerpts or cap==4
        b.factory=ReadoutAgent
        b.reconnect()
        history=b.server.observed
        assert history.excerpts and not b.server.group
        for i in history.excerpts:
            assert history.supports(dict(app='Gids',soort='lezen'),i)
            for k in ('openen','zoeken','invoeren'):
                assert not history.supports(dict(app='Gids',soort=k),i)
            assert not history.supports(dict(app='Anders',soort='lezen'),i)
    finally:b.close()
for mode in ('stop','expired','stale','fault','missing_motion','no_change','wrong_click'):
    a=ReadoutAgent();a.target='lees:2'
    a.fault=mode=='fault'
    a.duplicate=mode=='no_change'
    a.click=mode=='wrong_click'
    b=live.Brain(lambda:a)
    try:
        go(b,1,readout=lines(1))
        assert go(b,2,readout=lines(2))['local']
        pending=a.group.captures
        image=pending[0]
        assert pending.readouts[0]['beurt']==2 and 2 not in a.observed.excerpts
        if mode=='expired':
            b.until=0
            try:go(b,3);raise AssertionError()
            except live.LiveError:pass
        elif mode=='stop':
            assert b.step(op(3),[frame(3)],lambda:True) is None
        else:
            kw={'stale':dict(last=STALE),'missing_motion':dict(pageLane=1)}.get(mode,{})
            b.factory=ReadoutAgent
            t=b.step(op(3,readout=lines(3),**kw),[frame(2 if mode=='no_change' else 3)],lambda:False)
            if mode in ('fault','wrong_click'):assert t['action']=='wait'
            else:assert not a.parts[-1][1]
            assert 2 not in b.server.observed.excerpts
        assert not pending.readouts and not pending and not any(image)
    finally:b.close()
print('Grouped text • exact row/frame association, gaps, cancellation, restart, failed delivery and no old actions')

