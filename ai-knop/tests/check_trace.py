"""Trace the actual private session with synthetic app windows and poisoned strings."""
from pathlib import Path
import tempfile,sys,contextlib,io,json,os,re,time,subprocess
from unittest.mock import patch
src=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(src/'.local/share/ai'))
import live_trace as t,model_link as link,live_brain as live
from live_progress import receipt
from live_supervisor import status

canary='UNIEKMAANLICHT'
app=canary+'Fictief'
label='Menu'
raw=dict(action='choose',index=1,x=0,y=0,value='',answer='Ik controleer '+canary)
class Fake(live.Server):
    replies=[]
    def ask(self,r,images,cancel):
        assert 'trail' not in str(r) and 'testShape' not in str(r)
        item=Fake.replies.pop(0)
        if isinstance(item,Exception):raise item
        return dict(item)
def clean(folder):
    for p in (Path(folder)/'verloop').iterdir():
        assert not p.stat().st_mode&0o077
        assert p.stat().st_size<t.LIMIT
        value=p.read_text()
        assert canary not in value and 'Menu' not in value and 'Zoek' not in value
        def numeric(d):
            if type(d) is list:return all(numeric(v) for v in d)
            if type(d) is dict:return all(numeric(v) for v in d.values())
            return type(d) is int
        assert numeric(json.loads(value))
def privacy_signals():
    assert len(t.SIGNALS)==t.DEC==100
    with tempfile.TemporaryDirectory() as h:
        trace=t.Trace(Path(h))
        for reason in (89,93,94,95,96,97):
            trail=[[0,0,1],[21,0,30],[22,0,89],[23,0,reason],
                   [24,0,canary],[25,0,100],[26,1,True],[27,0,97,canary]]
            trace.stop(62,trail,'controle',0,[],[])
            job=trace.store.recent()[1][0]
            assert job['rows']==trail[:4] and t.TROUBLE[reason] in str(t.verdict(job))
        trail=[[0,0,1],[21,0,30],[22,0,89],[23,0,97],[25,0,98],[231,0,99],[262,0,39]]
        trace.stop(62,trail,'klaar',1,[],[])
        job=trace.store.recent()[1][0]
        assert job['rows']==trail and t.SIGNALS[99] in str(t.show(job,True))
        clean(h)
    print('OK • privacy causes, recovery, old clients, malformed codes and numeric-only storage')
def fake(tick,trail,last='',current=0,claim='Tik op Menu'):
    return dict(images=[],current=current,run='7'*32,tick=tick,mode='assist',vision=False,task=True,
                goal=claim,apps=[app],options=[dict(type='nav',label=label),dict(type='nav',label='Help')],
                last=last,trail=trail)
