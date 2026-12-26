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
    permit=pending=None
    def __init__(self,*packets):
        self.items=iter(packets);self.writes=[];self.until=__import__('time').monotonic()+26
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

# A long text command is sent completely on compaction, correction and
# recovery. Only stable same-turn replies may refer to a previous brief.
long_goal='Behoud 123456789012345678901234567890 en alle tekst: '+('abc ' * 25000)
for refresh in ('stable','recover','sync_history','declined','bijsturen','hercontrole'):
    machine=rt.AndroidTurn(True)
    host=Host(opened(tool),call(tool,args))
    first=dict(obs,doel=long_goal)
    machine.step(host,first,[],schema,'low')
    second=dict(first,beurt=2)
    if refresh in ('recover','sync_history'):setattr(machine,refresh,True)
    elif refresh=='declined':machine.declined='gewijzigd'
    elif refresh!='stable':second[refresh]=True
    host.items=iter([opened(tool,'next'),call(tool,dict(args,beurt=2),callId='next')])
    machine.step(host,second,[],schema,'low')
    payload=json.loads(host.writes[0]['result']['contentItems'][0]['text'])
    assert (payload['doel']==long_goal)==(refresh!='stable'), refresh
    assert second['doel']==long_goal
print('OK | stable brief reuse; complete long text and numbers restored after context changes')

# Real PhoneServer opts in to one in-turn repair for invalid arguments.
def repaired_call(nonce,ident,arguments):
    return dict(call(tool,arguments,callId=nonce),id=ident)
def completed(nonce):
    return dict(method='item/completed',params=dict(threadId='t',turnId='a',
        item=dict(type='dynamicToolCall',tool=tool,id=nonce)))
bad=dict(args,index=999)
adapter=rt.AndroidTurn(True)
host=Host(opened(tool),call(tool,bad),completed('k'),opened(tool,'r'),repaired_call('r',20,args))
host.fast_repair=True
choice=json.loads(adapter.step(host,obs,[],schema,'low'))
assert choice['index']==1 and adapter.pending==(20,1)
assert adapter.requests==2 and adapter.turns==1 and not adapter.recover
assert len(host.writes)==1 and host.writes[0]['id']==19
feedback=host.writes[0]['result']
assert feedback['success'] is False and len(feedback['contentItems'])==1
payload=json.loads(feedback['contentItems'][0]['text'])
assert payload['beurt']==1 and payload['veld']=='optie' and 'niet_uitgevoerd' in payload
adapter=rt.AndroidTurn(True)
host=Host(opened(tool),call(tool,bad),opened(tool,'r'),repaired_call('r',20,bad))
host.fast_repair=True
try:adapter.step(host,obs,[],schema,'low')
except live.InvalidSelection:pass
else:raise AssertionError('Second invalid call did not advance to ordinary recovery')
assert len(host.writes)==1 and adapter.recover and adapter.pending==(20,1)
for bad_call in (call(tool,dict(bad,beurt=2)),call(tool,bad,threadId='other'),
                 call(tool,bad,callId='wrong')):
    adapter=rt.AndroidTurn(True)
    host=Host(opened(tool),bad_call);host.fast_repair=True
    rejected(lambda:adapter.step(host,obs,[],schema,'low'))
    assert not host.writes and not adapter.pending
adapter=rt.AndroidTurn(True)
host=Host(opened(tool),call(tool,bad));host.fast_repair=True
def stopped():raise live.Interrupted()
host.check_time=stopped
try:adapter.step(host,obs,[],schema,'low')
except live.Interrupted:pass
else:raise AssertionError('STOP ignored during repair')
assert not host.writes
print('OK | one authenticated in-turn repair, no new image/scan, repeated error fallback, stale call rejection and STOP')

# Both protocol versions must restore the whole exact goal on the next
# observation. A notice from another thread/turn must not affect this one.
for method,other in (('thread/compacted',False),('item/completed',False),('thread/compacted',True)):
    notice=dict(method=method,params=dict(threadId='other' if other else 't',turnId='a',
        item=dict(type='contextCompaction')))
    machine=rt.AndroidTurn(True)
    host=Host(notice,opened(tool),call(tool,args))
    first=dict(obs,doel=long_goal)
    machine.step(host,first,[],schema,'low')
    assert machine.sync_history is not other
    host.items=iter([opened(tool,'next'),call(tool,dict(args,beurt=2),callId='next')])
    machine.step(host,dict(first,beurt=2),[],schema,'low')
    payload=json.loads(host.writes[0]['result']['contentItems'][0]['text'])
    assert (payload['doel']==long_goal)==(not other)
