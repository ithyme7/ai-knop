"""Model handshake with a second file descriptor, no shared directory needed
after setup. No Android activity or model called by this test."""
from pathlib import Path
import tempfile,sys,os,json,threading,time
from unittest.mock import patch
from urllib.parse import unquote
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import model_link as m
with tempfile.TemporaryDirectory() as h:
    home=Path(h)
    client=[];path=None
    def openFile(argv,**kwargs):
        global path
        assert argv[:6]==['am','start','-a',m.APP+'.KOPPEL','-n',m.APP+'/.Main']
        assert argv[6:-1]==['--ez','typ','true','--grant-read-uri-permission','--grant-write-uri-permission','-d']
        assert argv[-1].startswith('content://com.termux.documents/document/%2F')
        path=Path(unquote(argv[-1].split('/')[-1]))
        assert path.stat().st_mode & 0o077==0
        assert path.parent==home/'.local/share/ai'
        client.append(os.open(path,os.O_RDWR))
    def ask(req,cancel,previous,images):
        assert req['vraag']=='Hoe laat is het?' and not images
        assert previous is None and not cancel()
        return dict(answer='Kijk op je klok.',action='none',index=0)
    def until(check):
        end=time.monotonic()+4
        while not check():
            if time.monotonic()>end:raise AssertionError()
            time.sleep(.02)
    with patch.object(m,'installed',return_value=19),patch.object(m.sp,'run',side_effect=openFile),patch.object(m,'ask',side_effect=ask),patch.dict(os.environ,HOME=h):
        proc=threading.Thread(target=m.main,args=('tekst',),daemon=True);proc.start()
        until(lambda:len(client)>0)
        fd=client[0]
        try:
            hello=m.read_frame(fd,m.REPLY)
            key=hello['key']
            assert hello['kind']=='hello' and key in path.name
            assert abs(hello['expires']/1000-time.time()-8*3600)<5
            def command(seq,kind,**values):
                m.write_frame(fd,0,dict(v=1,key=key,seq=seq,kind=kind,**values))
            command(1,'link')
            until(lambda:m.read_frame(fd,m.REPLY).get('kind')=='ready')
            assert not path.exists()
            command(2,'ask',question='Hoe laat is het?',images=[],labels=[])
            until(lambda:m.read_frame(fd,m.REPLY).get('kind')=='answer')
            assert m.read_frame(fd,m.REPLY)['answer']=='Kijk op je klok.'
        finally:
            command(3,'bye')
            proc.join(4)
            assert not proc.is_alive() and os.fstat(fd).st_size==0
            os.close(fd)
print('Two open descriptors • URI scope, private file removed on pairing, question, response, disconnect and cleanup OK')