def run():
    with tempfile.TemporaryDirectory() as h,tempfile.TemporaryFile() as temp:
        folder=Path(h);s=link.Session(temp.fileno(),'9'*32)
        s.brain=live.Brain(Fake)
        s.trace=t.Trace(folder)
        store=s.trace.store
        def send(kind,**op):
            with contextlib.redirect_stdout(io.StringIO()):
                s.process(dict(v=1,key=s.key,seq=s.last+1,kind=kind,**op))
                return link.read_frame(temp.fileno(),link.REPLY)
        try:
            for version in (79,80,31):
                assert send('link',client=version,controls=True,capture=False)['kind']=='ready'
                assert s.brain.wide_answers==(version>=80)
                if version==80:
                    for payload in ('界'*3000,'🌍'*1500,'"\\'*1500):
                        s.reply('decision',run='7'*32,tick=800008,action='done',index=0,x=0,y=0,
                                local=False,value='',answer=payload,reached=6,total=6)
                        assert link.read_frame(temp.fileno(),link.REPLY)['answer']==payload
            Fake.replies=[dict(raw,action='ask',index=0,answer='Nu ben jij aan zet. Tik zelf op de knop.',reason='route'),
                          dict(raw,action='done',index=0),raw,dict(raw,action='done',index=0)]
            trail=[[0,0,1],[129,0,43],[150,0,canary],[True,0,13],[320,-1,12],[333,2,9000]]
            for i,expected in enumerate(['wait','wait','choose','done'],1):
                a=send('step',**fake(i,trail,'' if i==1 else 'Wacht op de app' if i<=3 else receipt('nav','Menu','',app)))
                assert a['action']==expected,(i,a)
                assert s.trace and s.trace.path
                clean(folder)
                trail=([[1500,0,9],[1555,0,48]] if i==3 else [[i*400,0,49]])+[[i*400+395,0,43]]
            assert send('stop',report='klaar',count=1,perf=[3500,4,8,121,0,2300],
                   phases=[49,640,121,0,2300,0,0,0,300,90,0,0],
                   trail=[[2900,0,52],[3100,0,36],[3300,0,38]])['kind']=='ready'
            on,jobs=store.recent()
            assert on and len(jobs)==1 and jobs[0]['model']==4
            d=jobs[0]
            assert d['phases'][4]==2300 and d['steps']==1 and d['source']==2 and d['wait']==2
            assert d['reject']==0 and d['late']==0
            choices=[r for r in d['rows'] if r[2]==t.DEC]
            assert [r[15] for r in choices]==[1,3,0,0] and choices[2][6]==1
            assert choices[0][11]&4 and not choices[-1][11] and choices[-1][12]==1
            assert 'volgens' in t.SIGNALS[38] and 'modelantwoord' in str(t.command(store,['1']))
            assert 'afgewend' in str(t.command(store,['1']))
            assert s.trace.d is None and s.trace.path is None
            for bad in (0,-1,7,True,{},canary):
                assert send('history',option=bad)['kind']=='error'
            assert send('history',option=6,goal=canary)['kind']=='error'
            old=s.client;s.client=40
            speed=send('history',option=7)
            assert speed['kind']=='answer' and speed['action']=='none'
            assert '4 modelkeuzes' in speed['answer'] and '0× Uitvoeren' in speed['answer']
            assert canary not in speed['answer'] and '\n' not in speed['answer']
            assert send('history',option=7,goal='extra')['kind']=='error'
            assert send('history',option=8)['kind']=='error'
            assert '0× Uitvoeren' not in str(t.speed(dict(d,gaps=1)))
            stalled=[121,1,t.DEC,2,1,2,0,4,2312,0,0,0,0,0,1,9]
            again=[121,1,t.DEC,3,1,2,0,4,22000,0,0,0,0,0,1,9]
            ready=[121,1,t.DEC,4,0,7,0,0,19000,0,0,0,0,0,1,0]
            assert t.row_ok(stalled) and 'dezelfde Codex-aanvraag' in t.detail(stalled)
            for n,description in enumerate(('ontbreekt','ongeldige tekens','te lang'),16):
                rejected=stalled[:-1]+[n]
                assert t.row_ok(rejected) and description in t.detail(rejected)
            late=stalled[:-1]+[15]
            assert t.row_ok(late) and 'tijdslimiet' in t.detail(late) and 'verbinding' not in t.detail(late)
            assert 'onderbroken' in t.detail(stalled[:-1]+[5])
            speed429=str(t.speed(dict(d,rows=[stalled,again,ready])))
            assert '1 modelkeuze in' in speed429 and t.secs(24312) in speed429 and t.secs(43312) in speed429
            assert '0× Uitvoeren' not in str(t.speed(dict(d,events=10000)))
            sample=dict(d,rows=[stalled,again,ready],status=6,gaps=0,model=1,local=0,events=3)
            assert t.decision_times(sample['rows'])==([43312],[],24312)
            later=ready[:];later[8]=720
            fast=ready[:];fast[4]=1;fast[8]=13
            full=dict(sample,rows=[ready,later,fast],events=3,local=1,model=2)
            result=t.latency([sample,full,dict(full,gaps=1),dict(full,events=31),dict(full,model=4)])
            assert 'mediaan '+t.secs(31156) in result[0] and 'P95 '+t.secs(43312) in result[0]
            assert '720 ms' in result[1] and '13 ms' in result[2] and result[-1].endswith(' 3')
            assert not t.latency([dict(full,status=0),dict(full,local=0)])
            def point(i):
                item=ready[:];item[8]=i
                return dict(sample,events=1,rows=[item])
            assert t.latency([point(i) for i in range(1,21)])[0].endswith('P95 19 ms')
            assert t.latency([point(i) for i in range(1,22)])[0].endswith('P95 20 ms')
            one=dict(sample,kind=2,source=1)
            assert '1 met toestelcontrole' in str(t.compare([one]))
            separate=t.compare([one,dict(full,kind=1)])
            assert 'Oefeningen zijn apart gehouden.' in separate and t.secs(43312) not in str(separate)
            dd=dict(d,rows=d['rows']+[[231,0,25],[235,1,67],[240,1,66],[255,1,82]])
            assert all(x in str(t.speed(dd)) for x in ('1× Uitvoeren','dubbele naam','resultaatkaart','opnieuw gevonden'))
            s.client=old
            item=send('history',option=1)
            assert item['kind']=='answer' and item['action']=='none'
            assert 'modelantwoord' in item['answer'] and canary not in item['answer'] and '\n' not in item['answer']
            assert 'klaar volgens model' in item['answer'] and 'Android bevestigde alleen' in item['answer']
            assert 'app op voorgrond bevestigd' in item['answer']
            assert '1 taak' in send('history',option=3)['answer']
            clean(folder)
            # Pause keeps its own history even if Android restarts the running protocol.
            Fake.replies=[raw,live.InvalidSelection('invalid '+canary)]
            assert send('step',**fake(1,[[0,0,1],[35,0,43]],claim=canary))['action']=='choose'
            assert send('history',option=4)['kind']=='error'
            assert send('stop',report='pauze',count=0,trail=[[190,0,21]])['kind']=='ready'
            assert store.recent()[1][0]['status']==3
            assert send('step',**fake(1,[[350,0,22],[430,0,43]],claim=canary))['action']=='wait'
            assert send('stop',report='vastgelopen',count=0,trail=[[880,0,46],[890,0,40]],
                        phases=[canary]*12,perf=[canary]*6)['kind']=='ready'
            _,jobs=store.recent()
            assert len(jobs)==2 and not jobs[0]['phases'] and not jobs[0]['perf']
            report=str(t.command(store,['fout']))
            assert 'vastgelopen' in report and 'gepauzeerd' in report and 'hervat' in report and 'ongeldige knopkeuze' in report
            assert 'afgerond' in str(t.command(store,['analyse']))
            clean(folder)
            # A request without an app session still gets an Android-only end marker.
            send('stop',report='klaar',count=1,trail=[[0,0,4],[12,0,5],[143,0,36],[145,0,39]])
            assert store.recent()[1][0]['source']==3 and store.recent()[1][0]['kind']==4
            assert 'gecontroleerd op toestel' in send('history',option=1)['answer']
            overview=send('history',option=3)['answer']
            assert '1 met toestelcontrole' in overview and '1 volgens model' in overview and '1 onderbroken' in overview
            send('stop',report=canary,count=1,trail=[[canary,0,1]])
            assert len(store.recent()[1])==3
            for arg in ([],['fout'],['analyse'],['2'],['lijst'],['help'],[canary]):
                assert canary not in str(t.command(store,arg))
            clean(folder)
            assert 'vastgelopen' in send('history',option=2)['answer']
            for option in (4,5,6):
                assert send('history',option=option)['kind']=='answer'
                assert store.recent()==(int(option!=4),[])
                assert ('taaklog aan' if option==4 else 'geen gekoppelde taken') in send('history',option=3)['answer']
            # A broken or full recorder must never turn success into failure or repeat the request.
            Fake.replies=[raw]
            with patch.object(t,'save',side_effect=OSError('full')):
                assert send('step',**fake(1,[[0,0,1],[30,0,43]]))['action']=='choose'
            assert not Fake.replies and s.trace is None
            assert send('stop',report='gestopt',count=0)['kind']=='ready'
        finally:s.brain.close()
    print('OK • framed app results, model handover, false finish, rejected index, pause/resume and I/O failure')
