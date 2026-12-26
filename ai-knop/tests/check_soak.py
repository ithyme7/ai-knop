"""One foreground link endurance test. No network, Android commands or real user data.

The short smoke test takes seconds. --eight-hours runs the real clock through
the standard eight-hour lease, then finishes a 100,000-action synthetic task.
Bursts exercise the framed transport without busy-polling a sleeping phone.
"""
import contextlib,os,resource,secrets,sys,tempfile,threading,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import model_link as m
import live_trace as t
import check_long_task as fixture
from live_route import CANON
from live_progress import receipt

clock=time.monotonic
boot=lambda:time.clock_gettime(time.CLOCK_BOOTTIME) if hasattr(time,'CLOCK_BOOTTIME') else clock()
def say(*args):
    print(time.strftime('%F %T'),*args,file=sys.__stdout__,flush=True)
class Link(m.Session):
    sent=None
    def process(self,msg):
        if self.sent is not None and msg!=self.sent:
            # Compare the received fixture before the production parser mutates it.
            diff=[name for name in set(msg)|set(self.sent) if msg.get(name)!=self.sent.get(name)]
            say('fixture transport mismatch',self.last,self.sent['seq'],msg.get('seq'),diff)
            raise AssertionError(('fixture transport mismatch',self.last,diff))
        super().process(msg)
        with self.idle:
            self.completed=msg['seq']
            self.idle.notify_all()
    def reply(self,kind,**values):
        if kind=='error':
            import traceback
            say('fixture error',self.last,values.get('answer',''),'closed',self.closed,
                'remaining',round(self.until-clock(),2),'connected',self.connected)
            if sys.exception():traceback.print_exc(file=sys.__stdout__)
        super().reply(kind,**values)
        if kind!='busy':self.changed.set()
