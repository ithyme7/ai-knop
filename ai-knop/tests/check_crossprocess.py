"""Real JVM/Termux processes sharing one temporary file with synthetic data.
Inject incomplete reads in both directions. No app, network or personal data."""
from pathlib import Path
import argparse,contextlib,os,resource,secrets,subprocess as sp,sys,tempfile,time
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'.local/share/ai'))
import model_link as m
import live_trace as trace
from live_route import CANON
import check_long_task as fixture

GOAL='Controleer de volgende kaartbladen en eindig in Atlas'
LABELS=CANON[:36]
def out(*parts):
    print(time.strftime('%F %T'),*parts,file=sys.__stdout__,flush=True)
class Instrument(m.Session):
    turns=sent_bad=stops=0
    def process(self,msg):
        if msg['kind']=='step':
            i=self.turns+1
            assert msg['tick']==i and msg['seq']==i+1 and msg['goal']==GOAL
            assert msg['options'][0]['label']==LABELS[i%len(LABELS)]
            assert msg['options'][1]['label']==LABELS[(i+2)%len(LABELS)]
            assert msg['last']==('' if i==1 else 'Tik op ‘'+LABELS[(i-1)%len(LABELS)]+'’')
            assert msg['trail'][-1][-1]==43
            self.turns=i
        elif msg['kind']=='stop':
            assert self.turns==fixture.N+1 and self.brain.task.actions==fixture.N
            assert self.brain.server.objectives.proofs==[1,fixture.N+1]
            assert len(self.brain.progress.trail)<=32
            assert self.trace and self.trace.d and self.trace.d['tick']==self.turns
            self.stops+=1
        else:assert msg['kind']=='link'
        super().process(msg)
    def reply(self,kind,**values):
        if kind=='decision' and self.turns%233==8 and values.get('index')==1:
            # Give the reader an invalid intermediate version of a two-choice
            # response. Waiting is required; accepting option 2 fails the run.
            scratch=self.scratch.fileno()
            mock=dict(v=1,key=self.key,expires=self.expiry,seq=self.last,kind=kind,**values)
            m.write_frame(scratch,0,mock)
            mixed=os.pread(scratch,m.SLOT,0).replace(b'"index":1',b'"index":2',1)
            assert not m.decode_frame(mixed,True) and m.decode_frame(mixed[:-8])['index']==2
            assert os.pwrite(self.fd,mixed,m.REPLY)==len(mixed)
            self.sent_bad+=1
            time.sleep(.014 if self.sent_bad>1 else .055)
        super().reply(kind,**values)
def drive(minutes):
    assert 0<=minutes<470
    ttl=minutes*60 if minutes else 5
    post=53 if minutes else 2
    fixture.N=n=100000 if minutes else 512
    groups=501 if minutes else 9
    with tempfile.TemporaryDirectory() as h,open(os.devnull,'w') as silent,contextlib.redirect_stdout(silent):
        base=Path(h);slot=base/'link'
        sp.run(['javac','-cp',str(ROOT/'classes'),'-sourcepath',h,'-d',h,
                str(ROOT/'tests/TestLinkEndurance.java')],check=True,timeout=45)
        compiled=h+os.pathsep+str(ROOT/'classes')
        with open(slot,'x+b',buffering=0) as fd,tempfile.TemporaryFile() as temp:
            start=time.monotonic()
            s=Instrument(fd.fileno(),secrets.token_hex(16),ttl=ttl)
            s.path=slot;s.trace=trace.Trace(base);s.scratch=temp
            s.brain=m.live_brain.Brain(fixture.Replay)
            s.reply('hello')
            out('start','client 31','actions',n,'ttl',ttl,'post',post)
            p=sp.Popen(['java','-Xms8m','-Xmx52m','-cp',compiled,'nl.lokaal.aiknop.TestLinkEndurance',
                        slot,str(n),str(groups),str(post*1000),'|'.join(LABELS)],stdin=sp.DEVNULL,stdout=sys.__stdout__)
            try:
                s.loop()
                code=p.wait(timeout=10)
                assert code==0 and s.stops==1 and s.sent_bad>0,(code,s.stops,s.turns)
                assert not slot.exists() and not s.brain.active and s.brain.server is None
                on,rows=s.trace.store.recent()
                assert on and len(rows)==1
                item=rows[0]
                assert item['steps']==n and item['tick']==n+1 and item['status']==5 and item['source']==1
                assert not item['gaps'] and len(item['rows'])==trace.CAP and item['events']==4*n+4
                assert time.monotonic()>s.until and s.ended()
                out('PYTHON PASS','verified turns',s.turns,'invalid replies inserted',s.sent_bad,
                    'events',item['events'],'retained',len(item['rows']),'elapsed_s',round(time.monotonic()-start,3),
                    'cpu_s',round(time.process_time(),2),'rss_peak_KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
            finally:
                s.closed=True
                if p.poll() is None:
                    p.terminate()
                    try:p.wait(2)
                    except sp.TimeoutExpired:p.kill();p.wait()
if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('--minutes',type=int,default=0)
    drive(args.parse_args().minutes)