print('OK | legacy and current compaction notifications preserve the exact command')

# Exercise the real Server.ask validator and the real AndroidTurn adapter,
# not a mocked validation result. Wire packets are synthetic and exact.
import time
class ResultHost(live.PhoneServer):
    def __init__(self,*packets,short=False):
        super().__init__()
        self.p=object();self.thread='t';self.task=True
        self.tools=rt.AndroidTurn(True,['Noord','Zuid'])
        self.objectives=live.Objectives();self.objectives.typed=True
        self.items=iter(packets);self.writes=[];self.starts=[];self.short=short
    def check_time(self):
        if self.cancel():raise live.Interrupted()
        if time.monotonic()>self.until:raise live.TemporaryFailure()
    def read(self,phone=False):assert phone;return next(self.items)
    def pending_events(self):return (),False
    def write(self,msg):self.writes.append(msg)
    def rpc(self,method,params):
        assert method=='turn/start'
        self.starts.append(params)
        if self.short:self.until=time.monotonic()+9
        return dict(turn=dict(id='a'))
    def close(self):self.p=None;super().close()
request=live.observation(dict(run='c'*32,tick=1,mode='assist',vision=False,apps=['Noord','Zuid'],
    goal='Vergelijk de perioden van Noord en Zuid en controleer de beide resultaten.',
    last='',current=0,images=[],task=True,options=[dict(type='nav',label='Week'),dict(type='app',label='Zuid')]),[])
bad_plan=dict(args,doelen=[dict(resultaat='Onvolledige voorgestelde taak',app='Noord',soort='lezen')],bewijs=[])
good_plan=dict(args,doelen=[dict(resultaat='Perioden Noord',app='Noord',soort='lezen'),
                             dict(resultaat='Perioden Zuid',app='Zuid',soort='lezen')],bewijs=[0,0])
host=ResultHost(opened(tool),call(tool,bad_plan),completed('k'),
    opened(tool,'next'),repaired_call('next',20,good_plan))
answer=host.ask(request,[],lambda:False)
assert answer['action']=='choose' and answer['index']==1
assert len(host.starts)==1 and len(host.writes)==1 and host.tools.requests==2
assert host.tools.pending==(20,1) and host.objectives.items==good_plan['doelen']
feedback=host.writes[0]['result']
assert feedback['success'] is False and len(feedback['contentItems'])==1
payload=json.loads(feedback['contentItems'][0]['text'])
assert payload['beurt']==1 and payload['geldige_beurten']==[0,1] and 'Onvolledige' not in str(payload)
assert host.last_round is not None
host.close()
host=ResultHost(opened(tool),call(tool,bad_plan),opened(tool,'next'),repaired_call('next',20,bad_plan))
assert host.ask(request,[],lambda:False)['action']=='wait'
assert host.objectives.corrected and host.tools.pending==(20,1) and len(host.writes)==1
host.close()
host=ResultHost(opened(tool),call(tool,dict(bad_plan,index=999)),opened(tool,'next'),repaired_call('next',20,bad_plan))
assert host.ask(request,[],lambda:False)['action']=='wait' and len(host.writes)==1
host.close()
host=ResultHost(opened(tool),call(tool,bad_plan),short=True)
assert host.ask(request,[],lambda:False)['action']=='wait' and not host.writes
host.close()
host=ResultHost(dict(method='thread/compacted',params=dict(threadId='t',turnId='a')),
    opened(tool),call(tool,bad_plan))
assert host.ask(request,[],lambda:False)['action']=='wait' and not host.writes
host.close()
print('OK | real objective validation corrected in one model turn, atomic plan rollback, shared retry budget and deadline')

# While Android executes a valid action, the context may compact or the
# response stream may terminate. Inspect already-received model events
# before sending the next observation; never send a receipt to a dead turn.
class PendingHost(Host):
    def __init__(self,*packets):
        super().__init__(*packets);self.notices=();self.uncertain=False
    def pending_events(self):return self.notices,self.uncertain
compacted=dict(method='thread/compacted',params=dict(threadId='t',turnId='a'))
for notice,uncertain in ((compacted,False),(None,True)):
    machine=rt.AndroidTurn(True)
    host=PendingHost(opened(tool),call(tool,args))
    first=dict(obs,doel=long_goal)
    machine.step(host,first,[],schema,'low')
    host.notices=(notice,) if notice else ();host.uncertain=uncertain
    host.items=iter([opened(tool,'next'),call(tool,dict(args,beurt=2),callId='next')])
    machine.step(host,dict(first,beurt=2),[],schema,'low')
    assert json.loads(host.writes[0]['result']['contentItems'][0]['text'])['doel']==long_goal
