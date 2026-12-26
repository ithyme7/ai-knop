"""End-to-end reader logic. Only synthetic frame IDs, no display, model or disk."""
import sys,json,random,math
from pathlib import Path
sys.path.insert(0,str(Path.home()/'.local/share/ai'))
import live_brain as live, live_pages as pages
from live_progress import STALE,REJECTED,NO_EFFECT
goal='Lees de hele tabel en bepaal welke zaal minstens zes stoelen heeft.'
for s in ('Vat deze hele pagina samen','Vat het artikel samen.','Lees de volledige webpagina en maak een overzicht.',
          'Vergelijk alle resultaten op deze pagina','Bekijk dit hele artikel','Analyseer deze tabel van boven tot onder',goal):
    assert pages.readable(s),s
for s in ('Wie zit er in deze app?', 'Vergelijk alle resultaten op deze pagina en tik op de eerste.',
          'Niet de hele tabel lezen','Lees de hele tabel zonder te scrollen',goal+' Bel me.',
          goal+' Open de eerste en bestel het.', goal+' Schrijf dit in notities.', 'Lees alleen deze zin',
          goal+' Maximaal 1 scherm.',goal+' Na één stap.',goal+' Maximaal 3 pagina’s.',goal+' Stop bij de eerste lege regel.',goal+' Wacht na twee schermen.',goal+' Swipe maximaal 3 keer.',
          'Vat deze hele pagina samen, alleen wat nu zichtbaar is.',goal+' Pauzeer bij een foto.',
          'Vat de hele pagina samenvoeging',goal+'x'*1300):
    assert not pages.readable(s),s
def pic(n):return b'\xff\xd8'+str(n).encode()+b'\xff\xd9'
def op(k=1,n=0,size=5,last='',**update):
    p=dict(run='a'*32,tick=k,mode='assist',vision=True,task=True,fastView=True,
           pageRead=True,instant=False,surface=1,movement=k>1,edge=True,current=0,
           apps=['Proef'],goal=goal,last=last,options=[{'type':'scroll','label':v} for v,ok in
                 [('Omhoog',n>0),('Omlaag',n+1<size)] if ok])
    p.update(update)
    return p
scan_ok=["Welke zaal in deze lijst is het goedkoopst voor minstens zes personen en wat kost die?","Wat is de beste keuze in deze tabel?","Hoeveel routes staan in dit overzicht?","Vergelijk deze opties op kleur en gewicht.","Bepaal het verschil tussen deze aanbiedingen.","Welke vlucht uit deze resultaten duurt het langst?","Wie heeft in deze lijst het hoogste aantal punten?","Wat kosten deze producten gemiddeld?","Controleer de som in deze tabel.","Welke van deze keuzes scoort het meest op bereik?","Wat is de sterkste van deze opties?","Welke dieren staan in alle rijen van deze tabel?"]
scan_avoid=["Hoeveel tabbladen staan er op dit scherm?","Wat staat in deze lijst?","Welke van deze producten is geselecteerd?","Wat is er met de huidige lijst?","Vergelijk de prijzen op deze website.","Wat zie je in deze lijst in totaal?","Welke auto is het snelst?","Wat is de beste optie op mijn scherm?","Vergelijk de twee zichtbare opties in deze tabel.","Wat kost de eerste van deze producten gemiddeld?","Bepaal het totaal in deze tabel vanaf de middelste rij.","Welke van deze opties is het goedkoopst zonder te bewegen?","Welke titel in deze lijst is de beste? Open die.","Welke opties staan bovenaan deze lijst?","Waar staat de derde keuze in deze lijst?","Wat kost de goedkoopste van deze opties als je op de link klikt?","Hoeveel opties in deze lijst kan ik kiezen?","Vergelijk deze resultaten en ga terug.","Welke van deze keuzes is het minst geschikt? Wacht na drie stappen.","Wat kost de laatste van deze producten gemiddeld?","Hoeveel foto’s in deze lijst zijn er nu in beeld?","Bepaal de beste koop in deze lijst.","Wat staat in dit overzicht op de volgende pagina?"]
for q in scan_ok:
    assert pages.collection(q),q
    a=op(goal=q)
    assert pages.accepts(a,live.observation(a,[pic(0)]))
    for edit in (dict(pageRead=False),dict(task=False),dict(vision=False),dict(fastView=False),dict(surface=2),dict(apps=['Proef','Other']),dict(pageRead=1)):
        try:assert not pages.accepts(dict(a,**edit),live.observation(dict(a,**edit),[pic(0)]))
        except live.LiveError:pass