def reading_trace():
    with tempfile.TemporaryDirectory() as h:
        a=t.Trace(h)
        # Keep legacy decision rows valid, and permit only a bounded
        # numeric diagnostic on new ones. Never copy unknown model data.
        for n,note in enumerate([canary,{},7,True,*t.SCAN[1:]],1):
            a.take(54,[[0,0,1],[9,0,43]] if n==1 else [[n*200,0,43]],n,0)
            a.choice('choose','scroll','',note=='local',89,2,3,0,1,6,True,0,note)
        a.stop(54,[[n*200+100,0,40]],'gestopt',0,[],[])
        d=a.store.recent()[1][0]
        events=[r for r in d['rows'] if r[2]==t.DEC]
        assert [len(r) for r in events[:4]]==[16]*4
        assert [r[16] for r in events[4:]]==list(range(1,len(t.SCAN)))
        assert all(not t.row_ok(events[0]+[v]) for v in (-1,True,canary,len(t.SCAN)))
        assert not t.row_ok(events[-1]+[3])
        report=t.speed(d)
        assert not any('Wachten op dezelfde' in l for l in report)
        for label in t.SCAN_LABEL[1:]:
            assert any(label in l for l in report),label
            assert any(label in t.detail(r) for r in events),label
        clean(h)
    print('Reading diagnostics • old rows, fixed numeric codes, unknown data discarded and correct timing')
