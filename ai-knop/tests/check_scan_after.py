"""A search, an opened detail and a longer read share one phone task.
All inputs are synthetic. No network, screenshots or app controls."""
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).absolute().parents[2]/'.local/share/ai'))
import live_brain as live
import live_scan as scan
from live_progress import PROOF,STALE,NO_EFFECT
goal='Zoek bergen, open Wandelroutes en vergelijk alle routes met minstens twee rustplaatsen.'
def frame(i):
    return b'\xff\xd8'+str(i).encode()+b'\xff\xd9'
def visit(i,n=11):
    options=[dict(type='scroll',label='Omlaag')] if i<n else []
    if i>3:options.append(dict(type='scroll',label='Omhoog'))
    options.append(dict(type='nav',label='Menu'))
    r=dict(run='d'*32,tick=i,mode='assist',task=True,vision=True,instant=False,
        fastView=True,ahead=True,goal=goal,apps=['Gids'],current=0,options=options,
        last='Scroll omlaag',pageLane=2 if i>3 else 1)
    if i==1:
        r.update(options=[dict(type='search',label='Zoeken in deze app')],last='')
        r.pop('pageLane')
    elif i==2:
        r.update(options=[dict(type='review',label='Wandelroutes',content=True,rect=[25,100,825,540])],
                 last='Zoek ‘bergen’ in Gids '+PROOF[0])
        r.pop('pageLane')
    elif i==3:r['last']='Tik op ‘Wandelroutes’'
    return r
class Agent(live.PhoneServer):
    def __init__(self,skip=None,consent=True):
        super().__init__()
        self.batches=[];self.memory=[]
        self.skip=skip;self.consent=consent
    def structured(self,data,imgs,cancel,form,effort='low'):
        d=form['properties']
        i=data['beurt'];self.batches.append([int(bytes(m)[2:-2]) for m in imgs])
        if len(imgs)>1:
            self.memory.extend(imgs[:-1])
            assert data['schermdelen']['volgorde']==self.batches[-1]
        elif 'schermdelen' in data:raise AssertionError
        finish=i>2 and not scan.down(data)
        proof=[2 if i>=2 else 0,3 if i>=3 else 0,i if finish else 0]
        if self.skip is not None:proof[self.skip]=0
        q=dict(action='done' if finish else 'browse' if i==2 else 'choose',index=0 if finish else 1,
               answer='De kortste is Wachter.' if finish else 'Ik kijk verder.',bewijs=proof,x=0,y=0)
        if 'value' in d:q['value']='bergen' if i==1 else ''
        if 'na_openen' in d:
            use=self.consent and i>=3 and not finish and scan.LABEL in d['na_openen']['enum']
            q['na_openen']=scan.LABEL if use else ''
        if 'doelen' in d:
            q.update(doelen=[dict(soort=k,app='Gids',resultaat=v) for k,v in (
                ('zoeken','Zoek bergen'),('openen','Open Wandelroutes'),('lezen','Vind de kortste passende route'))],eindplek='')
        return json.dumps(q)
def begin(**kw):
    worker=Agent(**kw);b=live.Brain(lambda:worker)
    return b,worker
def step(b,i,n=11,**opts):
    return b.step(dict(visit(i,n),**opts),[frame(i)],lambda:False)