for q in scan_avoid:assert not pages.collection(q),q
print('Whole collection • 12 comparison or aggregate tasks, 23 bounded counterexamples, 84 altered requests rejected')
class Check:
    def __init__(self):
        self.items=[];self.bytes=[];self.closed=0;self.change=None
    def close(self):self.closed+=1
    def structured(self,req,frames,cancel,form,effort):
        assert self.instructions==pages.RULES and form==pages.FORM and not cancel()
        assert 'modus' not in req and set(req)=={'doel','schermdelen','slotverslag','gedeeltelijk','eerdere_delen','app'}
        assert 1<=len(frames)<=pages.MAX_PART
        ids=[int(f[2:-2]) for f in frames]
        self.items.append((ids,req))
        self.bytes.extend(list(frames))
        result=dict(bekeken=list(req['schermdelen']),leesbaar=True,resultaat='Alle delen bekeken.')
        if self.change is not None:self.change(result)
        return json.dumps(result)
def play(size,start,verify_last=False):
    x=Check();b=live.Brain(lambda:x);pos=start;last='';checks=0;seen=[];obs=0;reads=0
    try:
        for tick in range(1,111):
            edge=verify_last or pos+1<size or last=='Wacht op de app'
            p=op(tick,pos,size,last,movement=last.startswith('Scroll '),edge=edge)
            r=b.step(p,[pic(pos)],lambda:False)
            obs+=1
            if not r['local']:reads+=1
            if r['action']=='wait':
                assert not edge and checks==0
                checks+=1;last='Wacht op de app';continue
            seen.append(pos)
            if r['action']=='done':
                assert pos==size-1 and r['answer']=='Alle delen bekeken.'
                assert not b.reader.frames and not b.reader.notes and not b.reader.history
                assert not any(any(f) for f in x.bytes)
                break
            if r['action']=='ask':
                assert size>pages.MAX_PAGES or size==1 or start>=pages.MAX_PAGES
                assert not b.reader.frames and not b.reader.notes and not b.reader.history
                assert not any(any(f) for f in x.bytes)
                return obs,reads
            assert r['action']=='choose' and r['value']=='' and r['x']==r['y']==0
            d=p['options'][r['index']-1]['label']
            pos+=1 if d=='Omlaag' else -1
            assert 0<=pos<size
            last='Scroll '+d.lower()
        else:raise AssertionError(seen)
        assert seen==list(range(start,0,-1))+list(range(size))
        assert [i for batch,q in x.items for i in batch]==list(range(size))
        for i,(ids,q) in enumerate(x.items):
            assert q['schermdelen']==[z+1 for z in ids] and not q['gedeeltelijk']
            assert q['slotverslag']==(i+1==len(x.items)) and len(q['eerdere_delen'])==i
        assert reads==math.ceil(size/pages.MAX_PART)==len(x.items)
        check=b.step(op(tick+1,pos,size,STALE,movement=False,edge=False),[pic(pos)],lambda:False)
        assert check['action']=='wait' and check['local'] and not b.reader.rewind
        again=b.step(op(tick+2,pos,size,'Wacht op de app',movement=False),[pic(pos)],lambda:False)
        assert again['action']=='done' and again['local'] and len(x.items)==reads
        return obs,reads
    finally:
        b.close();assert x.closed==1
total=reads=0
for i in range(120):
    cnt=2+i%47
    a,m=play(cnt,i%min(cnt,13),bool(i%2))
    total+=a;reads+=m
