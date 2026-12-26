"""Many short synthetic tasks on one eight-hour Termux connection.

Run manually. Optional --minutes spaces 100 bursts across one real-clock
session. Only private temporary descriptors are used. No Android activity,
screen reads, personal history, network, persistent job or real model.
"""
from pathlib import Path
import contextlib,gc,os,resource,secrets,sys,tempfile,threading,time,weakref
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import live_trace as trace
import model_link as m
import live_brain as live
from live_progress import receipt

clock=time.monotonic
def log(*args):
    print(time.strftime('%F %T'),*args,file=sys.__stdout__,flush=True)
def slots():
    return len(os.listdir('/proc/self/fd'))
def rss():
    return int(Path('/proc/self/statm').read_text().split()[1])*os.sysconf('SC_PAGE_SIZE')//1024
def stats(v):
    data=sorted(v)
    return [round(data[int((len(data)-1)*x)]*1000,3) for x in (.50,.95,1)]
def numeric(value):
    if type(value) is int:return True
    if type(value) is dict:return all(numeric(v) for v in value.values())
    if type(value) is list:return all(numeric(v) for v in value)
    return False

class Link(m.Session):
    def reply(self,kind,**values):
        super().reply(kind,**values)
        if kind!='busy':
            assert not self.replied.is_set(),('duplicate reply',self.last,kind)
            self.replied.set()

class Script(live.Server):
    def __init__(self,test):
        super().__init__()
        self.test=test
        test.created+=1
        test.alive.add(self)
        self.released=False
    def close(self):
        if not self.released:
            self.test.released+=1
            self.released=True
        super().close()
    def ask(self,r,images,cancel):
        t=self.test
        assert not self.released and not images and not cancel()
        assert r['actief']==t.app and r['gekozen_apps']==[t.app]
        assert 'trail' not in r and 'taaklog' not in str(r)
        if t.tick==1:assert not r.get('antwoord_op_vraag')
        mode=t.script.pop(0)
        if mode=='cancel':
            t.inflight.set()
            until=clock()+3
            while not cancel():
                if clock()>=until:raise AssertionError('STOP did not cancel the in-flight task')
                time.sleep(.001)
            # Even a late cooperative model returning a plausible action must
            # produce no new device decision after the STOP command.
            mode='choose'
        if mode=='disconnect':raise live.TemporaryFailure()
        if mode=='invalid':raise live.InvalidSelection()
        if mode=='answer':
            assert r['antwoord_op_vraag']['antwoord']=='Menu'
            mode='choose'
        if mode=='handoff':
            return dict(action='ask',reason='route',index=0,x=0,y=0,value='',answer='Nu ben jij aan zet. Tik zelf op de knop.')
        if mode=='ask':
            return dict(action='ask',reason='keuze',index=0,x=0,y=0,value='',answer='Wil je Menu of Help?')
        if mode=='early':mode='done'
        assert mode in ('choose','done')
        return dict(action=mode,index=int(mode=='choose'),x=0,y=0,value='',answer='Controle van '+t.app+'.')