def test_phase_timing():
    class Timed(live.Server):
        @live.timed_io(0)
        def setup(self):self.fetch()
        @live.timed_io(2)
        def fetch(self,stop=False):
            if stop:raise live.Interrupted()
    b=live.Brain(Timed)
    costs=b.measure(True)
    server=b.new_server()
    with patch.object(live.time,'monotonic_ns',side_effect=[0,7000000,9000000,20000000]):
        server.setup()
        try:server.fetch(True)
        except live.Interrupted:pass
        else:raise AssertionError
    assert costs==[7000000,0,11000000] and server.step_times is costs
    b.server=server
    second=b.measure(True)
    assert second==[0,0,0] and b.new_server().step_times is second
    assert b.measure(False) is None and server.step_times is None
    b.close()
    with tempfile.TemporaryDirectory() as h:
        a=t.Trace(Path(h))
        assert a.store.test_mode(True)
        a.take(74,[[0,0,1],[9,0,43]],1,0)
        a.menu(19,[1,1,2,2,1,1,4])
        assert 'nieuw plan gevraagd' in t.detail(a.d['rows'][-1])
        for bad in ([1,1,3,2,1,1,4],[0,1,2,2,1,1,4],[1,1,2,0,1,1,4],[canary]*7):
            a.menu(19,bad)
        assert sum(r[2]==t.MENU for r in a.d['rows'])==1
        numbers=[23,21,3,2,7,1,0,1,0]
        a.arithmetic(20,numbers)
        grid=a.d['rows'][-1]
        assert grid[2]==t.ARITHMETIC and '7 over' in t.detail(grid)
        for bad in ([100]+numbers[1:],numbers[:-1]+[canary],numbers[:4]+[22]+numbers[5:],numbers[:5]+[0]*4):
            a.arithmetic(20,bad)
        assert sum(r[2]==t.ARITHMETIC for r in a.d['rows'])==1
        a.timing(21,costs)
        r=a.d['rows'][-1]
        assert r[2:]==[t.TIMING,1,7,0,11,21] and t.row_ok(r)
        assert 'overig 3 ms' in t.detail(r) and 'antwoord ophalen' in str(t.speed(a.d))
        for forged in (r[:-1]+[12],r[:-1]+[True],r[:4]+[canary,0,0,10],r+[0],r[:-1]):
            assert not t.row_ok(forged)
        for values in ([1,-2,3],canary,[0,0,0],[18000000]*3,[1,True,2]):
            a.timing(21,values)
        a.store.test_mode(False)
        a.timing(21,costs)
        assert sum(r[2]==t.TIMING for r in a.d['rows'])==1
        a.stop(74,[[250,0,40]],'gestopt',0,[],[])
        assert any(row[2]==t.TIMING for d in a.store.recent()[1] for row in d['rows'])
        a.store.clear_tests()
        assert not any(row[2] in (t.TIMING,t.ARITHMETIC,t.MENU) for d in a.store.recent()[1] for row in d['rows'])
    print('Timing • nested boot, cancellation, retry scope, bounds, opt out and erasure')

def test_readout_counts():
    with tempfile.TemporaryDirectory() as h:
        a=t.Trace(Path(h))
        assert a.store.test_mode(True)
        def one(tick,slot=0,visual=True,choice=1,**extra):
            a.take(82,[[0,0,1],[9,0,43]] if tick==1 else [[tick*150,slot,43]],tick,slot)
            opts=[dict(type='nav',label=canary),dict(type='review',label='Test')]
            op=dict(mode='assist',vision=visual,task=True,run='d'*32,tick=tick,current=slot,**extra)
            a.profile([1800,102,40,1,1,8,1],canary,opts,choice,50,op,[b'window'] if visual else [],tick-1)
            return a.d['rows'][-1]
        first=one(1)
        assert t.row_ok(first) and first[t.SCENE_END:]==[0]*8
        row=one(2,regions=[3,1],readout=[[2,50,canary],[2,82,canary]],afterShield=True)
        assert t.row_ok(row) and row[t.SCENE_END:]==[2,1,0,1,0,3,1,1]
        shown=t.test_detail(row)
        assert '2 leesregels' in shown and 'werkbalk' in shown and 'hervat na afscherming' in shown
        assert canary not in repr(a.d) and canary not in shown
        empty=one(3,choice=0,regions=[1,4])
        assert t.row_ok(empty) and empty[t.SCENE_END:]==[0,1,0,0,1,0,2,0]
        for i in range(len(t.READ_LIMITS)):
            for bad in (-1,True,t.READ_LIMITS[i]+1,canary):
                r=row[:]
                r[t.SCENE_END+i]=bad
                assert not t.row_ok(r)
        for bad in ([2,1,1,1,0,3,1,1],[2,1,0,0,1,3,1,1]):
            assert not t.row_ok(row[:t.SCENE_END]+bad)
        assert not t.row_ok(empty[:t.SCENE_END]+[0,1,0,0,1,1,0,0])
        assert not t.row_ok(row[:-1]) and not t.row_ok(row+[1])
        assert len(one(4,visual=False))==len(t.TEST_LIMITS)
        assert len(one(5,regions=[True,False]))==len(row)
        a.store.test_mode(False)
        assert len(one(6))==len(t.TEST_LIMITS)
    print('Readout • numeric region, retained screen counts, opt out and no content')

