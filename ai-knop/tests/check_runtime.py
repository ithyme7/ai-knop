"""Replay App Server events, without launching a model or reading the device."""
from pathlib import Path
import json,sys
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import live_brain as live,android_runtime as rt,termux_shell as sh
def rejected(fn):
    try:fn()
    except live.LiveError:return
    raise AssertionError('Unexpected action')
def opened(name,nonce='k'):
    return dict(method='item/started',params=dict(threadId='t',turnId='a',
        item=dict(type='dynamicToolCall',tool=name,id=nonce)))
def call(name,args,**overrides):
    data=dict(threadId='t',turnId='a',tool=name,arguments=args,callId='k')
    return dict(id=19,method='item/tool/call',params=dict(data,**overrides))
class Host:
    thread='t'
    permit=None
    def __init__(self,*packets):
        self.items=iter(packets);self.writes=[]
    def read(self,phone=False):assert phone;return next(self.items)
    def rpc(self,m,p):assert m=='turn/start';return dict(turn=dict(id='a'))
    def check_time(self):pass
    def write(self,m):self.writes.append(m)
obs=dict(beurt=1,beeld=False,modus='Bedienen',opties=[dict(index=1,type='nav',label='Menu')])
schema=live.response_schema(obs)
final=dict(beurt=1,action='ask',answer='Welke bedoel je?',doelen=[],eindplek='',bewijs=[],x=0,y=0)
machine=rt.AndroidTurn()
screen=dict(obs,beeld_mogelijk=True)
def stop(reason,view=screen):
    return json.loads(machine.finish(dict(final,blokkade=reason),view,live.response_schema(view)))['action']
for reason in ('keuze','veiligheid','toegang',''):
    assert stop(reason)=='ask' and not machine.recover
assert stop('beeld')=='inspect'
assert stop('route',obs)=='wait' and stop('route',obs)=='ask'
rejected(lambda:stop('shell'))
rejected(lambda:machine.finish(dict(final,beurt=2,blokkade='beeld'),screen,live.response_schema(screen)))
print('OK one replan, no bypass of choice, login, safety or stale observations')

# Constrain app identity at generation as well as result validation.
# The shared template must never retain a name from a previous task.
for supervised in (False,True):
    for names in (['Boekenkast'],['Bron A','Bron B','Notities']):
        machine=rt.AndroidTurn(supervised, names)
        names_before=names.copy()
        names.append('Niet gekozen')
        other=rt.AndroidTurn(supervised,['Ander'])
        for app_schema in (machine.specs[0]['inputSchema'],machine.final):
            props=app_schema['properties']
            assert props['eindplek']['enum']==['',*names_before]
            items=props['doelen']['items']['properties']
            assert items['app']['enum']==['',*names_before]
            assert ('soort' in items)==supervised
        assert other.final['properties']['eindplek']['enum']==['','Ander']
        assert 'enum' not in rt.MOVE['properties']['eindplek']
        assert 'enum' not in rt.FINISH['properties']['eindplek']
print('OK • per-run app selection in movement and final output, no stale app names')
args=dict(rt.DEFAULTS,beurt=1,action='choose',index=1,answer='Ik open Menu.')
tool='android_step'
for key,v in [('beurt',2),('index',3),('x',-1),('value','ls'),('action','inspect'),('command','pwd')]:
    rejected(lambda:rt.unpack(dict(args,**{key:v}),obs,schema,True))
for override in [dict(threadId='other'),dict(turnId='other'),dict(callId='other'),dict(namespace='other')]:
    machine=rt.AndroidTurn();host=Host(opened(tool),call(tool,args,**override))
    rejected(lambda:machine.step(host,obs,[],schema,'low'))
machine=rt.AndroidTurn()
host=Host(opened(tool),call(tool,args))
result=json.loads(machine.step(host,obs,[],schema,'low'))
assert result['index']==1 and not host.writes
rejected(lambda:machine.step(host,obs,[],schema,'low'))
assert not host.writes
host.items=iter([opened(tool),call(tool,args)])
rejected(lambda:machine.step(host,dict(obs,beurt=2),[],schema,'low'))
assert len(host.writes)==1 and host.writes[0]['id']==19
assert json.loads(host.writes[0]['result']['contentItems'][0]['text'])['beurt']==2
for reason in ('geweigerd','gewijzigd','resultaatcontrole'):
    server=live.PhoneServer()
    machine=server.tools=rt.AndroidTurn(True)
    host=Host(opened(tool),call(tool,args))
    machine.step(host,obs,[],schema,'low')
    server.not_applied(2,reason)
    assert not machine.declined
    server.not_applied(1,reason)
    assert machine.declined==reason
    next_args=dict(args,beurt=2)
    host.items=iter([opened(tool,'next'),call(tool,next_args,callId='next')])
    machine.step(host,dict(obs,beurt=2),[],schema,'low')
    assert not machine.declined
    answer=host.writes[-1]['result']
    assert answer['success'] is False
    assert 'niet_uitgevoerd' in json.loads(answer['contentItems'][0]['text'])
    server.close()
