"""Synthetic questions across the private transport, no Android data or apps."""
from pathlib import Path
import tempfile,sys,os,json,time
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import model_link as m
real='--model' in sys.argv
for val in (True,None,'16',-500,99,[]):
    assert m.chat_answer(json.dumps(dict(answer='Goed.',rows=val,font=val,action='tap')))==dict(answer='Goed.',rows=0,font=17)
with tempfile.TemporaryFile() as f:
    fd=f.fileno()
    session=m.Session(fd,'c'*32)
    seq=0
    def call(kind,**more):
        global seq
        seq+=1
        op=dict(kind=kind,seq=seq,key=session.key,v=1,**more)
        m.write_frame(fd,0,op)
        session.process(op)
        frame=m.read_frame(fd,m.REPLY)
        assert frame['seq']==seq
        return frame
    assert call('link',client=19)['kind']=='ready'
    first,other='a'*32,'b'*32
    def request(text,thread=first,**more):
        return call('chat',thread=thread,question=text,**more)
    history=[]
    def fake(req,cancel,prior,imgs):
        assert not imgs and not cancel()
        assert set(req)=={'vraag','weergave'}
        history.append(len(prior))
        return dict(answer='Het getal is 53.',rows=3,font=21 if prior else 17)
    with patch.object(session,'inline',fake):
        for i in range(6):
            frame=request('Welk getal?')
            assert frame['kind']=='answer' and not set(frame).intersection({'action','labels','images'})
        request('Tweede venster',other)
        assert history==[0,1,2,3,3,3,0]
        assert call('stop')['kind']=='ready' and session.previous is None
        request('Vervolg',other)
        assert history[-1]==0
        assert request('Geen beelden',images=[12])['kind']=='error'
        assert request('Geen knoppen',labels=[])['kind']=='error'
        assert request('Test','x'*36)['kind']=='error'
    print('Inline • bounded history, separate windows, no images or controls, STOP and typography OK',flush=True)
    if real:
        for i,question in enumerate(['Wat is 40 plus 13? Antwoord met alleen het getal.',
                    'Laat hetzelfde getal opnieuw zien, nu met lettergrootte 22 en 3 regels.']):
            t=time.monotonic()
            result=request(question)
            print('Test turn',i+1,round(time.monotonic()-t,2),'s',result.get('kind'),result.get('font'),result.get('rows'),result.get('answer','')[:85],flush=True)
            assert result['kind']=='answer' and '53' in result['answer']
            if i==1:assert result['font']==22 and result['rows']==3
        assert call('stop')['kind']=='ready' and session.previous is None

# Distinguish an intentional text-only reply from malformed routing fields.
for bad in (None,False,{},'',0):
    try:m.chat_answer(json.dumps(dict(answer='Goed.',rows=0,font=17,apps=bad,vision=False)),True)
    except m.LinkError:pass
    else:raise AssertionError(bad)
assert m.chat_answer(json.dumps(dict(answer='A'*700,rows=0,font=17,apps=[],vision=False)),True)['answer']=='A'*700
print('OK | malformed empty app proposal rejected; valid text-only answer keeps its original display limit')
