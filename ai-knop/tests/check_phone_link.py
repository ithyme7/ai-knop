"""Check 4.0 ↔ Termux local proposals. No Android activity or network access."""
from pathlib import Path
import tempfile,sys,os,json,time
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import model_link as m,phone as p
ig=p.Target('Instagram','com.instagram.android/.Main')
def ai(*args):return dict(answer='open insta',action='none',index=0)
with tempfile.TemporaryFile() as f,patch.object(m,'ask',side_effect=ai) as ask,patch.object(p,'select',return_value=[ig]) as select,patch.object(p.Target,'open',autospec=True,return_value=True) as start,patch.object(m.time,'sleep'):
    fd=f.fileno()
    session=m.Session(fd,'c1'*16)
    def send(text='',kind='ask',follow=False,labels=None,skip=1,**values):
        m.write_frame(fd,0,dict(v=1,key=session.key,seq=session.last+skip,kind=kind,question=text,labels=labels or [],follow=follow,**values))
        op=session.incoming()
        assert op;session.process(op)
        return m.read_frame(fd,m.REPLY)
    def propose():
        reply=send('Kun je even Insta openen?',images=[])
        assert 'Instagram' in reply['answer'] and 'Vraag door' in reply['answer'] and reply['action']=='none'
        assert session.pending and not session.previous
    send(kind='link')
    propose()
    start.assert_not_called();ask.assert_not_called()
    send('start',follow=True)
    start.assert_called_once();assert start.call_args.args[0]==ig
    assert session.incoming()=={} and session.pending is None
    start.reset_mock()
    send('start',follow=True);send(kind='stop')
    propose();send(kind='stop');send('start',follow=True)
    propose();send('start',follow=True,skip=2)
    propose();send('start',follow=True,labels=['Start'])
    propose();send('start',follow=True,images=[4])
    propose();send('start de volgende',follow=True)
    propose();session.pending=(ig,session.last,time.monotonic()-1);send('start',follow=True)
    propose();send(kind='link');send('start',follow=True)
    ask.assert_not_called();start.assert_not_called()
    # User questions with an attachment or a UI label are never launches.
    send('open insta',labels=['Zoeken'])
    assert not session.pending and ask.call_count==1
    send('Wat zie je?');assert session.previous['antwoord']=='open insta' and not session.pending
    send('start',follow=True);start.assert_not_called()
    # STOP may arrive while the requested app is being resolved.
    propose()
    def stop(*args):
        m.write_frame(fd,0,dict(v=1,seq=session.last+1,key=session.key,kind='stop'))
    with patch.object(m.time,'sleep',side_effect=stop):
        send('start',follow=True)
        assert session.incoming()['kind']=='stop'
        start.assert_not_called()
    session.process(session.incoming())
    assert session.pending is None
    with patch.object(p,'select',return_value=[]):
        assert 'Geen starticoon' in send('open insta')['answer'] and not session.pending
    with patch.object(p,'select',return_value=[ig,ig]):
        assert 'Meerdere' in send('open insta')['answer'] and not session.pending
    propose();send(kind='bye');assert session.closed and not session.pending
print('AI-knop 4.0 • alleen een nieuw bevestigd lokaal voorstel, STOP, verlopen, geen model- of beeldsturing OK')