print('OK • one rejection for the exact pending action, no earlier confirmed step invalidated')
with patch.object(sh,'execute') as run:
    fake=Host(opened('termux_shell'),call('termux_shell',dict(command='pwd')))
    rejected(lambda:rt.AndroidTurn().step(fake,obs,[],schema,'low'))
    rejected(lambda:sh.ShellTurn().step(Host(opened(tool),call(tool,args)),{},[],{},'low'))
    rejected(lambda:sh.ShellTurn().step(Host(),{},[b'image'],{},'low'))
    run.assert_not_called()
for server,adapter in [(live.PhoneServer(),rt.AndroidTurn()),(sh.TextAgent(),sh.ShellTurn())]:
    server.setup={};server.tools=adapter
    with patch.object(server,'rpc',return_value=dict(thread=dict(ephemeral=True,id='t'),sandbox=dict(type='readOnly'))) as rpc:
        server.start_thread()
        p=rpc.call_args.args[1]
        assert p['ephemeral'] and p['isolatedDynamicTools'] and p['environments']==p['selectedCapabilityRoots']==[]
        assert [x['name'] for x in p['dynamicTools']]==[tool if server.agent else 'termux_shell']
    server.close()
print('OK isolated tool lists, one pending receipt, stale screen, duplicate, thread, turn, call and wrong function rejected')
plain=dict(obs,doel='Schrijf een kort concept',opties=[dict(index=1,type='write',label='Leeg tekstveld')])
writing=dict(args,value='Aster\n148 cm\n1350 g\n8 kg')
h=Host(opened(tool),call(tool,writing))
a=rt.AndroidTurn(True)
try:a.step(h,plain,[],live.response_schema(plain),'low')
except rt.Misfit as e:assert e.code=='tekstvorm' and a.pending and a.declined=='tekstvorm'
else:raise AssertionError('A single line field received line breaks')
h.items=iter([opened(tool,'next'),call(tool,dict(args,beurt=2,value='Aster 148 cm 1350 g 8 kg'),callId='next')])
answer=json.loads(a.step(h,dict(plain,beurt=2),[],live.response_schema(plain),'low'))
assert h.writes[-1]['result']['success'] is False
assert 'één regel' in h.writes[-1]['result']['contentItems'][0]['text']
assert answer['value']=='Aster 148 cm 1350 g 8 kg'
multi=dict(plain,opties=[dict(plain['opties'][0],meerdere_regels=True)])
assert json.loads(rt.unpack(writing,multi,live.response_schema(multi),True))['value']==writing['value']
print('OK • three line breaks preserved only in a multiline editor, single-line retry without execution')

# Only an optional continuation can be lost. Never synthesize a replacement
# action, change the index, carry a stale parameter, or relax data/consent.
with_hint=live.response_schema(obs)
with_hint['properties']['na_openen']=dict(type='string',enum=['','Bibliotheek'])
with_hint['required'].append('na_openen')
stale_hint=dict(args,na_openen='Unknown')
for option in ('nav','scroll','back'):
    row=dict(obs,opties=[dict(index=1,type=option,label='Menu')])
    original=json.loads(rt.unpack(stale_hint,row,with_hint,True))
    assert original['na_openen']=='' and original['index']==1 and original['action']=='choose'
    assert live.decode_reply(json.dumps({k:v for k,v in original.items() if k!='na_openen'}),row,schema)['index']==1
for bad in (dict(stale_hint,beurt=2),dict(stale_hint,index=9),dict(stale_hint,value='untrusted'),
            dict(stale_hint,y=2),dict(stale_hint,bewijs=[1]),dict(stale_hint,na_openen=23)):
    rejected(lambda:rt.unpack(bad,obs,with_hint,True))
for item in (dict(type='review'),dict(type='nav',bevestiging=True),dict(type='nav',inhoud=True),dict(type='search')):
    rejected(lambda:rt.unpack(stale_hint,dict(obs,opties=[dict(index=1,label='X',**item)]),with_hint,True))
