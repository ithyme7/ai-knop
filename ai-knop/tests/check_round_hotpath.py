"""Synthetic hot-path and protocol regressions; no device or model."""
import sys, json, os, tempfile, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/ ".local/share/ai"))
import live_route as route, live_brain as live, model_link as link

assert route.norm('  Open MENU   ') == 'open menu'
assert route.norm('‘Video’s’') == "video's"
assert route.norm('“Één”') == '“één”'

assert set(route.LABELS.values()) == route.CANON_SET
assert "Video's" in route.CANON and "video's" not in route.CANON

with tempfile.TemporaryFile() as f:
    session=link.Session(f.fileno(),'c'*32)
    session.client=31
    msg=dict(v=1,key=session.key,seq=1,kind='step',tick=1)
    link.write_frame(session.fd,0,msg)
    first=session.incoming();first['tick']=99
    assert session.incoming()==msg
    session.last=1
    assert session.incoming()=={}
    link.write_frame(session.fd,0,dict(msg,seq=2,kind='stop'))
    assert session.incoming()['kind']=='stop'
    session.last=2
    assert session.incoming()=={}

with tempfile.TemporaryFile() as f:
    session=link.Session(f.fileno(),'c'*32)
    session._incoming_raw=b'private synthetic input';session._incoming_seq=1
    session.closed=True;session.loop()
    assert session._incoming_raw is None and session._incoming_seq==0

goal='Open Leeszaal, kies Menu, open Atlas, kies Kaart, stop zodra je de knop Thema ziet.'
r=dict(doel=goal,modus='Bedienen',beeld=False,gekozen_apps=['Leeszaal','Atlas'],actief='Leeszaal',vorige_stap='',opties=[dict(index=1,type='nav',label='Thema'),dict(index=2,type='nav',label='Menu')])
guard=route.Conditions(goal)
assert guard.apply(r)==route.conditions(r)
assert guard.apply(r)['opties'][0]['type']=='indicator'
r['opties'].reverse();r['opties'][0]['index']=1;r['opties'][1]['index']=2
assert guard.apply(r)['opties'][1]['type']=='indicator'
assert guard.apply(dict(r,modus='Meekijken'))['opties']==r['opties']
assert not route.Conditions('Zodra Menu zichtbaar is, tik erop.').protected('Menu')

assert route.Conditions('Kies Menu.').apply(r) is r
assert route.Conditions(goal).apply(r)['opties'][-1]['type']=='indicator'
b=live.Brain();b.conditions=guard;b.close();assert b.conditions is None

assert live.MAX_OPTIONS==32

req=dict(r,beeld=False,opties=[dict(index=1,type='nav',label='Menu')])
form=live.response_schema(req)
short=dict(action='choose',index=1,answer='Open menu')
full=dict(short,x=0,y=0,value='')
assert live.decode_reply(json.dumps(short),req,form)==live.decision_object(full,req)==live.decision(json.dumps(full),req)

assert live.decode_reply_object(short,req,form)==full
assert short==dict(action='choose',index=1,answer='Open menu')
def rejects(fn,*args):
    try:fn(*args)
    except live.LiveError:return
    raise AssertionError('Malformed response accepted')
rejects(live.decode_reply_object,dict(short,index=True),req,form)
rejects(live.decode_reply_object,dict(short,index=[]),req,form)

blocked=dict(req,beeld=True,opties=[dict(index=1,type='indicator',label='Menu',rect=[1,1,2,2],inhoud=True)])
assert 'tap' not in live.response_schema(blocked)['properties']['action']['enum']
assert 'browse' not in live.response_schema(blocked)['properties']['action']['enum']
assert live.response_schema(blocked)['properties']['index']['enum']==[0]

for i in (0.0,False,True,'0',None):rejects(live.decode_reply_object,dict(short,action='wait',index=i),req,form)

from live_progress import Progress,signature
p=Progress(dict(req,vorige_stap='',beurt=1))
p.failed[(signature(req),'nav','Menu')]=None
p.observe(dict(req,vorige_stap='',beurt=1))
assert p.forbidden=={1}

p=Progress(dict(req,vorige_stap='',beurt=1));p.observe(dict(req,vorige_stap='',beurt=1));assert not p.forbidden

wire=dict(run='a'*32,tick=1,goal='Maak een notitie',apps=['Notities'],current=0,mode='assist',vision=False,last='',options=[dict(type='write',label='Leeg tekstveld')]*2)
assert len(live.observation(wire,[])['opties'])==2
rejects(live.observation,dict(wire,goal='Lees de notitie'),[])

wire2=dict(wire,goal='Open de knop Menu',options=[dict(type='named',label='Menu')]*4,seen=['Menu'])
assert len(live.observation(wire2,[])['opties'])==4
rejects(live.observation,dict(wire2,seen=['Men']),[])