failure=dict(method='error',params=dict(threadId='t',turnId='a',willRetry=False,
    error=dict(codexErrorInfo='responseStreamDisconnected')))
for notice,error in ((failure,live.TemporaryFailure),
    (dict(method='turn/completed',params=dict(threadId='t',turn=dict(id='a',status='completed'))),live.LiveError),
    (call(tool,dict(args,beurt=2)),live.LiveError)):
    machine=rt.AndroidTurn(True);host=PendingHost(opened(tool),call(tool,args))
    machine.step(host,obs,[],schema,'low');host.notices=(notice,)
    try:machine.step(host,dict(obs,beurt=2),[],schema,'low')
    except error:pass
    else:raise AssertionError('Receipt sent into a closed or concurrent model turn')
    assert not host.writes
print('OK | compaction and terminal errors detected before the next receipt; no duplicate model action')

# Malformed objects and duplicate tool starts must never be treated as
# a valid action or keep a model turn waiting for an impossible call.
for packet in (dict(method='item/started',params=dict(threadId='t',turnId='a',item=[])),
               dict(method='turn/completed',params=dict(threadId='t',turn=[])),
               opened(tool,None),opened(tool,5)):
    h=Host(packet);machine=rt.AndroidTurn(True)
    rejected(lambda:machine.step(h,obs,[],schema,'low'))
    assert not h.writes
print('OK | malformed dynamic tool events rejected before execution')

# A shell task is not replayed after a stream failure; terminal account
# errors from phone turns likewise stop immediately instead of timing out.
for factory,method in ((lambda:rt.AndroidTurn(True),'android_step'),(sh.ShellTurn,'termux_shell')):
    h=Host(dict(method='error',params=dict(threadId='t',turnId='a',willRetry=False,
        error=dict(codexErrorInfo={'responseStreamDisconnected':{'httpStatusCode':429}}))))
    try:factory().step(h,obs,[],schema,'low')
    except live.TemporaryFailure:raise AssertionError('Retry loop on throttled task')
    except live.LiveError:pass
    else:raise AssertionError('Terminal error ignored')
    assert not h.writes
print('OK | terminal rate-limit rejection never replays phone or shell actions')

# A compaction already observed by preflight needs one full refresh, not
# two. The exact same FIFO notification is consumed after the new reply.
machine=rt.AndroidTurn(True);host=PendingHost(opened(tool),call(tool,args))
first=dict(obs,doel=long_goal);machine.step(host,first,[],schema,'low')
host.notices=(compacted,)
host.items=iter([compacted,opened(tool,'next'),repaired_call('next',20,dict(args,beurt=2))])
machine.step(host,dict(first,beurt=2),[],schema,'low')
assert json.loads(host.writes[0]['result']['contentItems'][0]['text'])['doel']==long_goal
assert not machine.sync_history and not machine.restored_compactions
host.notices=()
host.items=iter([opened(tool,'third'),repaired_call('third',21,dict(args,beurt=3))])
machine.step(host,dict(first,beurt=3),[],schema,'low')
assert json.loads(host.writes[1]['result']['contentItems'][0]['text'])['doel']!=long_goal
print('OK | one full brief refresh per already-inspected compaction, then normal compact context')

# Missing expected fields on an otherwise authenticated request can be
# corrected once; stale observation and unknown extra fields still fail.
missing=dict(args);del missing['answer']
adapter=rt.AndroidTurn(True)
h=Host(opened(tool),call(tool,missing),completed('k'),opened(tool,'r'),repaired_call('r',20,args))
h.fast_repair=True
assert json.loads(adapter.step(h,obs,[],schema,'low'))['index']==1
assert len(h.writes)==1 and json.loads(h.writes[0]['result']['contentItems'][0]['text'])['veld']=='vorm'
for malformed in (dict(missing,beurt=2),dict(missing,command='pwd')):
    adapter=rt.AndroidTurn(True);h=Host(opened(tool),call(tool,malformed));h.fast_repair=True
    rejected(lambda:adapter.step(h,obs,[],schema,'low'))
    assert not h.writes
print('OK | recover authenticated missing form fields, never repair stale or extra unknown fields')

