"""Malformed model calls are repaired inside the same turn. No arbitrary commands run."""
from pathlib import Path
import sys,json,time,subprocess
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import termux_shell as sh,live_brain as live
def item(name,cmd=None):
    if cmd is None:
        return dict(method='item/started',params=dict(threadId='t',turnId='a',item=dict(type='dynamicToolCall',tool='termux_shell',id=name)))
    return dict(id=int(name),method='item/tool/call',params=dict(tool='termux_shell',callId=name,threadId='t',turnId='a',arguments=dict(command=cmd)))
def end(name):
    event=item(name);event['method']='item/completed';return event
def stream(commands):
    for i,cmd in enumerate(commands):
        yield item(str(i));yield item(str(i),cmd);yield end(str(i))
def finished():
    return [dict(method='item/completed',params=dict(threadId='t',turnId='a',item=dict(type='agentMessage',text='klaar'))),
        dict(method='turn/completed',params=dict(threadId='t',turn=dict(id='a',status='completed')))]
class Host:
    thread='t'
    scope=('scope','assistant')
    permit=pending=None
    def __init__(self,messages):
        self.items=iter(messages+finished());self.writes=[]
    def read(self,phone=False):assert phone;return next(self.items)
    def cancel(self):return False
    def check_time(self):
        if self.cancel():raise live.Interrupted()
    def rpc(self,m,p):assert m=='turn/start';return dict(turn=dict(id='a'))
    def write(self,m):self.writes.append(m)
def run(host):
    ctl=sh.ShellTurn()
    result=ctl.step(host,{},[],{},'low')
    return ctl,result
def blocked(host):
    try:run(host)
    except live.LiveError:return
    raise AssertionError('Expected rejection before running a command')
out=dict(status='afgelopen',exitcode=0,output='ok')
with patch.object(sh,'execute',return_value=out)as exec_one:
    for why,bad in [('leeg',''),('spaties','date  -R'),('tekens','printf a\npwd'),('tekens','echo \u200e'),('lengte','print '+'a'*99994)]:
        h=Host(list(stream([bad,'ai-check verify'])))
        ctl,r=run(h)
        assert r=='klaar' and ctl.repairs==[why] and ctl.calls==2 and ctl.executions==1
        assert h.pending is None and exec_one.call_count==1 and exec_one.call_args.args[0]=='ai-check verify'
        assert [x['result']['success']for x in h.writes]==[False,True]
        assert len(str(h.writes))<1400
        if bad:assert bad not in str(h.writes)
        exec_one.reset_mock()
    h=Host(list(stream(['ai-check '+x for x in sh.device_tools.NAMES]+['ai-check runtime'])))
    ctl,r=run(h)
    assert r=='klaar' and exec_one.call_count==8 and ctl.executions==8 and not ctl.repairs
    assert 'al gemeten' in str(h.writes[-1])
    exec_one.reset_mock()
    h=Host([item('1'),item('2'),item('2','pwd'),item('1','date'),end('1'),end('2')])
    ctl,r=run(h);assert r=='klaar' and [a.args[0]for a in exec_one.call_args_list]==['pwd','date']
    exec_one.reset_mock()
    for bad in [dict(threadId='other'),dict(turnId='old'),dict(namespace='n'),dict(callId='other'),dict(tool='android_step')]:
        event=item('1','pwd');event['params'].update(bad)
        blocked(Host([item('1'),event]))
    blocked(Host([item('1'),item('1')]))
    blocked(Host(list(stream([' '*2]*4))))
    assert not exec_one.called
    long='printf '+('é'*600)
    h=Host(list(stream([long])))
    ctl,r=run(h)
    assert r is None and h.pending.command==long and not exec_one.called
    assert long in h.pending.prompt() and len(h.pending.prompt().encode('utf-16-le'))<=2000
    h=Host(list(stream(['ai-check verify'])));h.cancel=lambda:True
    try:run(h)
    except live.Interrupted:pass
    else:raise AssertionError
    assert not exec_one.called
print('OK rejected generated commands repaired in-turn, 8 diagnostics, no repeat, no stale dispatch, STOP and full explicit review')


# No shell effect is allowed after a human approval if the model no longer
# has the outstanding authenticated call. Only fake execution here.
def approval(notices,uncertain=False):
    h=Host(list(stream(['printf Test'])))
    ctl,r=run(h)
    assert r is None and h.pending.take(h.scope,h.pending.code)
    h.permit,h.pending=h.pending,None
    h.pending_events=lambda:(notices,uncertain)
    return ctl,h
with patch.object(sh,'execute',return_value=out) as run_it:
    for notices,uncertain in [(finished(),False),([end('0')],False),([],True),
        ([dict(method='error',params=dict(threadId='t',turnId='a',willRetry=False,
            error={'codexErrorInfo':'responseStreamDisconnected'}))],False)]:
        ctl,h=approval(notices,uncertain)
        try:ctl.step(h,{},[],{},'low')
        except live.LiveError:pass
        else:raise AssertionError('Executed stale approved model request')
        assert not run_it.called
    ctl,h=approval([])
    assert ctl.step(h,{},[],{},'low')=='klaar' and run_it.call_count==1
print('OK | approval preflight blocks closed or uncertain turns before shell effect')