print('OK • invalid optional hint never replaces a validated primary action')

for field,value in [('na_openen','Overzicht'),('value','stale'),('bewijs',[20]),('y',8),('index',9)]:
    adapter=rt.AndroidTurn(True)
    test=Host(opened(tool),call(tool,dict(args,**{field:value})))
    try:adapter.step(test,obs,[],schema,'low')
    except live.InvalidSelection:pass
    else:raise AssertionError(field)
    assert adapter.recover and adapter.declined and not test.writes
    fresh=dict(obs,beurt=2,opties=[dict(index=1,type='nav',label='Overzicht')])
    test.items=iter([opened(tool,'u'),call(tool,dict(args,beurt=2,answer='Verder'),callId='u')])
    new=json.loads(adapter.step(test,fresh,[],live.response_schema(fresh),'low'))
    assert new['index']==1 and not adapter.recover and not adapter.declined
    rejected_call=test.writes[-1]['result']
    assert rejected_call['success'] is False
    content=json.loads(rejected_call['contentItems'][0]['text'])
    assert content['beurt']==2 and 'niet_uitgevoerd' in content and 'stale' not in str(content)
for bad in [dict(args,beurt=8),dict(args,extra='illegal'),dict(args,beurt=True)]:
    adapter=rt.AndroidTurn(True)
    test=Host(opened(tool),call(tool,bad))
    rejected(lambda:adapter.step(test,obs,[],schema,'low'))
    assert not adapter.pending and not test.writes
print('OK invalid scoped arguments rejected, new observation and call required, stale or unknown protocol closed')

def replay_rejections():
    from live_progress import receipt
    class StepServer(live.Server):
        def __init__(self):
            super().__init__()
            self.tools=rt.AndroidTurn(True)
            self.host=Host()
            self.proposal={}
        def structured(self,data,imgs,cancel,form,effort='low'):
            if self.proposal is None:return json.dumps(dict(action='done',index=0,answer='Menu is geopend.'))
            n=str(data['beurt'])
            step=dict(rt.DEFAULTS,beurt=int(n),action='choose',answer='Ik kijk opnieuw.')
            step.update(self.proposal)
            self.host.items=iter([opened(tool,n),call(tool,step,callId=n)])
            return self.tools.step(self.host,data,imgs,form,effort)
    base=dict(task=True,mode='assist',vision=False,apps=['Atlas'],current=0,goal='Tik op Menu',run='8'*32)
    menu=dict(type='nav',label='Menu',role=1)
    other=dict(type='nav',label='Help',role=2)
    for i in range(100):
        b=live.Brain(StepServer,accelerate=False)
        op=dict(base,options=[menu,other])
        a=b.step(dict(op,tick=1),[],lambda:False)
        assert a['action']=='wait' and a['index']==0 and b.diagnostics()[2]==11
        server=b.server
        assert server.tools.pending and server.tools.declined=='index'
        server.proposal={'index':2}
        r=b.step(dict(op,options=[other,menu],tick=2,last='Wacht op de app'),[],lambda:False)
        assert r['action']=='choose' and r['index']==2 and b.rejections==0
        ack=server.host.writes[0]['result']
        fresh=json.loads(ack['contentItems'][0]['text'])
        assert not ack['success'] and fresh['beurt']==2 and 'niet_uitgevoerd' in fresh
        assert fresh['opties'][1]['rol']=='knop' and fresh['opties'][0]['rol']=='beeldknop'
        server.proposal=None
        r=b.step(dict(op,options=[other],tick=3,last=receipt('nav','Menu','','Atlas')),[],lambda:False)
        assert r['action']=='done' and b.server is server
        b.close()
    for case in ('stale','stop','budget','protocol','old','role','input'):
        b=live.Brain(StepServer,accelerate=False)
        if case=='old':
            rejected(lambda:b.step(dict(op,tick=1,task=False,options=[dict(type='nav',label='Menu')]),[],lambda:False))
        elif case=='role':
            for value in (True,0,'button',5,{},7):
                rejected(lambda:b.step(dict(op,tick=1,options=[dict(menu,role=value)]),[],lambda:False))
        else:
            assert b.step(dict(op,tick=1),[],lambda:False)['action']=='wait'
            if case=='stale':rejected(lambda:b.step(dict(op,tick=3),[],lambda:False))
            elif case=='stop':assert b.step(dict(op,tick=2),[],lambda:True) is None
            elif case=='protocol':
                b.server.proposal=dict(beurt=1,index=2)
                rejected(lambda:b.step(dict(op,tick=2),[],lambda:False))
            else:
                if case=='input':
                    b.server.proposal=dict(index=1,value='Andere zoekterm')
                    now=dict(op,tick=2,options=[dict(type='input',label='Leeg zoekveld',role=6)])
                    assert b.step(now,[],lambda:False)['action']=='wait' and b.diagnostics()[2]==12
                else:assert b.step(dict(op,tick=2),[],lambda:False)['action']=='wait'
                rejected(lambda:b.step(dict(op,tick=3),[],lambda:False))
        assert not b.active
    print('Rejected output • 100 fresh selections, negative receipt, changed index, valid finish, STOP and strict scope')