print('Long pages • 120 runs,',total,'observations and',reads,'model batches (simulated), all ordered')
play(1,0);play(60,0);play(22,16)
assert play(48,47)==(96,6)
assert play(49,48)==(48,0)
for k in range(2,49):
    assert play(k,k-1)==(k*2,math.ceil(k/8))
for mode in ('loop','cancel'):
    a=Check();b=live.Brain(lambda:a)
    try:
        for i in range(4):
            q=op(i+1,8-i,10,'Scroll omhoog' if i else '')
            r=b.step(q,[pic(8-(i%3))],lambda:mode=='cancel' and i==3)
            if i<3:assert r['action']=='choose' and b.reader.rewind and not b.reader.frames
            elif mode=='cancel':assert r is None and b.reader is None
            else:assert r['action']=='ask' and not b.reader.rewind and not a.items
    finally:b.close()
print('Long climbs • from the bottom of 2 to 48 screens, rejected larger feed and loop, STOP before top')
for bad in (dict(pageRead=False),dict(task=False),dict(fastView=False),dict(instant=True),
            dict(clarify='ok'),dict(advancedScroll=True),dict(canInspect=True),dict(draftRoute=0),
            dict(prior={'goal':'anders','answer':'ok'}),dict(apps=['x','y']),dict(goal='Open de app'),
            dict(movement=True),dict(edge=1),dict(surface=False),dict(surface=2),dict(movement=0),
            dict(options=[dict(type='scroll',label='Verder')]),dict(options=[dict(type='back',label='Omhoog')]),
            dict(options=[dict(type='scroll',label='Omhoog')]*2)):
    b=live.Brain(Check)
    try:b.step(op(**bad),[pic(0)],lambda:False);raise AssertionError(bad)
    except live.LiveError:assert b.reader is None
for bad in ('pageRead','task','fastView','vision','apps','goal','run','tick'):
    b=live.Brain(Check);b.step(op(),[pic(0)],lambda:False)
    raw=b.reader.frames[0];p=op(2,1,last='Scroll omlaag')
    if bad=='pageRead':p.pop('pageRead')
    else:p[bad]={'apps':['B'],'goal':'Lees de hele pagina','run':'f'*32,'tick':3}.get(bad,False)
    try:b.step(p,[pic(1)],lambda:False);raise AssertionError(bad)
    except live.LiveError:assert b.reader is None and not any(raw)
for situation in ('cancel','moved','unchanged','rejected','unrelated','loop','secret','wrong','missing','disorder',
                  'unreadable','paused','stop_read','outage','late','stale','slow','multiple','no_effect','top','single'):
    x=Check();b=live.Brain(lambda:x)
    stopped=False
    def step(p,num):return b.step(p,[pic(num)],lambda:stopped)
    try:
        if situation in ('multiple','single'):
            for k in range(1,5):
                r=step(op(k,0,1,'',movement=False,surface=2 if situation=='multiple' else 0),0)
                if r['action']=='ask':break
                assert r['action']=='wait'
            assert r['action']=='ask'
            continue
        r=step(op(1,1 if situation=='top' else 0,3),0)
        if situation=='top':
            assert r['index']==1 and not b.reader.frames;continue
        raw=b.reader.frames[0]
        if situation=='cancel':
            stopped=True;assert step(op(2,1,3,'Scroll omlaag'),1) is None and not any(raw)
            continue
        if situation=='stale':
            assert step(op(2,0,3,STALE,movement=False),0)['action']=='choose'
            assert step(op(3,0,3,STALE,movement=False),16)['action']=='ask'
            continue
        first=dict(movement=situation!='moved',loading=situation=='slow')
        r=step(op(2,1,3,{'rejected':REJECTED,'no_effect':NO_EFFECT,'unrelated':'iets anders'}.get(situation,'Scroll omlaag'),**first),0 if situation=='unchanged' else 1)
        if situation in ('moved','unchanged','rejected','no_effect','unrelated','slow'):
            assert r['action']=='wait' and not x.items
            if situation=='slow':
                assert step(op(3,1,3,'Wacht op de app'),1)['action']=='choose'
            else:
                for k in range(3,7):
                    r=step(op(k,1,3,'Wacht op de app',movement=False),0)
                    if r['action']=='ask':break
                    assert r['action']=='wait'
                assert r['action']=='ask' and not x.items and not any(raw)
            continue
        assert r['action']=='choose'
        def alter(t):
            global stopped
            if situation=='wrong':t['bekeken']=[1,True,3]
            if situation=='missing':t['bekeken'].pop()
            if situation=='disorder':t['bekeken'].reverse()
            if situation=='unreadable':t['leesbaar']=False
            if situation=='paused':t['action']='choose'
            if situation=='secret':t['resultaat']='tekst\u202eabc'
            if situation=='stop_read':stopped=True
            if situation=='outage' and len(x.items)==1:raise live.TemporaryFailure()
        x.change=alter
        r=step(op(3,2,3,'Scroll omlaag'),0 if situation=='loop' else 2)
        if situation=='stop_read':assert r is None and not any(raw)
        elif situation=='loop':assert r['action']=='ask' and not x.items
        elif situation=='late':
            assert r['action']=='done'
            assert step(op(4,2,3,STALE),22)['action']=='ask'
        else:
            assert r['action']=='wait'
            again=step(op(4,2,3,'Wacht op de app',movement=False),2)
            assert again['action']==('done' if situation=='outage' else 'ask'),(situation,again)
            assert len(x.items)==2 and not any(raw)
    finally:b.close()