with tempfile.TemporaryFile() as f:
    session=link.Session(f.fileno(),'c'*32)
    for version in (True,1.0,'1'):
        link.write_frame(session.fd,0,dict(v=version,key=session.key,seq=1,kind='stop'))
        assert not session.incoming()

server=live.Server();server.write=lambda msg:None
rows=iter([dict(id=True,result='wrong'),dict(id=1.0,result='wrong'),dict(id=1,result='correct')]);server.read=lambda:next(rows)
assert server.rpc('test',{})=='correct'

malformed=b'['*2000+b'0'+b']'*2000
frame=f'{len(malformed):05d}'.encode()+malformed
assert link.decode_frame(frame)=={}

server=live.Server();server.until=time.monotonic()+1;server.buf.extend(malformed+b'\n')
rejects(server.read)

server=live.Server();server.until=time.monotonic()+1;server.buf.extend(b'{"ok":true}\n')
checks=iter([False,True]);server.cancel=lambda:next(checks)
try:server.read()
except live.Interrupted:pass
else:raise AssertionError('STOP during parsing should prevent delivery')

from android_runtime import incremental
payload=dict(beurt=20,uitgevoerd=list(range(15)))
assert len(incremental(payload,19)['uitgevoerd'])==5
for k in ('herlezing','routecontrole','doelen_herstellen'):
    special=dict(payload,**{k:'recovery'});assert incremental(special,19) is special
for k in ('antwoord_op_vraag','eerdere_keuzes'):
    special=dict(payload,**{k:'previous choice'});result=incremental(special,19)
    assert result[k]==special[k] and len(result['uitgevoerd'])==5

server=live.Server();server.setup={};server.isolated=True
for response in ({},dict(thread=dict(ephemeral=True,id=''),sandbox=dict(type='readOnly')),dict(thread=[],sandbox=[])):
    server.rpc=lambda *a:response;rejects(server.start_thread)

# TemporaryFailure remains a LiveError for the bounded task recovery path.
assert issubclass(live.TemporaryFailure,live.LiveError)

server=live.Server();server.thread='test';server.read=lambda:dict(method='item/completed',params=dict(threadId='test',turnId='turn',item=[]))
rejects(server.read_turn,'turn',None,None,0)
server.read=lambda:dict(method='turn/completed',params=dict(threadId='test',turn=[]))
rejects(server.read_turn,'turn',None,None,0)

from android_runtime import AndroidTurn
class ToolHost:
    thread='thread'
    def rpc(self,*a):return dict(turn=dict(id='turn'))
    def read(self,phone=False):return self.event
host=ToolHost()
for method,key in [('item/completed','item'),('turn/completed','turn')]:
    host.event=dict(method=method,params=dict(threadId='thread',turnId='turn',**{key:[]}));rejects(AndroidTurn().step,host,dict(req,beurt=1),[],form,'low')

for i in (False,0.0,'0'):
    assert link.answer(json.dumps(dict(answer='scroll',action='down',index=i)),dict(knoppen=[]))['action']=='none'

with tempfile.TemporaryFile() as f:
    watch=link.SlotWatch(f.fileno())
    try:
        if watch.wake>=0:
            import select
            watch.interrupt();watch.wait(0.1)
            assert not select.select([watch.wake],[],[],0)[0]
    finally:watch.close()

with tempfile.TemporaryFile() as f:
    session=link.Session(f.fileno(),'c'*32);session.client=60;session.connected=True
    session.cancelled=lambda:True
    session.process(dict(kind='step',seq=1,tick=1,images=['not a valid image length']))
    assert link.read_frame(session.fd,link.REPLY,True)['kind']=='busy'

b=live.Brain();assert b.step({},[],lambda:True) is None and b.active is None

from live_trace import Store,stamp
with tempfile.TemporaryDirectory() as home:
    store=Store(home)
    with store.lock():
        damaged=store.base/(str(stamp())+'-0.json');damaged.write_text('{');damaged.chmod(0o600)
    store.clear_tests();assert not damaged.exists()

from unittest.mock import patch
from live_trace import read as read_trace
with tempfile.TemporaryDirectory() as home:
    path=Path(home)/'trace';path.write_text('[1,2]');path.chmod(0o600)
    with patch('live_trace.os.read',return_value=b'[]'):
        try:read_trace(path)
        except ValueError:pass
        else:raise AssertionError('short read accepted')

from live_trace import code,ACTION,OPTION,REASONS,SCAN,REPORT
for names in (ACTION,OPTION,REASONS,SCAN,REPORT):
    assert all(code(n,names)==i for i,n in enumerate(names))
    assert code('not a code',names)==code([],names)==0

# Model discovery is optional; the requested model only qualifies with explicit image support.
assert live.Server.preferred

assert live.turn_id(dict(turn=dict(id='turn-1')))=='turn-1'
for response in (None,{},dict(turn=[]),dict(turn=dict(id=True)),dict(turn=dict(id=''))):rejects(live.turn_id,response)