def test_window_comparison():
    with tempfile.TemporaryDirectory() as h:
        a=t.Trace(Path(h))
        assert a.store.test_mode(True)
        def one(tick,slot=0,vision=True,frame=b'frame A',x=0,label=canary,run='d'*32):
            a.take(72,[[0,0,1],[9,0,43]] if tick==1 else [[tick*150,slot,43]],tick,slot)
            opts=[dict(type='nav',label=canary,rect=[x,30,x+50,130]),dict(type='nav',label=label)]
            op=dict(mode='assist',vision=vision,task=True,run=run,tick=tick,current=slot,
                    seen=[canary],routeTitles=['Overzicht'])
            a.profile([1800,102,40,1,1,8,1],canary,opts,1,50,op,[frame] if vision else [])
            return a.d['rows'][-1]
        assert one(1)[-6:]==[1,2,0,0,0,0]
        same=one(2)
        assert same[-6:]==[2,2,0,0,0,1] and t.row_ok(same)
        assert 'beeld, labels en posities gelijk' in t.test_detail(same)
        changed=one(3,frame=b'frame B',label='Andere titel')
        assert changed[-6:]==[3,3,1,0,0,0] and t.row_ok(changed)
        assert one(4,x=31,frame=b'frame B')[-6:]==[2,2,0,1,1,0]
        assert one(5,slot=1)[-6:]==[1,2,0,0,0,0]
        assert one(6,slot=1,run='a'*32)[-6:]==[1,2,0,0,0,0]
        assert len(one(7,vision=False))==len(t.TEST_LIMITS) and a.scene is None
        assert one(8)[-6:]==[1,2,0,0,0,0]
        assert canary not in repr(a.scene) and 'frame A' not in repr(a.scene)
        for forged in ([3,2,0,0,0,1],[2,1,2,0,0,0],[1,1,0,0,1,0],
                       [2,3,0,0,9,0],[0,2,0,0,0,0],[2,2,0,0,0,True]):
            assert not t.row_ok(same[:-6]+forged)
        a.store.test_mode(False)
        assert len(one(9))==len(t.TEST_LIMITS) and a.scene is None
        a.store.test_mode(True)
        assert one(10)[-6:]==[1,2,0,0,0,0]
        a.stop(72,[[2000,0,40]],'gestopt',0,[],[])
        assert a.scene is None
        clean(h)
        assert canary not in str(a.store.recent()) and 'frame A' not in str(a.store.recent())
        a.store.clear_tests()
        assert not any(row[2]==t.TEST for d in a.store.recent()[1] for row in d['rows'])
    print('Window comparison • authorized frames, text changes, motion, scope, STOP, opt-out and no content in log')

def test_session():
    with tempfile.TemporaryDirectory() as h,tempfile.TemporaryFile() as temp:
        s=link.Session(temp.fileno(),'9'*32)
        s.brain=live.Brain(Fake,accelerate=False)
        s.trace=t.Trace(h)
        store=s.trace.store
        def send(kind,**op):
            with contextlib.redirect_stdout(io.StringIO()):
                s.process(dict(v=1,key=s.key,seq=s.last+1,kind=kind,**op))
                return link.read_frame(temp.fileno(),link.REPLY)
        def command(number):return send('history',option=number)['answer']
        def task(shape,exception=None,report='klaar'):
            Fake.replies=[exception or raw]
            req=fake(1,[[0,0,1],[50,0,43]],claim='Open '+canary+' en zoek '+canary)
            req['options'][0].update(role=1)
            assert send('step',**req,testShape=shape)['kind']==('error' if exception else 'decision')
            assert send('stop',report=report,count=int(exception is None),trail=[[510,0,40]])['kind']=='ready'
            clean(h)
            return store.recent()[1][0]['rows']
        def profiles(rows):return [r for r in rows if r[2]==t.TEST]
        shape=[31,29,25,1,1,3,1]
        assert send('link',client=58,controls=True,capture=False)['kind']=='ready'
        assert send('history',option=9)['kind']=='error'
        assert send('link',client=59,controls=True,capture=False)['kind']=='ready'
        assert not profiles(task(shape))
        assert send('history',option=9,goal=canary)['kind']=='error'
        assert 'Testlog aan' in command(9)
        assert not profiles(task([1]*6+[canary]))
        assert not profiles(task([1,1,2,1,1,1,1]))
        assert not profiles(task([1,1,1,1,1,1,True]))
        rows=task(shape)
        assert profiles(rows)[0][-2:]==[1,1]
        summary=command(8)
        assert len(summary)<=950 and '\n' not in summary and canary not in summary
        for term in ('openen + zoeken','WebView','29/31 zichtbaar','3 dubbele labels','voorstel #1 knop'):
            assert term in summary and term in str(t.command(store,['test'])),(summary,term)
        assert 'uit' in command(10) and not profiles(task(shape))
        command(9)
        assert send('link',client=59,controls=True,capture=False)['testlog']==1
        assert profiles(task(shape))
        assert t.Trace(h).store.testing(store.enabled_generation())
        err=task(shape,live.ProtocolError(canary),'pauze')
        assert 'modelprotocol' in command(8) and any(r[2:]==[t.ERROR,2] for r in err)
        assert profiles(task(shape,report='gestopt')) and profiles(task(shape))
        assert 'gewist' in command(11)
        assert 'Nog geen' in command(8) and store.recent()[1]
        assert not any(profiles(d['rows']) for d in store.recent()[1])
        command(4)
        assert 'staat uit' in command(9)
        command(5);command(9);store.change('wis')
        assert not profiles(task(shape))
        command(9);assert profiles(task(shape))
        command(6);assert not store.recent()[1]
        assert not profiles(task(shape))
        s.trace.take(59,[[0,0,1],[94,0,43]],1,0)
        s.trace.error(1,320)
        assert s.trace.d['rows'][-1]==[414,0,t.ERROR,1]
        assert not t.row_ok([414,0,t.ERROR,True])
        s.brain.close()
        clean(h)
    print('Local test report • deliberate activation, numeric fields only, reconnection, version, STOP, off, generation and erasure')