# No speculative correction after compaction, terminal failure or the
# protected reserve. It enters the ordinary fresh-observation path instead.
for mode in ('short','compacted','closed'):
    adapter=rt.AndroidTurn(True)
    h=PendingHost(opened(tool),call(tool,bad));h.fast_repair=True
    if mode=='short':h.until=time.monotonic()+9
    elif mode=='compacted':h.notices=(compacted,)
    else:h.notices=(dict(method='turn/completed',params=dict(threadId='t',turn=dict(id='a',status='completed'))),)
    try:adapter.step(h,obs,[],schema,'low')
    except live.LiveError:pass
    else:raise AssertionError('Expected normal recovery/failure')
    assert not h.writes
print('OK | both correction paths preserve deadline reserve and preflight the stream')

# An unchanged previous turn was already sent in full. It need not prevent
# same-turn brief reuse; a changed prior answer must restore the whole brief.
prior={'vraag':'Behoud 001234567890123456789','antwoord':'gezien'}
for changed in (False,True):
    machine=rt.AndroidTurn(True);host=Host(opened(tool),call(tool,args))
    first=dict(obs,doel=long_goal,eerder=prior.copy())
    machine.step(host,first,[],schema,'low')
    second=dict(first,beurt=2,eerder=dict(prior,antwoord='anders') if changed else prior.copy())
    host.items=iter([opened(tool,'next'),repaired_call('next',20,dict(args,beurt=2))])
    machine.step(host,second,[],schema,'low')
    sent=json.loads(host.writes[0]['result']['contentItems'][0]['text'])
    assert (sent['doel']==long_goal)==changed
    assert sent['eerder']==second['eerder']
print('OK | immutable prior history no longer prevents exact same-turn brief reuse')

prior={'vraag':'Bewaar alle cijfers 000123456789012345678901234567890 '+(' 森'*25000),'antwoord':'exact antwoord'}
for cause in ('stable','modified','compaction','rejection'):
    machine=rt.AndroidTurn(True);host=Host(opened(tool),call(tool,args))
    first=dict(obs,doel=long_goal,eerder=prior.copy())
    machine.step(host,first,[],schema,'low')
    second=dict(first,beurt=2,eerder=prior.copy())
    if cause=='modified':second['eerder']['vraag']+='!'
    if cause=='compaction':machine.sync_history=True
    if cause=='rejection':machine.declined='gewijzigd'
    host.items=iter([opened(tool,'next'),repaired_call('next',20,dict(args,beurt=2))])
    machine.step(host,second,[],schema,'low')
    sent=json.loads(host.writes[0]['result']['contentItems'][0]['text'])
    assert (sent['eerder']['vraag']==second['eerder']['vraag'])==(cause!='stable')
    assert sent['eerder']['antwoord']==prior['antwoord']
    assert first['eerder']==prior
print('OK | exact long earlier question sent once per stable turn, restored in full on context changes')

# Other callers still get the conservative full snapshot. Only the
# authenticated same-turn ledger can mark prior context as already present.
ledger=rt.EvidenceLedger()
evidence={'beurt':20,'eerder':prior,'uitgevoerd':[{'beurt':i} for i in range(1,20)]}
ledger.steps=evidence['uitgevoerd'][:]
assert rt.incremental(evidence,19,ledger)==evidence
compact=rt.incremental(evidence,19,ledger,prior_known=True)
assert len(compact['uitgevoerd'])==5 and compact['eerder']==prior
assert rt.incremental(dict(evidence,hercontrole=True),19,ledger,prior_known=True)['uitgevoerd']==evidence['uitgevoerd']
print('OK | exact already-submitted prior context permits the existing evidence ledger compaction')

# Refreshing changed prior context must not force every subsequent stable
# receipt in the same model turn to ship that same full history again.
machine=rt.AndroidTurn(True);host=Host(opened(tool),call(tool,args))
first=dict(obs,doel=long_goal,eerder=prior.copy())
machine.step(host,first,[],schema,'low')
second=dict(first,beurt=2,eerder=dict(prior,vraag=prior['vraag']+' gewijzigd'))
host.items=iter([opened(tool,'next'),repaired_call('next',20,dict(args,beurt=2))])
machine.step(host,second,[],schema,'low')
assert json.loads(host.writes[-1]['result']['contentItems'][0]['text'])['eerder']==second['eerder']
host.items=iter([opened(tool,'last'),repaired_call('last',21,dict(args,beurt=3))])
machine.step(host,dict(second,beurt=3),[],schema,'low')
sent=json.loads(host.writes[-1]['result']['contentItems'][0]['text'])
assert sent['eerder']['vraag']!=second['eerder']['vraag'] and sent['eerder']['antwoord']==prior['antwoord']
print('OK | stable receipts reuse the exact prior history last restored after a genuine change')