def run():
    for n in (4,5,7,8,11,14,29,39):
        b,a=begin()
        try:
            local=0;labels=[]
            for i in range(1,n+1):
                result=step(b,i,n)
                assert result['action']==('done' if i==n else 'choose'),(i,result)
                note=b.scan_diagnostic('scroll' if i>=3 and i<n else '')
                labels.append(note)
                if result['local']:
                    assert note=='local'
                    local+=1
                    assert 3<i<n and result['index']==1
            assert a.objectives.counts()==(3,3)
            assert [v for group in a.batches for v in group]==list(range(1,n+1))
            assert len(a.batches)==3+(n-3+3)//4,(n,a.batches)
            assert not any(any(m) for m in a.memory)
            if n==11:
                assert labels==['','','requested','local','local','local','combined','local','local','local','combined'],labels
                print('Verified search + detail + read',a.batches,'local',local)
        finally:b.close()
    for mode in ('skip_search','skip_open','no_request','missing','uncertain','inactive','stop','unchanged','stale','loading','cancel'):
        b,a=begin(skip=0 if mode=='skip_search' else 1 if mode=='skip_open' else None,consent=mode!='no_request')
        try:
            for i in range(1,4):
                opts={'goal':goal+' Stop na één beweging.'} if mode=='stop' else {}
                step(b,i,**opts)
            opts=dict(visit(4),**opts)
            if mode=='missing':opts.pop('pageLane')
            if mode=='uncertain':opts['pageLane']=1
            if mode=='inactive':opts['ahead']=False
            if mode=='unchanged':opts['last']=NO_EFFECT
            if mode=='stale':opts['last']=STALE
            if mode=='loading':opts['loading']=True
            r=b.step(opts,[frame(4)],lambda:mode=='cancel')
            if mode=='cancel':assert r is None
            else:
                assert not r['local'],(mode,r)
                note=b.scan_diagnostic('scroll')
                expected={'uncertain':'motion','missing':'changed','inactive':'changed','loading':'changed',
                    'unchanged':'changed','stale':'changed','no_request':'single','stop':'scope',
                    'skip_open':'plan','skip_search':'plan'}
                assert note==expected[mode],(mode,note)
            assert not any(any(m) for m in a.memory)
        finally:b.close()
    print('Mixed search + navigation + reading, 8 lengths and 11 negative transitions checked')
class Recover(Agent):
    def structured(self,data,imgs,cancel,form,effort='low'):
        i=data['beurt']
        if i<=5:return super().structured(data,imgs,cancel,form,effort)
        assert 'schermdelen' not in data and len(imgs)==1
        self.batches.append([int(bytes(imgs[0])[2:-2])])
        if i<9:assert 'beurt 4 t/m 5' in str(data.get('nog_te_controleren')),data.get('nog_te_controleren')
        else:assert 'beurt 4 t/m 5' not in str(data.get('nog_te_controleren'))
        finish=i in (6,9)
        q=dict(action='done' if finish else 'choose',index=0 if finish else 1,
            answer='Route naar de heide.' if finish else 'Ik kijk omhoog.',bewijs=[2,3,i if finish else 0],x=0,y=0)
        if q['index'] not in form['properties']['index']['enum']:
            q.update(action='wait',index=0,answer='Ik wacht op het scherm.')
        if 'na_openen' in form['properties']:q['na_openen']=''
        return json.dumps(q)

def interrupted():
    for late in ('normal','stop','stale','identical','loading','cancel'):
        a=Recover();b=live.Brain(lambda:a)
        try:
            for i in range(1,6):step(b,i)
            buf=list(a.group.captures)
            assert len(buf)==2
            # The last scroll was accepted but the lane became uncertain.
            # Returning done immediately, even with a valid-looking visual
            # proof, cannot establish the comparison.
            r=step(b,6,n=6,pageLane=1)
            assert r['action']=='wait' and b.read_gap.remaining==2,r
            assert b.scan_diagnostic('')=='motion' and not any(any(m) for m in buf)
            if late=='stop':
                b.close()
                assert b.read_gap is None
                continue
            def back(i,k,last,loading=False):
                req=dict(visit(i,i),pageLane=1,last=last)
                if loading:req['loading']=True
                return b.step(req,[frame(k)],lambda:late=='cancel')
            r=back(7,6,'Wacht op de app')
            if late=='cancel':
                assert r is None and b.read_gap is None
                continue
            assert r['action']=='choose' and b.read_gap.remaining==2
            r=back(8,6 if late=='identical' else 5,STALE if late=='stale' else 'Scroll omhoog',late=='loading')
            if late!='normal':
                assert b.read_gap.remaining==2
                continue
            assert r['action']=='choose' and b.read_gap.remaining==1
            r=back(9,4,'Scroll omhoog')
            assert r['action']=='done' and b.read_gap is None,r
            assert a.batches==[[1],[2],[3],[6],[6],[5],[4]],a.batches
        finally:b.close()
    print('Interrupted group • two missing views checked again, premature completion, wait, STOP, stale, identical and loading')