class Split(Check):
    def __init__(self):
        super().__init__()
        self.p=None
    def structured(self,req,frames,cancel,form,effort='low'):
        if req['slotverslag'] and len(req['eerdere_delen'])>=2:
            assert self.p is None and self.closed==1
        self.p=True
        return super().structured(req,frames,cancel,form,effort)
    def close(self):
        super().close();self.p=None
for count in (8,9,15,16,17,18,24,31,43,48):
    for abort in (False,True):
        s=Split();b=live.Brain(lambda:s)
        stop=lambda:abort and s.closed>0
        try:
            for j in range(count):
                p=op(j+1,j,count,'Scroll omlaag' if j else '')
                reply=b.step(p,[pic(j)],stop)
                if j<count-1:assert reply['action']=='choose' and not s.closed
            if count>16 and abort:
                assert reply is None and b.reader is None and len(s.items)==(count-1)//8
            else:
                assert reply['action']=='done' and reply['pages']==count
                assert s.closed==int(count>16)
                assert [v for vals,r in s.items for v in vals]==list(range(count))
                assert [part['tot_en_met'] for part in s.items[-1][1]['eerdere_delen']]==list(range(8,count,8))
            assert all(not any(buf) for buf in s.bytes)
        finally:b.close()
print('Summary session • 20 long/short boundary tests, correct earlier summaries, no duplicate image uploads, STOP before restart')
for motion in (False,True):
    # A prior verified scroll can still be the last event even though the
    # current action was an edge check. A banner finishing its layout
    # there cannot add another page. Replace and wipe the unsettled image.
    x=Check();b=live.Brain(lambda:x)
    try:
        def update(t,n,last,k,**other):
            return b.step(op(t,n,3,last,**other),[pic(k)],lambda:False)
        assert update(1,0,'',0)['action']=='choose'
        assert update(2,1,'Scroll omlaag',1)['action']=='choose'
        assert update(3,2,'Scroll omlaag',12,edge=False)['action']=='wait'
        old=b.reader.frames[-1]
        assert update(4,2,'Wacht op de app',2,movement=motion,edge=False)['action']=='wait'
        assert not any(old) and b.reader.samples==3
        assert update(5,2,'Wacht op de app',2,movement=motion)['action']=='done'
        assert len(x.items)==1 and x.items[0][0]==[0,1,2] and all(not any(a) for a in x.bytes)
    finally:b.close()
    # If verification really did wait for an outstanding scroll, keep the
    # *preceding* row. Treating every wait as a redraw would discard it.
    x=Check();b=live.Brain(lambda:x)
    try:
        for tick,n,key,last,wait,act in [(1,0,0,'',False,'choose'),(2,1,1,'Scroll omlaag',False,'choose'),
                (3,2,1,'Scroll omlaag',True,'wait'),(4,2,2,'Wacht op de app',False,'done')]:
            p=op(tick,n,3,last,loading=wait,movement=motion if wait else tick>1)
            assert b.step(p,[pic(key)],lambda:False)['action']==act
        assert x.items[0][0]==[0,1,2]
    finally:b.close()
