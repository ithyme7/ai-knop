"""Time a real three-frame local route through two open file descriptions.
This tests Termux overhead only. There are no apps, model calls or taps."""
import contextlib,os,secrets,statistics,sys,tempfile,threading,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import model_link as m
from live_route import CANON

class NoServer:
    def close(self):pass
    def ask(self,*args):raise AssertionError('Local route tried to use a model')

def trial(count,polling):
    results=[]
    watch=m.SlotWatch
    with tempfile.TemporaryDirectory() as h,open(os.devnull,'w') as discard,contextlib.redirect_stdout(discard):
        fn=Path(h)/'slot'
        with open(fn,'w+b') as a,open(fn,'r+b') as b:
            peer=watch(b.fileno())
            session=m.Session(a.fileno(),secrets.token_hex(16),ttl=35);session.path=fn
            session.brain=m.live_brain.Brain(NoServer)
            seq=0
            def send(kind,want,**kw):
                nonlocal seq
                seq+=1
                end=time.monotonic()+2
                m.write_frame(b.fileno(),0,dict(v=1,key=session.key,seq=seq,kind=kind,**kw))
                while time.monotonic()<end:
                    msg=m.read_frame(b.fileno(),m.REPLY)
                    if msg.get('seq')==seq and msg.get('kind')!='busy':
                        assert msg.get('kind')==want
                        return msg
                    peer.wait(.05,.0005)
                raise AssertionError('No response')
            class Poll(watch):
                def __init__(self,slot):self.fd=self.wake=-1
            if polling:m.SlotWatch=Poll
            worker=threading.Thread(target=session.loop);worker.start()
            try:
                send('link','ready',client=13,controls=True)
                assert not fn.exists() and (session.events.fd<0)==polling
                for i in range(count):
                    a1,a2,end,decoy=[CANON[(i+j)%len(CANON)] for j in (0,7,13,20)]
                    goal=f'Open {a1} en kies {a2}. Stop zodra je {end} ziet.'
                    common=dict(instant=True,goal=goal,run=secrets.token_hex(16),apps=['Reader'],current=0,
                                mode='assist',vision=False,images=[])
                    t=time.perf_counter()
                    for n,(name,last) in enumerate([(a1,''),(a2,'Tik op ‘'+a1+'’'),(end,'Tik op ‘'+a2+'’')],1):
                        labels=[decoy,name] if (n+i)%2 else [name,decoy]
                        result=send('step','decision',tick=n,last=last,seen=[name],
                            options=[dict(type='nav',label=x) for x in labels],**common)
                        assert result['run']==common['run'] and result['tick']==n and result['local']
                        assert result['action']==('done' if n==3 else 'choose')
                        assert result['index']==(0 if n==3 else labels.index(name)+1)
                    results.append((time.perf_counter()-t)*1000)
                    send('stop','ready',count=2)
                    assert not session.brain.progress and not session.brain.server
            finally:
                session.closed=True;worker.join(2)
                m.SlotWatch=watch;peer.close()
                assert not worker.is_alive()
    print(('Polling' if polling else 'Event-driven'),count,'runs of 3 decisions, transport only, median %.2f ms, p95 %.2f ms, max %.2f ms'%(
        statistics.median(results),sorted(results)[int(.95*(len(results)-1))],max(results)))

trial(200,False)
if '--compare' in sys.argv:trial(10,True)