def invalid_group(fault='index'):
    class Malformed(Agent):
        def structured(self,data,imgs,cancel,form,effort='low'):
            answer=super().structured(data,imgs,cancel,form,effort)
            if len(imgs)==1:return answer
            if fault=='json':return '{'
            data=json.loads(answer)
            if fault=='index':data.update(action='choose',index=0)
            elif fault=='missing':del data['answer']
            elif fault=='proof':data['bewijs']=[]
            else:raise AssertionError(fault)
            return json.dumps(data)
    b=live.Brain(Malformed)
    try:
        for i in range(1,6):step(b,i)
        old=b.server;goals=old.objectives
        prior=list(goals.proofs)
        r=step(b,6,n=6)
        assert r['action']=='wait' and r['reason']=='herstel',r
        assert b.server is old and goals is old.objectives and b.diagnostics()[2]==(11 if fault=='index' else 10)
        assert goals.proofs==prior
        assert len(old.memory)==2 and not any(any(m) for m in old.memory)
        assert b.read_gap.remaining==2 and b.scan_diagnostic('')=='changed'
        assert step(b,7,n=7,last='Wacht op de app',pageLane=1)['action']!='done'
        assert b.step(visit(8),[frame(6)],lambda:True) is None and not b.active
    finally:b.close()
    print('Malformed grouped decision • no action or completion, previous proofs kept, two lost views, STOP')
def disconnected():
    sessions=[]
    class Disconnected(Agent):
        def __init__(self):
            super().__init__()
            sessions.append(self)
        def structured(self,data,imgs,cancel,form,effort='low'):
            if len(imgs)>1:
                self.memory.extend(imgs[:-1])
                raise live.TemporaryFailure('Simulated outage')
            return super().structured(data,imgs,cancel,form,effort)
    b=live.Brain(Disconnected)
    try:
        for i in range(1,6):step(b,i)
        r=step(b,6,n=6)
        assert r['action']=='wait' and r['reason']=='verbinding',r
        assert len(sessions)==2 and b.server is sessions[1]
        assert len(sessions[0].memory)==2 and not any(any(m) for m in sessions[0].memory)
        assert b.read_gap.remaining==2 and b.scan_diagnostic('')=='changed'
        assert b.step(visit(7),[frame(6)],lambda:True) is None
        assert b.read_gap is None and not b.active
    finally:b.close()
    print('Connection lost during grouped call • buffers wiped, gap survives reconnect, STOP cancels')

def diagnostics():
    # The Android reason is numeric metadata only. It cannot grant a group,
    # trigger movement or supply an instruction to the model.
    for value, expected in [(1,'lists'), (2,'loading'), (3,'vertical'), (4,'apps'), (5,'limited'),
                            (True,'surface'), ('forbidden','surface'), (6,'surface'), (-1,'surface')]:
        b,a=begin()
        try:
            for i in range(1,4):
                opts=visit(i)
                opts.pop('pageLane',None)
                opts['pageBarrier']=value
                req=live.observation(opts,[frame(i)])
                assert 'pageBarrier' not in req and 'forbidden' not in str(req)
                result=b.step(opts,[frame(i)],lambda:False)
                assert not result['local'] and a.group is None
            assert b.scan_diagnostic('scroll')==expected
            assert b.scan_diagnostic('review')==''
        finally:b.close()
    print('Reading barriers • 5 numeric reasons, no grant, no detail sent to model')

if __name__=='__main__':
    run();interrupted();disconnected()
    for fault in ('index','json','missing','proof'):invalid_group(fault)
    diagnostics()