def long_test():
    with tempfile.TemporaryDirectory() as h:
        a=t.Trace(h)
        assert a.store.test_mode(True)
        def trial(n):
            for i in range(1,n+1):
                at=(i-1)*2000
                batch=[[0,0,1]] if i==1 else [[at,0,9],[at+2,0,48],[at+3,0,88]]
                a.take(60,batch+[[at+60,0,43]],i,0)
                a.profile([1800,102,40,1,1,8,1],'Open '+canary+' en vergelijk',
                          [dict(type='review',role=2,label=canary)],1,1400)
                a.choice('choose','review','',False,1400,0,2,256,1,1,True)
                a.take(60,[[at+1500,0,69],[at+1600,0,25],[at+1900,0,8]],i,0,True)
            a.stop(60,[[n*2000,0,30],[n*2000,0,89]],'controle',n,[],[])
            return a.store.recent()[1][0]
        d=trial(100)
        assert d['model']==100 and len(d['rows'])==d['events']>t.CAP and not d['gaps']
        assert '100× Uitvoeren' in str(t.speed(d)) and 'privacycontrole' in t.mobile(a.store,8)
        assert len(t.mobile(a.store,8))<=950 and canary not in t.mobile(a.store,8)
        d=trial(500)
        assert d['model']==500 and len(d['rows'])==t.TEST_CAP and d['events']>t.TEST_CAP
        assert '500 modelkeuzes in totaal' in str(t.speed(d)) and 'Minstens ' in str(t.speed(d))
        assert d['rows'][0][2]==1 and d['rows'][-1][2]==89
        clean(h)
        t.mobile(a.store,11)
        assert all(len(q['rows'])<=t.CAP and all(r[2]!=t.TEST for r in q['rows']) for q in a.store.recent()[1])
        assert len(trial(100)['rows'])==t.CAP
    print('Busy WebView • 100 full decisions and approvals, bounded at 2048 events, 500 correct total, selective erase')
def storage():
    with tempfile.TemporaryDirectory() as h:
        a=t.Trace(h);s=a.store
        def begin(n=1):a.take(31,[[0,0,1],[40,0,43]],n,0)
        def end():a.stop(31,[[400,0,40]],'gestopt',0,[440,1,1,0,0,0],[])
        begin();a.phase(4)
        assert s.recent()[1][0]['gate']==4
        assert not t.issue(s.recent()[1][0])
        with patch.object(t,'stamp',return_value=t.stamp()+182000):
            assert t.issue(s.recent()[1][0]) and 'geen nieuw signaal' in t.mobile(s,2)
        for cmd in ('uit','aan'):
            s.change(cmd);assert not s.recent()[1]
        a.phase(5);end();assert not s.recent()[1]
        begin();s.change('wis');end();assert not s.recent()[1]
        s.change('uit');begin();end();assert s.recent()==(0,[])
        s.change('aan')
        for i in range(25):begin();end()
        assert len(s.recent()[1])==t.KEEP
        clean(h)
        with patch.object(t,'stamp',return_value=t.stamp()+t.HOURS*3600000+1):
            assert not s.recent()[1]
        begin()
        for i in range(1,800):
            a.take(31,[[i*405,0,48],[i*405+2,0,43]],i,0)
            a.choice(canary,canary,canary,True,200,1,2,0,0,9,False)
        a.end(21)
        d=s.recent()[1][0]
        assert len(d['rows'])==t.CAP and d['events']>2000 and d['rows'][0][2]==1 and d['rows'][-1][3]==799
        assert 'overgeslagen' in str(t.command(s,['1']))
        clean(h)
        s.change('wis')
        target=Path(h)/'private';target.write_text(canary)
        name=s.base/('%d-0.json'%t.stamp())
        name.symlink_to(target);assert not s.recent()[1] and target.read_text()==canary
        name.write_text(json.dumps({**d,'unexpected':canary}));name.chmod(0o600)
        assert not s.recent()[1] and not name.exists()
        name.write_bytes(b'9'*(t.LIMIT+1));name.chmod(0o600)
        assert not s.recent()[1]
        # Corrupt timestamps, arbitrary labels and unknown event IDs are ignored.
        begin();a.take(31,[[True,1,13],[53,canary,8],[67,1,9000],[75,2,13,canary]],2,1)
        a.choice({},[],{},False,True,'bad',None,9999,100,False,True)
        a.stop(31,[[185,1,40]],'vastgelopen',0,[1000,1,4,100,0,300],[100]*12)
        d=s.recent()[1][0];assert not d['phases'] and not d['reject'] and d['gaps']>=1
        assert t.checked(d) and canary not in str(t.command(s,['1']))
        clean(h)
    print('OK • disabled, cleared, no resurrection, private files, expiry, 12 tasks, 150 rows, malformed and symlink protection')