with patch.object(sh,'execute',return_value=dict(status='lokale meting',exitcode=1,output='niet gelukt')) as failed:
    h=Host(list(stream(['ai-check verify','ai-check verify'])))
    ctl,r=run(h)
    assert r=='klaar' and failed.call_count==1
    assert [row['result']['success'] for row in h.writes]==[False,False]
    assert 'al gemeten' in str(h.writes[-1])
print('OK | failed diagnostic and its exact cached receipt both report unsuccessful, no duplicate execution')

# The primary text lane ships exact user content and compact JSON, including
# long numbers, Unicode and literal whitespace, without changing history.
class Capture(Host):
    def rpc(self,m,p):
        self.payload=p['input'][0]['text']
        return super().rpc(m,p)
req={'vraag':'Behoud 0012345678901234567890123456789  letterlijk 森','vorige_beurt':[{'vraag':'A','antwoord':'B'}]}
h=Capture([])
ctl=sh.ShellTurn();assert ctl.step(h,req,[],{},'low')=='klaar'
assert json.loads(h.payload)==req and len(h.payload.encode())<len(json.dumps(req,ensure_ascii=False).encode())
print('OK | exact text and history in more compact model request JSON')

# Explicit, authenticated stream failures are retryable only before a tool
# was opened; authorization, quotas and completed effects never get replayed.
for method in ('error','turn/completed'):
    error={'codexErrorInfo':'responseStreamDisconnected'}
    def notice(e):
        p=dict(threadId='t',turnId='a',willRetry=False,error=e)
        if method=='turn/completed':p['turn']=dict(id='a',status='failed',error=e)
        return dict(method=method,params=p)
    for events,expected in [([notice(error)],live.TemporaryFailure),
                           ([item('1'),notice(error)],live.LiveError),
                           ([notice({'codexErrorInfo':'usageLimitExceeded'})],live.LiveError)]:
        try:run(Host(events))
        except live.LiveError as exc:assert type(exc) is expected
        else:raise AssertionError('Expected typed model failure')
print('OK | recover only explicit pre-tool transient stream failures')

# A fresh first turn can recover once without shortening the prompt or
# changing the model settings. An already opened tool or later turn cannot.
fr={'vraag':'0012345678901234567890123456789 '+'語'*50000}
history=[{'vraag':'A','antwoord':'B'}]
agent=sh.TextAgent();agent.scope=('scope','chat')
seen=[]
def attempt(req,images,cancel,schema):
    seen.append((req,agent.turn_timeout,agent.scope))
    if len(seen)==1:raise live.TemporaryFailure()
    return 'klaar'
with patch.object(agent,'structured',side_effect=attempt):
    assert agent.answer(fr,lambda:False,history,'regels',{})=='klaar'
assert len(seen)==2 and seen[0][0]==seen[1][0]==dict(fr,vorige_beurt=history)
assert seen[1][1]<=seen[0][1] and seen[1][2]==('scope','chat') and agent.turns==1
for case in ('prior','opened','called','stop','quota','twice'):
    agent=sh.TextAgent();agent.tools=sh.ShellTurn()
    if case=='prior':agent.turns=1
    if case=='opened':agent.tools.opened.add('x')
    if case=='called':agent.tools.calls=1
    err=live.LiveError if case=='quota' else live.TemporaryFailure
    with patch.object(agent,'structured',side_effect=err()) as attempted:
        try:agent.answer(fr,lambda:case=='stop',history,'regels',{})
        except err:pass
        else:raise AssertionError(case)
        assert attempted.call_count==(2 if case=='twice' else 1)
print('OK | one bounded first-text-turn retry, no action/approval/previous-turn replay')

agent=sh.TextAgent()
def measured(*args):
    if agent.turn_timeout==65:
        agent.last_round=(3,2,100,200,1)
        raise live.TemporaryFailure()
    agent.last_round=(4,1,300,400,0)
    return 'klaar'
with patch.object(agent,'structured',side_effect=measured):
    assert agent.answer(fr,lambda:False,history,'regels',{})=='klaar'
assert agent.last_round[2:]==(400,600,1) and 0<=agent.last_round[1]<=agent.last_round[0]
print('OK | retry metrics include both wire attempts instead of hiding the first failure')

agent=sh.TextAgent()
def measured_wire(*args):
    if agent.turn_timeout==65:
        agent.last_wire_timing=(2,4,8)
        raise live.TemporaryFailure()
    agent.last_wire_timing=(1,3,7)
    return 'klaar'
with patch.object(agent,'structured',side_effect=measured_wire):
    assert agent.answer(fr,lambda:False,history,'regels',{})=='klaar'
assert agent.last_wire_timing==(3,7,15)
print('OK | first-round retry preserves detailed cost of both attempts')

# A retry must not reset a deadline already largely spent by the failed
# attempt; maintain the original failure diagnostics in that case.
agent=sh.TextAgent();clock=[100.]
def expires(*args):
    clock[0]+=58
    agent.last_round=(58000,3,200,100,0);agent.last_wire_timing=(3,5,7)
    raise live.TemporaryFailure()
with patch('termux_shell.time.monotonic',side_effect=lambda:clock[0]),patch.object(agent,'structured',side_effect=expires) as attempt:
    try:agent.answer(fr,lambda:False,history,'regels',{})
    except live.TemporaryFailure:pass
    else:raise AssertionError
    assert attempt.call_count==1 and agent.last_round==(58000,3,200,100,0)
    assert agent.last_wire_timing==(3,5,7)
print('OK | no retry with insufficient time in original deadline; failure timing retained')
