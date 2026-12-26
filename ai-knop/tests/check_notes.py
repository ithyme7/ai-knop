"""Synthetic document, actual transport, UTF-8 receiver and STOP. Does not launch Notes."""
from pathlib import Path
import tempfile,sys,subprocess,time,threading,os
from unittest.mock import patch
src=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(src.parent/'.local/share/ai'))
import model_link as m,note_writer as n
goal='schrijf een essay van 20k woorden zo snel mogelijk op mn toetsenbord in notities'
for t in ('20k woorden','20 k woorden','20.000 woorden','20 000 woorden','20000 words','20 duizend woorden'):
    assert n.requested(t)==20000,t
try:n.requested('20001 woorden')
except n.LiveError:pass
else:raise AssertionError()
lock=threading.Lock()
started=set()
hold=threading.Event()
def fake(self,q,form,cancel):
    if form==n.PLAN:
        if not q['aanvulling']:return dict(action='question',message='Welk onderwerp?')
        return dict(action='write',brief='Schrijf',sections=[str(i) for i in range(q['aantal_delen'])])
    with lock:started.add(q['deel'])
    if hold.is_set():
        while not cancel():time.sleep(.005)
        raise n.Interrupted()
    time.sleep(.002*(3-q['deel']%3))
    return dict(text='Deel%d '%q['deel']+'test '*(q['woorden_in_dit_deel']-2)+'café.')
with tempfile.TemporaryDirectory() as d,patch.object(n.Writer,'generate',fake):
    path=Path(d)/'q'
    with open(path,'w+b') as a,open(path,'r+b') as b:
        client=b.fileno();s=m.Session(a.fileno(),'c'*32);s.path=path
        seq=0
        def put(kind,**extra):
            global seq
            seq+=1
            m.write_frame(client,0,dict(v=1,key=s.key,seq=seq,kind=kind,**extra))
        def get():
            until=time.monotonic()+3
            while time.monotonic()<until:
                result=m.read_frame(client,m.REPLY)
                if result.get('seq')==seq and result.get('kind') not in ('busy','writing'):return result
                time.sleep(.004)
            raise AssertionError('timeout')
        loop=threading.Thread(target=s.loop);loop.start()
        try:
            put('link',client=23);assert get()['notes']==1
            put('note',goal=goal,detail='',images=[]);assert get()['kind']=='error'
            put('note',goal=goal,detail='');assert get()['clarify'] is True
            start=time.monotonic()
            put('note',goal=goal,detail='Taal');r=get()
            data=os.pread(client,r['size'],m.MEDIA)
            assert r['words']==r['target']==20000 and len(data)>100000
            assert len(started)==22
            print('20k simulated text',len(data),'bytes',round(1000*(time.monotonic()-start)),'ms including simulated delay')
            output=Path(d)/'note';output.write_bytes(data)
            subprocess.run(['java','-cp','classes:tests','nl.lokaal.aiknop.TestNotes',str(output)],cwd=src,check=True)
            os.ftruncate(client,m.MEDIA);started.clear();hold.set()
            put('note',goal=goal,detail='Taal')
            deadline=time.monotonic()+2
            while len(started)!=3 and time.monotonic()<deadline:time.sleep(.01)
            assert len(started)==3
            start=time.monotonic();put('stop');assert get()['kind']=='ready'
            assert os.fstat(client).st_size==m.MEDIA
            print('STOP during three active sections',round(1000*(time.monotonic()-start)),'ms')
            put('note',goal=goal,detail='');assert get()['clarify'] is True
        finally:
            put('bye');loop.join(3);assert not loop.is_alive()
