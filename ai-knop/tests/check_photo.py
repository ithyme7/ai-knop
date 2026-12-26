"""Photo and draft requests with no real phone UI. --real uses a public test topic."""
import json,sys,tempfile,os,secrets,threading,time
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import model_link as m,live_brain as live,public_photo as photos
for text in ['appelboom','rode panda','Eiffeltoren','zee-egel','Amsterdam in de winter']:
    assert photos.permitted(text)
for text in [None,True,'','mijn kat','appels\n','http://example.org','private@data','mijn galerij','pincode','000000','camera','mijn fotoalbum','galerij','verborgen\u200b']:
    assert not photos.permitted(text),text
for unsafe in ['http://example.org','https://commons.wikimedia.org.example.org/w/api.php','https://u@thumb.wikimedia.org/wikipedia/commons/a','file:///tmp/x']:
    try:photos.fetch(unsafe,True)
    except ValueError:pass
    else:raise AssertionError(unsafe)
assert not photos.jpeg(b'\xff\xd8\xff\xd9')
assert not photos.jpeg(b'\xff\xd8\xff\xc0\x00\x07\x08\xff\xff\xff\xff\xff\xd9')
def draft():
    b=live.Brain()
    op=dict(run=secrets.token_hex(16),tick=1,goal='Schrijf een kort concept van één zin over een appelboom in bloei.',
            apps=['Notities'],current=0,mode='assist',vision=False,options=[dict(type='write',label='Leeg tekstveld')],last='')
    r=live.observation(op,[])
    assert 'value' in live.response_schema(r)['required']
    for args in [dict(goal='Open de bibliotheek'),dict(mode='watch'),dict(goal='Typ niet in deze app'),dict(options=[dict(type='write',label='eigen tekst')])]:
        try:live.observation(dict(op,**args),[])
        except live.LiveError:pass
        else:raise AssertionError(args)
    if '--real' in sys.argv:
        try:
            result=b.step(op,[],lambda:False)
            assert result['action']=='choose' and result['index']==1 and 'appel' in result['value'].lower(),result['action']
            print('Concept',result['value'])
        finally:b.close()
draft()
with tempfile.NamedTemporaryFile() as f:
    s=m.Session(f.fileno(),'4'*32)
    seq=0
    def send(kind,**args):
        global seq
        seq+=1
        m.write_frame(s.fd,0,dict(kind=kind,seq=seq,key=s.key,v=1,**args))
    def read(target,limit=4):
        end=time.monotonic()+limit
        while time.monotonic()<end:
            r=m.read_frame(s.fd,m.REPLY)
            if r.get('seq')==seq and r['kind']!='busy':
                assert r['kind']==target,r.get('answer')
                return r
            time.sleep(.005)
        raise AssertionError('timeout')
    worker=threading.Thread(target=s.loop,daemon=True);worker.start()
    try:
        send('link',client=13);read('ready')
        send('photo',topic='appelboom');read('error')
        send('link',client=14);assert read('ready')['photo']==1
        for bad in [dict(topic='mijn galerij'),dict(topic='klok',images=[50]),dict(topic=False),dict(topic='zon',skip=[4])]:
            send('photo',**bad);read('error')
        entered=threading.Event()
        def block(topic,cancel,skip):
            entered.set()
            for _ in range(150):
                if cancel():raise live.Interrupted()
                time.sleep(.01)
            raise AssertionError('not cancelled')
        with patch.object(photos,'find',block):
            send('photo',topic='appelboom')
            assert entered.wait(1)
            send('stop');read('ready')
            assert not os.pread(s.fd,8,m.PHOTO)
        if '--real' in sys.argv:
            t=time.monotonic();send('photo',topic='appelboom',skip=[]);reply=read('photo',85)
            im=os.pread(s.fd,reply['length'],m.PHOTO)
            assert photos.jpeg(im) and 'url' not in reply
            assert not os.pread(s.fd,4,m.MEDIA).strip(b'\x00')
            print('Public photo',reply['source'],reply['ref'],reply['answer'],len(im),round(time.monotonic()-t,2),'s')
            if '--inspect' in sys.argv:Path('.test-photo/returned.jpg').write_bytes(im)
        else:
            dummy=dict(source='commons',ref='12345',answer='Test',creator='Auteur',license='CC BY',image=b'x'*38591)
            with patch.object(photos,'find',return_value=dummy):
                send('photo',topic='appelboom',skip=[]);reply=read('photo')
                assert reply['length']==38591 and os.pread(s.fd,38591,m.PHOTO)==b'x'*38591
        send('stop');read('ready')
        assert s.previous is None and s.brain.active is None
        print('Photo lookup, STOP, private input refused, draft and protocol OK')
    finally:
        s.closed=True;worker.join(2);s.brain.close()
        assert not worker.is_alive()
