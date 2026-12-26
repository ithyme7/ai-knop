"""Measure the optional local playback recorder in isolation. No model or real phone actions."""
import tempfile,time,sys,resource
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import live_trace as t
def pct(times,q):
    return round(sorted(times)[int(q*(len(times)-1))]/1000,1)
def timespan(data):return tuple(pct(data,p) for p in (.5,.95,.99,1))
def main():
    with tempfile.TemporaryDirectory() as h:
        a=t.Trace(h)
        # No model or Android work included. Start/stop include actual private file I/O.
        begins=[];ends=[];rounds=[];snap=[]
        for i in range(50):
            start=time.perf_counter_ns()
            a.take(31,[[0,0,1],[29,0,43]],1,0)
            a.choice('choose','nav','',True,1,1,2,0,1,6,False)
            middle=time.perf_counter_ns()
            a.stop(31,[[60,0,9],[65,0,39]],'klaar',1,[70,0,2,30,0,3],[20,17,30,0,3,0,0,0,0,0,0,0])
            end=time.perf_counter_ns()
            begins.append(middle-start);ends.append(end-middle)
        n=100000
        a.take(31,[[0,0,1],[12,0,43]],1,0)
        a.choice('choose','nav','',True,1,1,2,0,1,6,False)
        start=time.perf_counter()
        for tick in range(2,n+2):
            k=tick%3
            event=tick*185
            start_ns=time.perf_counter_ns()
            if tick%1000==0:a.flushed=-1 # force a real snapshot for 100 samples
            a.take(31,[[event,k,9],[event+72,k,48],[event+91,k,43]],tick,k)
            a.choice('choose' if tick<=n else 'done','nav' if tick<=n else '','',
                     True,1,1,2,0,1,6,False)
            elapsed=time.perf_counter_ns()-start_ns
            (snap if tick%1000==0 else rounds).append(elapsed)
            if tick%4000==0:
                assert a.path.stat().st_size<t.LIMIT and a.d['tick']==tick and len(a.d['rows'])==t.CAP
        a.stop(31,[[event+101,k,39]],'klaar',n,[event+111,0,200002,1,0,2],[])
        elapsed=time.perf_counter()-start
        on,records=a.store.recent()
        last=records[0]
        assert len(records)==t.KEEP and last['steps']==n and last['local']==n+1 and last['gaps']==0
        assert last['events']==4*n+4 and len(last['rows'])==t.CAP
        print('Recorder on Termux • elapsed %.3fs at 100k synthetic actions • %d signals, %d retained'%(elapsed,last['events'],len(last['rows'])))
        for title,series in [('start',begins),('normal',rounds),('snapshot',snap),('stop',ends)]:
            print(title,len(series),'observations · microseconds p50 p95 p99 max',*timespan(series))
        print('Private playback files • bytes',sum(p.stat().st_size for p in a.store.base.iterdir()))
if __name__=='__main__':main()
