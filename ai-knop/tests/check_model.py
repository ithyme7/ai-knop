"""Loopback test through the actual Java frame encoder, the Termux link and a test model.
Pass --live-test explicitly for a two-turn arithmetic smoke test with the real account.
"""
from pathlib import Path
import os,json,subprocess as sp,sys,tempfile,threading,time
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'.local/share/ai'))
import model_link as m

def java(which,data):
    r=sp.run(['java','-cp','classes:tests','nl.lokaal.aiknop.TestAssistant',which],
             input=data,stdout=sp.PIPE,timeout=8,check=True)
    return r.stdout
def run(live):
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'test.bin'
        fd=os.open(path,os.O_CREAT|os.O_RDWR|os.O_EXCL,0o600)
        session=m.Session(fd,'c1'*16,ttl=180)
        session.path=path;session.reply('hello')
        def send(seq,kind,**args):
            frame=json.dumps(dict(v=1,key=session.key,seq=seq,kind=kind,**args),ensure_ascii=False).encode()
            packet=java('pack',frame)
            os.pwrite(fd,packet,0)
        def receive(seq,kind,wait=5):
            limit=time.monotonic()+wait
            while time.monotonic()<limit:
                obj=m.read_frame(fd,m.REPLY,checked=seq>0)
                if obj.get('seq')==seq and obj.get('kind')==kind:
                    data=os.pread(fd,m.SLOT,m.REPLY)
                    fromjava=json.loads(java('unpack' if seq else 'decode',data))
                    assert fromjava==obj
                    return obj
                if obj.get('kind')=='error' and seq==obj.get('seq') and kind!='error':raise AssertionError(obj['answer'])
                time.sleep(.02)
            raise AssertionError('timeout '+str(seq)+' '+kind)
        assert receive(0,'hello')['expires']>0
        worker=threading.Thread(target=session.loop,daemon=True);worker.start()
        try:
            send(1,'link',client=31,controls=True,capture=False);receive(1,'ready');assert not path.exists()
            send(2,'ask',question='Hoeveel is 41 plus 12? Geef alleen het getal.',labels=[])
            a=receive(2,'answer',90)
            assert '53' in a['answer'] and a['action']=='none',a
            send(3,'ask',question='Tel 9 op bij je vorige antwoord. Geef alleen het getal.',labels=[],follow=True)
            b=receive(3,'answer',90)
            assert '62' in b['answer'] and b['action']=='none',b
            print(('REAL MODEL' if live else 'fixture')+' • two-turn result',a['answer'],'→',b['answer'],flush=True)
            send(4,'stop');receive(4,'ready')
            assert session.previous is None
            if not live:
                send(5,'ask',question='Wat was mijn antwoord?',labels=[],follow=True)
                receive(5,'error')
                send(6,'ask',question='Wijs iets aan.',labels=['Zoeken'])
                c=receive(6,'answer')
                assert c['action']=='point' and c['index']==1
                send(7,'ask',question='Trage vraag',labels=[])
                receive(7,'busy')
                send(8,'stop');receive(8,'ready')
                assert session.previous is None
                send(9,'ask',question='regel\nklik',labels=[])
                receive(9,'error')
                send(10,'ask',question='Controleer dit',labels=['1234'])
                receive(10,'error')
                # A stale prompt is never run again.
                send(6,'ask',question='Stale',labels=[])
                time.sleep(.4);assert session.last==10
        finally:
            session.closed=True
            worker.join(timeout=3)
            os.close(fd)
            assert not worker.is_alive()
def simulate(req,cancel,previous,images=()):
    if req['vraag'].startswith('Trage'):
        for i in range(120):
            if cancel():return None
            time.sleep(.03)
        raise AssertionError('did not stop')
    if req['vraag'].startswith('Tel '):
        assert previous and previous['antwoord']=='53'
        return {'answer':'62','action':'none','index':0}
    if req['knoppen']:return {'answer':'De knop Zoeken','action':'point','index':1}
    return {'answer':'53','action':'none','index':0}
if __name__=='__main__':
    if sys.argv[1:]==['--live-test']:run(True)
    else:
        with patch.object(m,'ask',side_effect=simulate):run(False)
        req=m.question({'question':'Hoe werkt dit?','labels':['Zoeken']})
        for action,index in [('point',2),('point',-1),('execute',1),('tap',1),('launch',0),('point',True),('down',8)]:
            obj=m.answer(json.dumps(dict(answer='Hier',action=action,index=index)),req)
            assert obj['action']=='none',obj
        print('Java ↔ Termux transport, consent, follow-up, STOP, invalid actions and stale messages OK')