class Cycles:
    def __init__(self,home,a,b):
        self.home=home;self.fd=b
        self.inflight=threading.Event()
        self.alive=weakref.WeakSet()
        s=self.s=Link(a,secrets.token_hex(16),ttl=8*3600)
        s.path=home/'pair'
        s.replied=threading.Event()
        s.brain=live.Brain(lambda:Script(self),accelerate=False)
        s.trace=trace.Trace(home)
        self.fail=[];self.seq=self.tasks=self.created=self.released=self.actions=0
        self.interrupts=[];self.timings=[];self.starts=[]
        self.previous_end=0;self.idle_gaps=[]
        self.thread=threading.Thread(target=self.worker,daemon=True)
    def worker(self):
        try:self.s.loop()
        except BaseException as e:
            self.fail.append(e)
            self.s.replied.set()
    def send(self,kind,*,wait=True,**args):
        self.seq+=1
        self.s.replied.clear()
        before=clock()
        m.write_frame(self.fd,0,dict(v=1,key=self.s.key,seq=self.seq,kind=kind,**args))
        if not wait:return
        assert self.s.replied.wait(5),('reply timeout',kind,self.seq)
        if self.fail:raise self.fail[0]
        answer=m.read_frame(self.fd,m.REPLY,True)
        assert answer.get('seq')==self.seq and answer.get('key')==self.s.key,(kind,self.seq,answer.get('kind'))
        assert answer.get('kind') not in ('busy','error'),(kind,self.seq,answer.get('kind'))
        self.timings.append(clock()-before)
        return answer
    def start(self):
        self.s.reply('hello')
        assert os.fstat(self.fd).st_size==m.REPLY+m.LIMIT+5
        assert m.read_frame(self.fd,m.REPLY)['kind']=='hello'
        self.thread.start()
        assert self.send('link',client=31,controls=True,capture=False)['kind']=='ready'
        assert not (self.home/'pair').exists()
    def stop(self,report,count=0,pause=False):
        self.at+=20
        final=[[self.at,0,21]] if pause else [[self.at,0,36],[self.at+1,0,38]] if report=='klaar' else []
        end=self.at+2
        a=self.send('stop',report=report,count=count,perf=[end,self.tick,self.tick,0,0,0],
                    phases=[end]+[0]*11,trail=final)
        assert a['kind']=='ready'
        brain=self.s.brain
        assert brain.server is None and brain.active is None and brain.progress is None and brain.task is None
        assert self.s.previous is None and self.s.pending is None
        assert self.released==self.created and not self.script,(self.tasks,self.script)
        if not pause:self.actions+=count
    def run(self,mode):
        self.tasks+=1
        self.app='Proefkaart'+str(self.tasks)
        self.tick=self.at=0
        self.inflight.clear()
        self.script=[]
        tag=secrets.token_hex(16)
        paused=False
        if mode=='interrupt':self.script=['cancel']
        elif mode=='handoff':self.script=['handoff','early','choose','done']
        elif mode in ('disconnect','invalid'):self.script=[mode,'choose','done']
        elif mode=='ask':self.script=['ask','answer','done']
        elif mode=='pause':self.script=['choose']
        else:self.script=['choose','done']
        last=''
        while self.script:
            self.tick+=1;self.at+=20
            pending=self.script[0]
            trail=[]
            if self.tick==1:trail=[[self.at-5,0,22 if paused else 1]]
            if pending=='done':trail+=[[self.at-4,0,9],[self.at-2,0,48]]
            extra={}
            if pending=='answer':
                extra['clarify']='Menu'
                trail+=[[self.at-4,0,23],[self.at-2,0,24]]
            data=dict(run=tag,images=[],current=0,tick=self.tick,mode='assist',vision=False,task=True,
                      goal='Tik op Menu',apps=[self.app],last=last,
                      options=[dict(type='nav',label='Menu'),dict(type='nav',label='Help')],
                      trail=trail+[[self.at,0,43]],**extra)
            if pending=='cancel':
                self.send('step',wait=False,**data)
                assert self.inflight.wait(2)
                assert m.read_frame(self.fd,m.REPLY,True)['kind']=='busy'
                start=clock()
                self.stop('gestopt')
                self.interrupts.append(clock()-start)
                return
            a=self.send('step',**data)
            assert a['tick']==self.tick and a['run']==tag and a['kind']=='decision'
            expected={'choose':'choose','answer':'choose','ask':'ask','done':'done'}.get(pending,'wait')
            assert a['action']==expected,(mode,pending,a['action'])
            if expected=='ask':last='De gebruiker heeft de vraag beantwoord. Beoordeel dit scherm opnieuw.'
            if expected=='wait':last='Wacht op de app'
            if expected=='choose':
                assert a['index']==1
                last=receipt('nav','Menu','',self.app)
                if mode=='pause' and not paused:
                    self.stop('pauze',pause=True)
                    self.tick=0;paused=True;tag=secrets.token_hex(16)
                    self.script=['choose','done']
                    last='De gebruiker heeft hervat. Controleer de huidige situatie.'
        self.stop('klaar',1)
        if mode=='duplicate':
            # Replaying an earlier device frame must not advance sequence or
            # resurrect the closed context. Then ask for a fresh history.
            self.s.replied.clear()
            m.write_frame(self.fd,0,dict(v=1,key=self.s.key,seq=self.seq-1,kind='step',**data))
            assert not self.s.replied.wait(.012) and self.s.brain.active is None
    def burst(self):
        now=clock()
        if self.previous_end:self.idle_gaps.append(now-self.previous_end)
        assert self.send('availability',controls=True,capture=False)['kind']=='ready'
        if self.previous_end:self.starts.append(self.timings[-1])
        for mode in ('normal','handoff','ask','disconnect','interrupt','pause','invalid','duplicate',
                     'interrupt','normal','ask','handoff'):
            self.run(mode)
        for option in (1,2,3):
            reply=self.send('history',option=option)
            assert reply['action']=='none' and self.app not in reply['answer'] and 'Proefkaart' not in reply['answer']
        on,records=self.s.trace.store.recent()
        assert on and len(records)==12 and sum(d['status']==2 for d in records)==2
        assert all(trace.checked(d) and numeric(d) and d['steps']==int(d['status']==1) for d in records)
        assert all(d['source']==2 for d in records if d['status']==1)
        assert self.s.trace.d is None and self.s.trace.pending==[]
        gc.collect()
        assert len(self.alive)==0,('model object retained',len(self.alive))
        assert not self.fail and self.thread.is_alive()
        self.previous_end=clock()
    def end(self):
        try:
            if self.thread.is_alive():
                self.send('bye',wait=False)
                self.thread.join(3)
                assert not self.thread.is_alive()
            if self.fail:raise self.fail[0]
            assert self.s.closed and self.s.events is None
        finally:
            self.s.closed=True
            self.thread.join(2)
    def report(self,begin):
        log('tasks',self.tasks,'actions',self.actions,'inflight_stop',len(self.interrupts),
            'roundtrips',len(self.timings),'rtt_ms_50_95_max',stats(self.timings),
            'stop_ms_50_95_max',stats(self.interrupts),'fdes',slots(),'rss_KiB',rss(),
            'cpu_s',round(time.process_time(),2),'elapsed_s',round(clock()-begin,2))
