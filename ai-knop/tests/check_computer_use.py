"""Synthetic phone UI. No fixture opens a real app or uses the user's screen."""
from pathlib import Path
import json,sys,tempfile,time
from unittest.mock import patch
src=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(src.parent/'.local/share/ai'))
import live_brain as live,model_link as link
from example_window import screen
goal='Ik wil in Podiumgids weten in welke zaal de eerste voorstelling na 19 uur begint. Zoek dit voor me uit.'
items=[('De klokken van Zefier','20.30 uur'),('Het laatste veer','18.45 uur'),('Reis naar de maan','19.15 uur')]
opts=[dict(type='review',label=name,rect=[40,(200+n*150)*1000//850,960,(323+n*150)*1000//850],content=True)
      for n,(name,_) in enumerate(items)]
base=dict(goal=goal,apps=['Podiumgids'],current=0,mode='assist',vision=True,run='d'*32,tick=1,last='',options=opts)
r=live.observation(base,[b'test'])
form=live.response_schema(r)
assert 'tap' in form['properties']['action']['enum'] and 'browse' in form['properties']['action']['enum']
def choose(kind='tap',idx=0,x=173,y=640,req=r):
    return live.decode_reply(json.dumps(dict(action=kind,x=x,y=y,index=idx,answer='Verder')),req,live.response_schema(req))
assert choose()['index']==3
assert choose('browse',2,0,0)['browse']
assert choose(x=1)['action']=='wait'
dup=live.observation(dict(base,options=opts+opts[-1:]),[b'test'])
assert choose(req=dup)['action']=='wait'
def reject(fn):
    try:fn()
    except live.LiveError:return
    raise AssertionError('unsafe choice')
reject(lambda:choose('browse',3,5,0))
reject(lambda:choose('tap',x=-5))
reject(lambda:live.observation(dict(base,vision=False),[]))
reject(lambda:live.observation(dict(base,options=[dict(opts[0],rect=[0,0,999,1001])]),[b'x']))
watch=live.observation(dict(base,mode='watch',options=[dict(type='mark',label='Menu')]),[b'test'])
assert not {'tap','browse'}.intersection(live.response_schema(watch)['properties']['action']['enum'])
print('OK hit testing, overlap, offscreen, untrusted geometry and watch mode',flush=True)
class Reviewer:
    def close(self):pass
    def ask(self,request,images,cancel):
        if not images:
            assert 'inspect' in live.response_schema(request)['properties']['action']['enum']
            return dict(action='inspect',answer='Ik heb de tijden op het scherm nodig.',index=0,x=0,y=0,value='')
        assert 'inspect' not in live.response_schema(request)['properties']['action']['enum']
        return choose(req=request)
for change in ({},{'apps':['Andere app']},{'goal':'Open een ander artikel'},{'run':'b'*32}):
    task=live.Brain(Reviewer)
    try:
        first=task.step(dict(base,options=[],vision=False,instant=True,canInspect=True),[],lambda:False)
        assert first['action']=='inspect'
        def resume():return task.step(dict(base,tick=2,**change),[b'new'],lambda:False)
        if change:reject(resume)
        else:assert resume()['index']==3
    finally:task.close()
print('OK one-way image consent bound to same goal, apps and session',flush=True)
real='--model' in sys.argv
with tempfile.TemporaryFile() as f:
    s=link.Session(f.fileno(),'5'*32)
    def call(seq,kind,**extra):
        op=dict(kind=kind,seq=seq,key=s.key,v=1,**extra)
        link.write_frame(s.fd,0,op);s.process(op)
        return link.read_frame(s.fd,link.REPLY)
    assert call(1,'link',client=21)['kind']=='ready'
    def fake(req,cancel,prior,imgs):
        assert req['telefoon'] and not prior and not imgs
        return link.chat_answer(json.dumps(dict(rooms=0,answer='Ik zoek de zaal.',rows=0,font=17,apps=['Podiumgids'],vision=True)),True)
    with patch.object(s,'inline',s.inline if real else fake):
        reply=call(2,'assistant',thread='9'*32,question=goal)
        print('Model proposal',reply.get('apps'),reply.get('vision'),reply.get('answer'),flush=True)
        assert reply['kind']=='advice' and 'Podiumgids' in reply['apps'] and reply['vision']
    assert call(3,'stop')['kind']=='ready'
if not real:sys.exit(0)
b=live.Brain()
try:
    pages=[screen('Programma van vanavond',items),screen('Reis naar de maan',[('Aanvang','19.15 uur'),('Locatie','Zaal Koraal - verdieping 2')])]
    current=0;last=''
    for i in range(1,6):
        options=opts if not current else [dict(type='back',label='Eén scherm terug')]
        t=time.monotonic();a=b.step(dict(base,tick=i,options=options,last=last),[pages[current]],lambda:False)
        print('Observation',i,round(time.monotonic()-t,2),a['action'],a['index'],a.get('browse'),a['answer'],flush=True)
        if a['action']=='wait':last='Wacht op de app';continue
        if not current:
            assert a['action']=='choose' and a['index']==3
            current=1;last='Tik op ‘Reis naar de maan’';continue
        assert a['action']=='done' and 'koraal' in a['answer'].casefold();break
    else:raise AssertionError('No verified result')
finally:b.close()