print('Reader • refusal, loading, wrong frame order, changed scope, ambiguous panes, transient failure, STOP and purge OK')

# Reproduce an early disconnection, a confirmed group, another
# disconnection and a failed final read. Do not count unrelated outages
# against the final read or permit unlimited retries.
def flaky(groups,fail):
    c=Check()
    b=live.Brain(lambda:c)
    position=tick=0;last='';sent=[];received=[];waits=0
    def lose(answer):
        slot=answer['bekeken'][0]
        sent.append(slot)
        if sent.count(slot)<=fail.get(slot,0):raise live.TemporaryFailure()
        received.append(slot)
    c.change=lose
    try:
        for tick in range(1,80):
            x=b.step(op(tick,position,groups,last),[pic(position)],lambda:False)
            if x['action']=='wait':
                assert x['reason']=='verbinding'
                last='Wacht op de app';waits+=1;continue
            if x['action']!='choose':
                assert not any(any(a) for a in c.bytes)
                return x['action'],waits,received
            last='Scroll omlaag';position+=1
        raise AssertionError
    finally:b.close()
assert flaky(43,{1:1,17:1,41:1})==('done',3,[1,9,17,25,33,41])
assert flaky(43,{1:2,17:1,41:1})==('done',4,[1,9,17,25,33,41])
assert flaky(43,{1:1,9:1,17:1,25:1,33:1})==('ask',4,[1,9,17,25])
assert flaky(17,{9:3})==('ask',2,[1])
print('Batch recovery • 3 independent faults in 43 views recovered, two retries per batch, four per task')

def notice(why='responseStreamDisconnected',code=429,**opts):
    info=why if code is None else {why:dict(httpStatusCode=code)}
    error=dict(codexErrorInfo=info,message='429: NOT a signal by itself')
    p=dict(error=error,willRetry=True,threadId='thread',turnId='turn')
    return dict(method='error',params={**p,**opts})
class Running:
    def poll(self):return None
class Wire(live.PhoneServer):
    def __init__(self,events):
        super().__init__()
        self.sent=self.reads=self.boots=0
        self.queue=list(events)
    def boot(self):
        assert self.isolated and self.tools is None
        self.p=Running();self.thread='thread';self.boots+=1
    def rpc(self,method,params):
        assert method=='turn/start' and self.thread==params['threadId'] and not self.page_wait
        self.sent+=1
        assert [x['type'] for x in params['input']]==['text']+['image']*2
        return dict(turn=dict(id='turn'))
    def read(self,*args,**kwargs):
        self.reads+=1
        item=self.queue.pop(0)
        if item=='stall':
            self.until=live.time.monotonic()-1
            self.check_time()
        if item=='dead':
            self.p=None
            raise live.TemporaryFailure()
        if item=='text':
            raw=json.dumps(dict(bekeken=[1,2],leesbaar=True,resultaat='Goed'))
            return dict(method='item/completed',params=dict(threadId='thread',turnId='turn',item=dict(type='agentMessage',text=raw)))
        if item=='ok' or item=='failed':
            return dict(method='turn/completed',params=dict(threadId='thread',turn=dict(id='turn',status='completed' if item=='ok' else 'failed')))
        return item
    def close(self):
        self.p=None
        super().close()
