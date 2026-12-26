"""Offline by default. --model uses only the three synthetic practice pages
and the actual private file-descriptor protocol + Codex client."""
from pathlib import Path
import tempfile,sys,os,json,time,secrets
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import model_link as m,live_brain as live
def deny(fn,*args):
    try:fn(*args)
    except live.LiveError:return
    raise AssertionError('unsafe input accepted')
goal='Open de Bibliotheek en ga daar naar Collecties. Stop zodra je de knop Meer opties ziet.'
base=dict(run=secrets.token_hex(16),tick=1,goal=goal,apps=['Oefenscherm'],current=0,mode='assist',
          vision=False,options=[{'type':'nav','label':'Bibliotheek'}],last='',images=[])
for b in (dict(run=None),dict(tick=True),dict(tick=19),dict(mode='shell'),dict(vision='no'),dict(vision=True),
          dict(mode='watch'),dict(apps=[]),dict(current=-1),dict(goal='a\nb'),dict(options=base['options']*33),
          dict(options=[dict(type='review',label='Test')]),dict(options=[dict(type='exec',label='Test')])):
    deny(live.observation,{**base,**b},[])
req=live.observation(dict(base,hidden='private',options=[dict(base['options'][0],content='private')]),[])
assert 'private' not in str(req)
minimal=live.response_schema(req)
assert minimal['required']==['action','index','answer']
assert set(live.response_schema(req,False)['required'])==set(live.REPLY['required'])
short=dict(action='choose',index=1,answer='Ik open de bibliotheek.')
assert live.decode_reply(json.dumps(short),req,minimal)==dict(short,value='',x=0,y=0)
for bad in (dict(short,index=True),dict(short,value=''),dict(short,x=10),dict(short,action='point'),
            dict(short,action='watch'),dict(short,index=2),dict(short,answer=''),{'answer':'Test'},None):
    deny(live.decode_reply,json.dumps(bad),req,minimal)
assert 'value' in live.response_schema(dict(req,opties=[dict(index=1,type='input',label='Test')]))['required']
assert 'x' in live.response_schema(dict(req,beeld=True))['required']
raw=dict(action='choose',index=1,x=0,y=0,value='',answer='Deze knop.')
def read(b,req=req):return live.decision(json.dumps({**raw,**b}),req)
for b in (dict(index=True),dict(index=2),dict(index=0),dict(action='shell'),dict(action='point'),dict(action='watch'),
          dict(secret='private'),dict(answer=''),dict(x=True),dict(answer='a'*651)):
    deny(read,b)
editor=dict(type='write',label='Leeg tekstveld')
draft=dict(base,goal='Schrijf in Notities een kort concept',options=[editor])
plain=live.observation(draft,[])
multi=live.observation(dict(draft,options=[dict(editor,multiline=True)]),[])
assert read(dict(value='Aster\r\nHoogte 148 cm\nGewicht 1350 g'),multi)['value']=='Aster\nHoogte 148 cm\nGewicht 1350 g'
for val in ('A\nB','A\r\nB'):deny(read,dict(value=val),plain)
for val in ('\n\n','x\ty','x\ry','x\u2060y','x\0y','a'*350+'\n'):deny(read,dict(value=val),multi)
deny(live.observation,dict(base,options=[dict(base['options'][0],multiline=True)]),[])
deny(live.observation,dict(draft,options=[dict(editor,multiline=1)]),[])
inputs=live.observation(dict(base,options=[dict(type='input',label='Leeg zoekveld')]),[])
assert read(dict(value='Bibliotheek'),inputs)['value']=='Bibliotheek'
deny(read,dict(value='Bibli'),inputs);deny(read,dict(value='andere tekst'),inputs)
seen=[]
class Fake:
    closed=False
    def close(self):self.closed=True
    def ask(self,request,images,cancel):
        assert not self.closed
        seen.append((request,images))
        if self.interrupt:
            post('stop',report='gestopt',count=0)
            assert cancel()
            raise live.Interrupted()
        return dict(raw,action='done',index=0)
    interrupt=False