def main(minutes,bursts):
    assert 0<=minutes<=465 and 1<=bursts<=1000
    before=slots()
    with tempfile.TemporaryDirectory() as h,open(os.devnull,'w') as silent,contextlib.redirect_stdout(silent):
        base=Path(h);f=base/'pair'
        with open(f,'w+b') as a,open(f,'r+b') as b:
            test=Cycles(base,a.fileno(),b.fileno())
            test.start()
            baseline=slots()
            try:
                begin=clock()
                log('start','client',test.s.client,'bursts',bursts,'minutes',minutes)
                for n in range(bursts):
                    deadline=begin+n*minutes*60/max(1,bursts-1)
                    if clock()<deadline:time.sleep(max(0,deadline-clock()))
                    test.burst()
                    assert slots()==baseline,('descriptors',baseline,slots())
                    if n%10==0 or n==bursts-1:test.report(begin)
            finally:test.end()
    assert before==slots(),('leaked descriptors',before,slots())
    log('PASS','one private connection, no repeated actions, clean STOP, no cross-task model or descriptor retention',
        test.created,'model instances released')
    if test.starts:log('idle_periods',len(test.starts),'shortest_s',round(min(test.idle_gaps),2),
                       'next_reply_ms_50_95_max',stats(test.starts),'peak_KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--minutes',type=int,default=0)
    parser.add_argument('--bursts',type=int,default=2)
    args=parser.parse_args()
    main(args.minutes,args.bursts)