def contention():
    with tempfile.TemporaryDirectory() as h:
        a=t.Trace(h);s=a.store
        def step():
            a.take(31,[[0,0,1],[40,0,43]],1,0)
            a.choice('choose','nav','',True,6,0,0,0,1,1,False)
        def stop():
            a.stop(31,[[100,0,9],[152,0,39]],'klaar',1,[154,0,1,0,0,6],[])
        for where in ('start','end','all'):
            s.change('wis')
            if where=='end':step()
            with s.lock():
                if where!='end':step()
                if where!='start':
                    stop();a.retry();assert len(a.pending)==1
            if where=='start':stop()
            a.retry();assert not a.pending
            rows=s.recent()[1]
            assert len(rows)==1 and rows[0]['events']==5 and rows[0]['steps']==1
            assert rows[0]['source']==3 and rows[0]['local']==1 and rows[0]['gaps']==0
        for action in ('wis','uit'):
            s.change('aan')
            with s.lock():step();stop()
            assert len(a.pending)==1
            s.change(action);s.change('aan');a.retry()
            assert not a.pending and not s.recent()[1]
        # A long reader cannot make the backlog grow or return obsolete jobs.
        with s.lock():
            for _ in range(20):step();stop()
            assert len(a.pending)==3
        with patch.object(t.time,'monotonic',return_value=time.monotonic()+5):a.retry()
        assert not a.pending and not s.recent()[1]
        # Two starts in the same millisecond still create two histories.
        b=t.Trace(h)
        with patch.object(t,'stamp',return_value=t.stamp()),patch.object(t,'save',wraps=t.save) as save:
            step();b.take(31,[[0,0,1],[40,0,43]],1,0)
            assert save.call_count==2 and b.path!=a.path
            stop();b.end(21)
        assert len(s.recent()[1])==2
        clean(h)
    print('OK • concurrent reader, pending stop, opt out during contention, deadline, same-ms collision, single initial write')
def replays():
    import private_debug as private
    with tempfile.TemporaryDirectory() as h,tempfile.TemporaryFile() as temp:
        s=link.Session(temp.fileno(),'9'*32)
        s.brain=live.Brain(Fake,accelerate=False)
        s.trace=t.Trace(h)
        store=s.trace.store
        def ask(*args):return '\n'.join(t.command(store,['prive',*args]))
        def send(kind,**op):
            with contextlib.redirect_stdout(io.StringIO()):
                s.process(dict(v=1,key=s.key,seq=s.last+1,kind=kind,**op))
                return link.read_frame(temp.fileno(),link.REPLY)
        frame=b'\xff\xd8'+canary.encode()+b'\xff\xd9'
        shape=[31,29,25,1,1,3,1]
        def one(**attrs):
            Fake.replies=[raw]
            req=fake(1,[[0,0,1],[50,0,43]],claim='Open '+canary+' en zoek '+canary)
            req.update(vision=True,images=[len(frame)],testShape=shape)
            req.update(attrs)
            os.pwrite(temp.fileno(),frame,link.MEDIA)
            result=send('step',**req)
            assert result['kind']=='decision',result
            assert send('stop',report='vastgelopen',count=1,trail=[[510,0,40]])['kind']=='ready'
        assert send('link',client=78,controls=True,capture=True)['kind']=='ready'
        assert 'eerst' in ask('aan')
        assert store.test_mode(True)
        one()
        assert not private.ordered(store)
        assert 'tot' in ask('aan')
        one(trail=[[0,0,2],[50,0,43]])
        one(vision=False,images=[])
        one(testShape=None)
        one(testShape=[0])
        one(goal='Controleer de verificatiecode van Menu')
        assert not private.ordered(store)
        one()
        assert canary in ask('toon','1'),ask()
        p=private.ordered(store)[0]
        assert p.with_suffix('.jpg').read_bytes()==frame
        assert p.stat().st_mode&0o077==0 and p.with_suffix('.jpg').stat().st_mode&0o077==0
        assert s.key not in p.read_text() and 'testShape' not in p.read_text()
        assert all(canary not in str(value) for value in (store.recent(),ask('lijst'),ask(),t.mobile(store,8),t.mobile(store,3)))
        with patch.object(private,'KEEP',2):
            for _ in range(3):one()
        assert len(private.ordered(store))==len(list(store.base.glob('replay-*.jpg')))==2
        old=s.trace.replay_ticket
        with patch.object(private,'clock',return_value=old[2]):
            assert 'uit' in ask()
        assert not list(store.base.glob('replay-*'))
        for event in ('testoff','clear','global','private'):
            store.test_mode(True)
            ask('aan');one()
            assert private.ordered(store)
            if event=='testoff':t.mobile(store,10)
            elif event=='clear':store.clear_tests()
            elif event=='global':store.change('wis')
            else:ask('uit')
            assert not list(store.base.glob('replay-*'))
        clean(h)
    print('Opt-in replay • original session, STOP, masked image, separate history, limit, expiry and revocation')