def queued(events,want,change='',calls=1):
    w=Wire(events)
    b=live.Brain(lambda:w)
    try:
        assert b.step(op(1,0,2),[pic(0)],lambda:False)['action']=='choose'
        first=b.reader.frames[0];actions=[];count=0
        for tick in range(2,7):
            p=op(tick,1,2,'Scroll omlaag' if tick==2 else 'Wacht op de app',movement=tick==2)
            if tick==3 and change=='surface':p.update(surface=0,options=[])
            if tick==3 and change=='load':p['loading']=True
            if tick==3 and change=='turn':p.update(last='Andere stap')
            im=pic(8 if tick==3 and change=='frame' else 1)
            r=b.step(p,[im],lambda:change=='cancel' and tick==3)
            assert w.sent==w.boots==1
            if r is None:
                assert change=='cancel'
                actions.append('stop');break
            count+=int(not r['local'])
            actions.append(r['action'])
            if r['action']=='done':assert r['answer']=='Goed' and r['pages']==2 and not r['local']
            if r['action']=='wait':assert r['local'] and b.diagnostics()[2]==9
            if r['action']!='wait':break
            assert r['reason']=='verbinding' and b.task.outages==0 and w.page_wait is not None
        assert actions==want,(actions,want)
        assert not any(first) and w.page_wait is None and count==(0 if change else calls)
    finally:b.close()
for why in ('httpConnectionFailed','responseStreamDisconnected','responseStreamConnectionFailed','responseTooManyFailedAttempts','rateLimitExceeded'):
    e=notice(why,None if why=='rateLimitExceeded' else 429)
    queued([e,'text','ok'],['wait','done'])
    queued([e,'stall',e,'text','stall','ok'],['wait']*3+['done'])
for bad in (notice(code='429'),notice(code=403),notice(code=500),notice(why='bogus'),notice(threadId='different'),
            notice(turnId='old'),notice(why='other',code=None),notice(error={}),notice(error=None)):
    queued([bad,'text','ok'],['done'])
queued([notice(willRetry=False)],['ask'])
queued([notice(),'stall','stall','stall'],['wait']*3+['ask'])
queued([notice(),'failed'],['wait','ask'])
queued([notice(),'dead'],['wait','ask'])
for why in ('surface','frame','turn','load','cancel'):
    queued([notice(),'text','ok'],['wait','stop' if why=='cancel' else 'ask'],why)
w=Wire([notice(),'text','ok'])
try:
    try:w.structured({'x':'a'},[pic(0),pic(1)],lambda:False,pages.FORM)
    except pages.Deferred:raise AssertionError('No suspension on generic requests')
    assert w.sent==1 and not w.page_wait
finally:w.close()
for key in ('thread','request','image','schema'):
    w=Wire([notice(),'text','ok']);w.instructions=pages.RULES
    try:
        try:w.structured({'x':'a'},[pic(0),pic(1)],lambda:False,pages.FORM)
        except pages.Deferred:pass
        else:raise AssertionError
        if key=='thread':w.thread='wrong'
        try:
            w.structured({'x':'b' if key=='request' else 'a'},[pic(3 if key=='image' else 0),pic(1)],
                lambda:False,{} if key=='schema' else pages.FORM)
        except live.LiveError:pass
        else:raise AssertionError
        assert w.sent==1
    finally:w.close()
print('Backoff • 33 local protocol trials, no new turn on 429, matched exact thread and frames, no action on stale data, STOP and purge OK')

for info in ('rateLimitExceeded',{'responseStreamTooManyFailedAttempts':{'httpStatusCode':429}}):
    queued([notice(error={'data':{'codexErrorInfo':info}}),'text','ok'],['wait','done'])
queued([notice(error={'data':{'codexErrorInfo':{'responseStreamTooManyFailedAttempts':{'httpStatusCode':403}}}}),'text','ok'],['done'])
print('OK | nested typed provider rate limits keep the same read-only turn')

from unittest.mock import patch
from live_pages import PageGoal
memo=PageGoal()
with patch('live_pages.readable',wraps=__import__('live_pages').readable) as checked:
    for _ in range(25):assert memo.accepts('Lees de hele pagina')
    assert checked.call_count==1
    assert not memo.accepts('Lees de hele pagina en klik op een knop')
    assert checked.call_count==2
memo.clear();assert memo.goal is None
print('OK | same read-only page goal is classified once, changed scope is still evaluated')
