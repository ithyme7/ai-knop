"""Verify STOP while a turn is in flight, through the private transport.
Optional --model checks a new temporary, read-only Codex worker. Only fixed
test buttons are sent. There is no Android activity or UI automation here."""
from pathlib import Path
import os,secrets,sys,tempfile,threading,time
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import model_link as m,live_brain as live

inflight=threading.Event()
workers=[]
class Client(live.PhoneServer):
    def rpc(self,method,params):
        x=super().rpc(method,params)
        if method=='turn/start':
            workers.append((self.p,Path(self.temp.name)))
            inflight.set()
        return x
    def ask(self,request,images,cancel):
        if '--model' in sys.argv:return super().ask(request,images,cancel)
        inflight.set()
        end=time.monotonic()+3
        while time.monotonic()<end:
            if cancel():raise live.Interrupted()
            time.sleep(.005)
        raise AssertionError('STOP did not cancel')

with tempfile.TemporaryDirectory() as h:
    fn=Path(h)/'slot'
    with open(fn,'w+b') as a,open(fn,'r+b') as b:
        fd=b.fileno()
        session=m.Session(a.fileno(),secrets.token_hex(16),ttl=35)
        session.brain=live.Brain(Client)
        session.path=fn
        def write(seq,kind,**data):
            m.write_frame(fd,0,dict(v=1,key=session.key,seq=seq,kind=kind,**data))
        def receive(seq,kind):
            end=time.monotonic()+4
            while time.monotonic()<end:
                msg=m.read_frame(fd,m.REPLY)
                assert msg.get('kind')!='decision','cancelled step returned'
                if msg.get('seq')==seq:
                    assert msg.get('kind')==kind,msg.get('kind')
                    return
                time.sleep(.001)
            raise AssertionError('no reply')
        worker=threading.Thread(target=session.loop);worker.start()
        try:
            write(1,'link',client=13,controls=True)
            receive(1,'ready')
            assert not fn.exists()
            write(2,'step',tick=1,run=secrets.token_hex(16),mode='assist',vision=False,images=[],
                  apps=['Oefenscherm'],goal='Vind de uitleg over kleurinstellingen.',current=0,
                  prior=dict(goal='Wat kan ik hier aanpassen?',answer='Er zijn kleurinstellingen.'),seen=[],
                  options=[dict(type='nav',label=x) for x in ('Menu','Zoeken','Help')])
            assert inflight.wait(24)
            assert m.read_frame(fd,m.REPLY).get('kind')=='busy'
            t=time.monotonic();write(3,'stop',count=0,report='gestopt')
            receive(3,'ready')
            elapsed=time.monotonic()-t
            assert session.brain.server is None and session.brain.progress is None
            assert session.brain.active is None and session.brain.followup is None
            assert session.brain.route is None and session.previous is None
            if '--model' in sys.argv:
                assert workers and all(p.poll() is not None and not d.exists() for p,d in workers)
            time.sleep(.18)
            receive(3,'ready')
            print('In-flight STOP to link ready %.1f ms, no action returned, context discarded, real workers closed %d'%(elapsed*1000,len(workers)))
        finally:
            session.closed=True
            worker.join(4)
            assert not worker.is_alive()
            session.brain.close()