def results():
    d=dict(kind=1,status=1,source=3,known=1,steps=1,ms=143,client=79,start=t.stamp(),touched=t.stamp(),
           gaps=0,rows=[[41,0,33],[60,0,39]])
    launch=dict(d,kind=4,rows=[[41,0,36],[60,0,39]])
    assert t.outcome(d)==t.outcome(launch)=='bevestigd'
    for k in (0,2,3):assert t.outcome(dict(d,kind=k)) is None
    for extra in (dict(source=2),dict(status=17),dict(kind=1,rows=launch['rows']),dict(known=0),dict(gaps=1),
                  dict(steps=0),dict(rows=[[41,0,34],[60,0,39]]),dict(rows=[[41,0,33],[50,0,6],[60,0,39]])):
        assert t.outcome(dict(d,**extra))!='bevestigd'
    tests=[dict(d,kind=2)]*99
    assert t.practical(tests)==[]
    cases=[d,launch,dict(d,status=2),dict(d,status=0),dict(d,status=3),dict(d,status=17),
           dict(d,source=2),dict(d,source=0),dict(d,status=16)]
    summary=t.practical(tests+cases,True)
    assert '2/6 bevestigd (33,3%)' in summary[0] and '1 alleen modelclaim' in summary[1]
    assert '1 STOP' in summary[1] and '2 bezig' in summary[1]
    assert t.practical(cases,True)==summary
    print('Real outcome cohorts • independent proof, excluded fixtures, interruptions and unknown claims')

def cli():
    with tempfile.TemporaryDirectory() as h:
        home=Path(h)
        program=src/'.local/share/ai/live_trace.py'
        def invoke(*args):return subprocess.check_output([sys.executable,str(program),*args],env={**os.environ,'HOME':h},text=True)
        a=t.Trace(home/'.local/share/ai')
        a.stop(31,[[0,1,4],[30,1,6],[110,1,34],[130,1,39]],'klaar',1,[146,0,1,110,0,0],[36,0,110]+[0]*9)
        assert 'zoekterm op pagina' in invoke('1') and 'controle op toestel' in invoke('lijst')+invoke()
        assert 'gewist' in invoke('uit') and 'staat uit' in invoke()
        assert 'volgende' in invoke('aan') and 'geen gemeten' in invoke()
    print('OK • CLI reads only its own task history, can opt out and erase')
if __name__=='__main__':
    source=(src/'ai-knop/RunSignals.java').read_text()
    for name,n in re.findall(r'static final int ([A-Z_]+)=(\d+);',source):
        if name!='MAX':assert re.search(r'# '+str(n)+' '+name+'$',Path(t.__file__).read_text(),re.M)
    privacy_signals();run();test_session();replays();results();test_readout_counts();test_window_comparison();test_phase_timing();reading_trace();long_test();storage();contention();cli()
    with tempfile.TemporaryDirectory() as h:
        for i,op in enumerate(({},dict(withoutImageButton=True),dict(vision=True),
                 dict(vision=True,browserPlan=canary),dict(canInspect=True)),1):
            t1=t.Trace(Path(h));t1.take(71,[[0,0,1],[9,0,43]],1,0)
            t1.choice('wait','','herstel',False,1200,0,1,32,1,2,op.get('vision',False),12,'',t.image_start(op))
            t1.take(71,[[1211,0,14],[1230,0,6],[1290,0,43]],2,0)
            t1.choice('ask','','route',False,1500,0,1,32,1,2,op.get('vision',False),2)
            t1.stop(71,[[2800,0,40]],'vastgelopen',1,[],[])
            job=t1.store.recent()[1][0]
            text=' '.join(t.verdict(job))
            assert t.IMAGE_START[i] in text and 'Zoekterm afgewezen' in text and 'Onderweg' in text,text
            clean(h)
    print('OK • distinction between unavailable evidence and explicit no-image button')