with tempfile.TemporaryFile() as temp:
    fd=temp.fileno();s=m.Session(fd,secrets.token_hex(16));s.startup='proef';s.brain=live.Brain(Fake)
    m.write_frame(fd,m.REPLY,{'answer':'a'*240+'previous-answer'})
    m.write_frame(fd,m.REPLY,{'kind':'busy'})
    assert m.read_frame(fd,m.REPLY)=={'kind':'busy'}
    assert b'previous-answer' not in os.pread(fd,m.LIMIT+5,m.REPLY)
    seq=0
    def post(kind,**op):
        global seq
        seq+=1;m.write_frame(fd,0,dict(v=1,key=s.key,seq=seq,kind=kind,**op))
    def process():
        op=s.incoming();assert op;s.process(op)
        return m.read_frame(fd,m.REPLY)
    def send(kind,**op):post(kind,**op);return process()
    try:
        assert send('link',client=9)['startup']==''
        assert send('step',**base)['kind']=='error' and not seen
        s.startup='proef'
        assert send('link',client=10,controls=True,capture=True)['startup']=='proef'
        assert send('step',**base)['kind']=='decision'
        server=s.brain.server
        assert send('step',**base)['kind']=='error' and server.closed
        assert send('step',**dict(base,tick=2))['kind']=='error'
        watch=dict(base,mode='watch',options=[],vision=True,images=[4])
        os.pwrite(fd,b'\xff\xd8\xff\xd9',m.MEDIA)
        assert send('step',**watch)['action']=='watch'
        assert seen[-1][1]==[b'\xff\xd8\xff\xd9']
        assert send('step',**dict(watch,tick=2,goal='Ander doel'))['kind']=='error'
        assert send('step',**dict(watch,images=[4,4]))['kind']=='error'
        Fake.interrupt=True
        assert send('step',**base)['kind']=='busy' and not s.brain.server
        assert process()['kind']=='ready' and not s.incoming()
        Fake.interrupt=False
        assert send('step',**base)['kind']=='decision'
        server=s.brain.server;s.brain.until=time.monotonic()-1
        assert send('step',**dict(base,tick=2))['kind']=='error' and server.closed
        assert send('step',**dict(base,apps=['Demo'],options=[dict(type='nav',label='Menu')]))['kind']=='decision'
        assert send('stop',report='gestopt',count=0)['kind']=='ready' and not s.brain.server
        print('Live protocol + cancellation + view-only + scoped inputs OK',flush=True)
        if '--model' in sys.argv:
            s.brain=live.Brain();t=time.monotonic()
            for n,(buttons,wanted) in enumerate([(['Zoeken','Help','Bibliotheek'],3),(['Collecties','Startpagina','Help'],1),(['Zoeken','Meer opties','Help'],0)],1):
                op=dict(base,options=[dict(type='nav',label=l) for l in buttons],tick=n,
                        last=['','Tik op ‘Bibliotheek’','Tik op ‘Collecties’'][n-1])
                a=send('step',**op)
                assert a['kind']=='decision' and a['run']==base['run'] and a['tick']==n,a.get('kind')
                assert a['index']==wanted and a['action']==('choose' if wanted else 'done'),a['action']
            send('stop',report='klaar',count=2)
            print('Synthetic model + private link OK, %.2fs'%(time.monotonic()-t))
    finally:s.brain.close()

# Direct object decoding is identical to wire decoding and never mutates
# authenticated model fields; no JSON roundtrip in the checklist route.
from unittest.mock import patch
sample=dict(short)
expected=live.decode_reply(json.dumps(sample),req,minimal)
with patch('live_brain.json.dumps',side_effect=AssertionError('redundant serialization')),patch('live_brain.json.loads',side_effect=AssertionError('redundant decoding')):
    assert live.decode_reply_object(sample,req,minimal)==expected and sample==short
    try:live.decode_reply_object(dict(sample,index=True),req,minimal)
    except live.LiveError:pass
    else:raise AssertionError('bool index accepted')
print('OK | direct structured decision, same validators and zero JSON roundtrips')