def run(extended,minutes=480,load=False):
    ttl=minutes*60 if extended else 22 if load else 3
    duration=ttl+(60 if extended else 6 if load else 1)
    groups=501 if extended else 121 if load else 9
    fixture.N=N=100000 if extended else 16000 if load else 512
    with tempfile.TemporaryFile() as temp,tempfile.TemporaryDirectory() as h,open(os.devnull,'w') as discard,contextlib.redirect_stdout(discard):
        fd=temp.fileno()
        start=clock();real=boot()
        link=Link(fd,secrets.token_hex(16),ttl=ttl)
        link.changed=threading.Event()
        link.idle=threading.Condition()
        link.completed=0
        link.trace=t.Trace(h)
        link.brain=m.live_brain.Brain(fixture.Replay)
        link.process(dict(seq=1,kind='link',client=31,controls=True,capture=False))
        assert link.connected
        exc=[]
        def consume():
            try:link.loop()
            except BaseException as e:exc.append(e)
            finally:link.changed.set()
        worker=threading.Thread(target=consume,daemon=True)
        worker.start()
        seq=1
        def send(kind,**values):
            nonlocal seq
            seq+=1
            link.changed.clear()
            link.sent=dict(v=1,key=link.key,seq=seq,kind=kind,**values)
            m.write_frame(fd,0,link.sent)
            assert link.changed.wait(35),('timeout',seq,link.last,round(clock()-start))
            if exc:raise exc[0]
            reply=m.read_frame(fd,m.REPLY)
            assert reply and reply['seq']==seq and reply.get('kind') not in ('busy','error'),(seq,reply.get('kind'))
            return reply
        op=dict(run='4'*32,goal='Controleer de volgende kaartbladen en eindig in Atlas',apps=['Atlas'],
                current=0,mode='assist',vision=False,task=True,last='',images=[])
        times=[];late=0;ms=0;largest=0
        def summary(i):
            mem=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            ordered=sorted(times)
            try:current=int(Path('/proc/self/statm').read_text().split()[1])*os.sysconf('SC_PAGE_SIZE')//1024
            except (OSError,ValueError,IndexError):current=-1
            pct=[round(ordered[int((len(ordered)-1)*p)]/1e6,3) for p in (.5,.95,.99,1)]
            say('actions',i,'monotonic',round(clock()-start,2),'elapsed',round(boot()-real,2),
                'post-lease',late,'rtt_ms_50_95_99_max',pct,'rss_KiB',current,'peak_KiB',mem,'cpu_s',round(time.process_time(),2),'trace_max_bytes',largest)
        try:
            say('start','extended' if extended else 'load' if load else 'smoke','ttl',ttl,'actions',N,'bursts',groups)
            i=0
            for b in range(groups):
                target=start+duration*b/(groups-1)
                gap=target-clock()
                if gap>0:time.sleep(gap)
                while i<N*(b+1)//groups:
                    i+=1
                    now=clock()
                    if now>=link.until:late+=1
                    ms=int((now-start)*1000)
                    trail=([[0,0,2]] if i==1 else [[ms,0,9],[ms,0,48]])
                    label=CANON[i%40]
                    before=time.perf_counter_ns()
                    r=send('step',tick=i,options=[dict(type='nav',label=label),dict(type='nav',label=CANON[(i+2)%40])],
                           trail=trail+[[ms,0,43]],**op)
                    times.append(time.perf_counter_ns()-before)
                    assert r['action']=='choose' and r['index']==1 and r['tick']==i and r['run']==op['run']
                    op['last']=receipt('nav',label,'','Atlas')
                # The reply slot is published before diagnostics. Never read
                # the producer's counters until it has completed this burst.
                with link.idle:assert link.idle.wait_for(lambda:link.completed==seq,timeout=5),('unfinished',i,seq,link.completed)
                state=(i,b,seq,link.last,round(clock()-start,1),round(link.until-clock(),1),
                       round(link.brain.until-clock(),1),link.connected,link.closed,link.lost_peer,
                       link.brain.tick,getattr(link.brain.task,'actions',None),getattr(link.brain.progress,'confirmed',None),
                       bool(getattr(link.brain.progress,'change',None)))
                assert link.trace is not None and link.trace.path is not None,state
                assert len(link.trace.d['rows'])<=t.CAP and link.trace.d['tick']==i and link.trace.d['model']==i,(state,link.trace.d['tick'],link.trace.d['model'])
                assert len(link.brain.progress.trail)<=32 and len(link.brain.server.objectives.facts)<=32
                assert link.brain.task.actions==i-1,('action mismatch',state)
                assert not link.ended(),('early end',state)
                largest=max(largest,link.trace.path.stat().st_size)
                if (b%10==0 if extended or load else b==0) or b==groups-1:summary(i)
            assert late>0 and clock()>=link.until and link.deadline()>clock()
            ms=int((clock()-start)*1000)
            r=send('step',tick=N+1,options=[dict(type='nav',label='Overzicht')],trail=[[ms,0,9],[ms,0,48],[ms,0,43]],**op)
            assert r['action']=='done' and link.brain.task.actions==N
            assert link.brain.server.objectives.proofs==[1,N+1]
            elapsed=int((clock()-start)*1000)
            r=send('stop',report='keten-gelukt',count=N,perf=[elapsed,N+1,N+1,0,0,0],
                   phases=[elapsed]+[0]*11,trail=[[elapsed,0,37]])
            worker.join(10)
            assert r['kind']=='ready' and not worker.is_alive() and not exc and link.ended()
            on,rows=link.trace.store.recent()
            assert on and len(rows)==1
            q=rows[0]
            assert q['steps']==N and q['tick']==N+1 and q['status']==5 and q['source']==1
            assert q['perf'][0]==elapsed and len(q['rows'])==t.CAP and q['gaps']==0
            say('PASS','accepted final proof after normal lease and closed','events',q['events'],'retained',len(q['rows']))
        finally:
            link.closed=True
            worker.join(4)
            if exc:raise exc[0]
if __name__=='__main__':
    import argparse
    flags=argparse.ArgumentParser()
    options=flags.add_mutually_exclusive_group()
    options.add_argument('--eight-hours',action='store_true')
    options.add_argument('--load',action='store_true')
    options.add_argument('--minutes',type=int,choices=range(5,481),metavar='N')
    args=flags.parse_args()
    run(args.eight_hours or bool(args.minutes),args.minutes or 480,args.load)
