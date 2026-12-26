"""Measure wakeups of a private unlinked connection on this device. The client
has its own file description, as it would through the Termux provider."""
import os,tempfile,sys,time,threading,statistics
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import model_link as m
class Measured(m.Session):
    reads=0
    def incoming(self):
        self.reads+=1;return super().incoming()
def trial(fallback):
    with tempfile.TemporaryDirectory() as h:
        fn=Path(h)/'slot'
        a=os.open(fn,os.O_CREAT|os.O_RDWR,0o600);b=os.open(fn,os.O_RDWR)
        s=Measured(a,'d'*32,ttl=9);s.path=fn
        proc=threading.Thread(target=s.loop);proc.start()
        def send(n,kind):
            t=time.monotonic()
            m.write_frame(b,0,dict(v=1,key=s.key,seq=n,kind=kind,client=11))
            while time.monotonic()<t+2:
                if m.read_frame(b,m.REPLY).get('seq')==n:return (time.monotonic()-t)*1000
                time.sleep(.0005)
            raise AssertionError('no reply')
        try:
            send(1,'link');assert not fn.exists()
            supported=s.events.fd>=0
            # Some Android/vendor kernels legitimately lack inotify.
            # Their fallback must still serve replies and terminate.
            time.sleep(.1);before=s.reads;time.sleep(.8);idle=s.reads-before
            samples=[send(n,'stop') for n in range(2,7 if fallback else 22)]
            if supported:
                assert idle==0,idle
                assert statistics.median(samples)<100
                os.close(b);b=-1
            else:
                m.write_frame(b,0,dict(v=1,key=s.key,seq=50,kind='bye'))
            proc.join(2)
            assert not proc.is_alive() and s.events is None
            print(('Event-driven' if supported else 'Polling fallback')+' idle reads in 800ms:',idle,'median %.2fms'%statistics.median(samples),'cleanup OK')
        finally:
            if b>=0:os.close(b)
            if proc.is_alive():proc.join(10)
            os.close(a)
trial(False)
original=m.SlotWatch.__init__
try:
    m.SlotWatch.__init__=lambda self,slot:setattr(self,'fd',-1)
    trial(True)
finally:m.SlotWatch.__init__=original