class BadTurnHost(ToolHost):
    def rpc(self,*a):return dict(turn=dict(id=None))
rejects(AndroidTurn().step,BadTurnHost(),dict(req,beurt=1),[],form,'low')

from termux_shell import ShellTurn
host=BadTurnHost();host.permit=None
rejects(ShellTurn().step,host,dict(vraag='test'),[],{},'low')

host=ToolHost();host.permit=None
for method,key in [('item/completed','item'),('turn/completed','turn')]:
    host.event=dict(method=method,params=dict(threadId='thread',turnId='turn',**{key:[]}));rejects(ShellTurn().step,host,dict(vraag='test'),[],{},'low')

class CompleteHost(ToolHost):
    def __init__(self):self.events=iter([dict(method='item/completed',params=dict(threadId='thread',turnId='turn',item=dict(type='agentMessage',text='{'))),dict(method='turn/completed',params=dict(threadId='thread',turn=dict(id='turn',status='completed')))])
    def read(self,phone=False):return next(self.events)
    def check_time(self):pass
try:AndroidTurn().step(CompleteHost(),dict(req,beurt=1),[],form,'low')
except live.InvalidReply:pass
else:raise AssertionError('expected invalid reply')

server=live.Server();server.thread='thread';server.check_time=lambda:None
server.read=lambda:dict(method='turn/completed',params=dict(threadId='thread',turn=dict(id='turn',status='completed')))
rejects(server.read_turn,'turn',{'invalid':1},None,0)

for fn,args in [(link.chat_answer,()),(link.plan_answer,({'vraag':'Hello'},)),(link.answer,({'knoppen':[]},))]:
    try:fn(malformed,*args)
    except link.LinkError:pass
    else:raise AssertionError('nested JSON escaped link error handling')

import live_pages
page=live_pages.Reader();page.samples=1;page.frames=[bytearray(b'1234')]
class BadPage:
    def structured(self,*a):return malformed
assert page.digest(dict(doel='Read',actief='Atlas'),BadPage(),lambda:False,False) is None
page.close()

# The raw decoder and the structured page decoder share the same bounded failure semantics.
rejects(live.decode_reply,malformed,req,form)

with tempfile.TemporaryFile() as f:
    session=link.Session(f.fileno(),'c'*32)
    session.process(dict(kind='link',seq=1,client=True))
    assert not session.connected and link.read_frame(session.fd,link.REPLY)['kind']=='error'

from live_supervisor import Task
search_req=dict(req,doel='Zoek Blauwe Hal',gekozen_apps=['Atlas'],actief='Atlas',vorige_stap='',beurt=1,zichtbaar=['Blauwe Hal'])
p=Progress(search_req);p.observe(search_req);task=Task(search_req);task.observe(search_req,p)
assert task.lookup_at==1

from live_trace import Trace,TEST
with tempfile.TemporaryDirectory() as home:
    trace=Trace(home);trace.store.test_mode(True);trace.begin(60,1)
    trace.profile([4,3,2,1,1,0,0],'Lees pagina',[dict(type='input'),dict(type='scroll'),dict(type='named',content=True)],0,5)
    assert trace.d['rows'][-1][2]==TEST and trace.d['rows'][-1][-6:]==[3,1,1,1,0,0]

from android_runtime import unpack, MOVE
bad={k:None for k in MOVE['required']};bad['beurt']=1;bad['action']=[]
rejects(unpack,bad,dict(req,beurt=1),form,True)

import brief
assert brief.valid('x'*100000) and not brief.valid('x'*100001)
assert brief.valid('🐦'*50000) and not brief.valid('🐦'*50001)

host=ToolHost()
for ident in (None, '', [], True):
    host.event=dict(method='item/started',params=dict(threadId='thread',turnId='turn',item=dict(type='dynamicToolCall',tool='android_step',id=ident)))
    rejects(AndroidTurn().step,host,dict(req,beurt=1),[],form,'low')

# Compact and full model replies must agree for each visible index, including
# after screen-local options move. The model never gets to name a stale index.
import random
rng=random.Random(31050)
for _ in range(200):
    labels=['Menu','Details','Bibliotheek','Overzicht','Thema']
    rng.shuffle(labels)
    screen=dict(req,opties=[dict(index=i+1,type='nav',label=x) for i,x in enumerate(labels)])
    idx=labels.index('Thema')+1
    proposal=dict(action='choose',index=idx,answer='Open Thema')
    compact=live.response_schema(screen)
    expanded=live.response_schema(screen,False)
    result=live.decode_reply_object(proposal,screen,compact)
    assert result==live.decode_reply(json.dumps(dict(proposal,x=0,y=0,value='')),screen,expanded)
    assert screen['opties'][result['index']-1]['label']=='Thema'
    rejects(live.decode_reply_object,dict(proposal,index=6),screen,compact)
print('Model round hot path: 200 shuffled screens, strict protocol recovery and IPC cancellation OK')