replay_rejections()

def replay_answers():
    # A final agentMessage completes the RPC before its contents are checked.
    # A rejected answer must reach the next turn even without a pending tool.
    class FinishHost(Host):
        def __init__(self):
            super().__init__()
            self.sent=[]
        def rpc(self,m,p):
            self.sent.append(json.loads(p['input'][0]['text']))
            return super().rpc(m,p)
    class FinalServer(live.Server):
        def __init__(self):
            super().__init__()
            self.tools=rt.AndroidTurn(True)
            self.host=FinishHost()
            self.text=''
        def structured(self,data,imgs,cancel,form,effort='low'):
            output=dict(final,beurt=data['beurt'],action='done',blokkade='',answer=self.text)
            self.host.items=iter([
                dict(method='item/completed',params=dict(threadId='t',turnId='a',
                     item=dict(type='agentMessage',text=json.dumps(output)))),
                dict(method='turn/completed',params=dict(threadId='t',turn=dict(id='a',status='completed')))])
            return self.tools.step(self.host,data,imgs,form,effort)
    base=dict(task=True,mode='assist',vision=False,apps=['Atlas'],current=0,goal='Lees de titel',
              run='4'*32,options=[dict(type='nav',label='Handleiding')])
    for text,code,number in [('', 'antwoordleeg',16),(' \n ', 'antwoordleeg',16),('a\u200bb','antwoordtekens',17),
                             ('\ud800','antwoordtekens',17),('a'*3001,'antwoordlengte',18),
                             ('🌍'*1501,'antwoordlengte',18)]:
        server=FinalServer()
        b=live.Brain(lambda:server,accelerate=False)
        b.wide_answers=True
        server.text=text
        first=b.step(dict(base,tick=1),[],lambda:False)
        assert first['action']=='wait' and first['index']==0 and b.diagnostics()[2]==number
        assert server.tools.pending is None and server.tools.declined==code
        server.not_applied(2,'index')
        assert server.tools.declined==code
        server.text='🌍'*1500
        r=b.step(dict(base,tick=2,last='Wacht op de app'),[],lambda:False)
        assert r['action']=='done' and r['answer']==server.text and not b.rejections
        request=server.host.sent[-1]
        assert request['max_eindantwoord']==3000 and 'niet_uitgevoerd' in request
        assert 'zonder opnieuw te navigeren' in request['herstel']
        assert 'andere zichtbare ingang' not in request['herstel'] and not server.host.writes
        assert not server.tools.declined and not server.tools.recover
        server.not_applied(1,'index')
        assert not server.tools.declined
        b.close()
    for cancel in (False,True):
        b=live.Brain(FinalServer,accelerate=False)
        # Input from Android cannot grant itself more output space.
        assert b.step(dict(base,tick=1,max_eindantwoord=3000),[],lambda:False)['action']=='wait'
        b.server.text='A'*651
        retry=b.step(dict(base,tick=2),[],lambda:cancel)
        if cancel:assert retry is None and not b.active
        else:
            assert retry['action']=='wait' and 'max_eindantwoord' not in b.server.host.sent[0]
            rejected(lambda:b.step(dict(base,tick=3),[],lambda:False))
            assert not b.active
    for s in ('K'*3000,'界'*3000,'🌍'*1500,'a'*649+'1'):
        screen=dict(obs,max_eindantwoord=3000)
        decision=dict(action='done',index=0,answer=s)
        assert live.decode_reply_object(decision,screen,schema)['answer']==s
        if len(s)>650:
            rejected(lambda:live.decode_reply_object(decision,obs,schema))
            for action,index in (('ask',0),('wait',0),('choose',1)):
                rejected(lambda:live.decode_reply_object(dict(decision,action=action,index=index),screen,schema))
    print('OK rejected terminal text, same-turn feedback, fresh observation, UTF-16, legacy limit, STOP and retry cap')
replay_answers()
