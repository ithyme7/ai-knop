"""Model RPC ordering, bounded early notifications and STOP. No Codex account."""
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
from live_brain import Server,LiveError,Interrupted

class Wire(Server):
    def __init__(self, packets):
        super().__init__()
        self.packets=iter(packets)
        self.writes=[]
        self.thread='t'
        self.until=time.monotonic()+10
    def write(self,msg):
        self.check_time()
        self.writes.append(msg)
    def _read_wire(self,phone=False):
        self.check_time()
        packet=next(self.packets)
        if 'id' in packet and 'method' in packet and not (phone and packet['method']=='item/tool/call'):
            raise LiveError('Extra hulpmiddel')
        return packet

def event(method,**params):
    return dict(method=method,params=dict(threadId='t',turnId='a',**params))
def ack(id=1):
    return dict(id=id,result=dict(turn=dict(id='a')))
def rejected(fn):
    try:fn()
    except LiveError:return
    raise AssertionError('Expected strict protocol rejection')

start=event('item/started',item=dict(type='dynamicToolCall',tool='android_step',id='call'))
call=dict(id=1,**event('item/tool/call',tool='android_step',callId='call',arguments={}))
done=event('item/completed',item=dict(type='agentMessage',text='klaar'))
end=event('turn/completed',turn=dict(id='a',status='completed'))
# A tool call may have the same numeric ID as our outgoing RPC (opposite directions).
s=Wire([event('item/agentMessage/delta',delta='ignore'),start,call,ack(),done,end])
s.tools=object()
assert s.rpc('turn/start',dict(threadId='t'))['turn']['id']=='a'
assert [s.read(phone=True) for _ in range(4)]==[start,call,done,end]
assert len(s.writes)==1 and not s.early
s=Wire([done,end,ack()])
assert s.rpc('turn/start',dict(threadId='t'))['turn']['id']=='a'
assert s.read()==done and s.read()==end
s=Wire([done,ack()])
s.rpc('turn/start',dict(threadId='t'))
s.cancel=lambda:True
try:s.read()
except Interrupted:pass
else:raise AssertionError('STOP ignored for queued reply')
s.close();assert not s.early
s=Wire([ack(99)])
rejected(lambda:s.rpc('turn/start',dict(threadId='t')))
s=Wire([dict(call,params=dict(call['params'],threadId='other')),ack()])
s.tools=object()
rejected(lambda:s.rpc('turn/start',dict(threadId='t')))
s=Wire([call,ack()])
rejected(lambda:s.rpc('turn/start',dict(threadId='t')))
s=Wire([start]*65+[ack()])
rejected(lambda:s.rpc('turn/start',dict(threadId='t')))
s=Wire([event('item/completed',item=dict(type='agentMessage',text='x'*3000001)),ack()])
rejected(lambda:s.rpc('turn/start',dict(threadId='t')))
print('OK | early tool and final events, matching RPC response, STOP and bounded queue')

from unittest.mock import patch
from live_brain import Brain,ModelCatalog,RpcRejected,TemporaryFailure
class Startup(Server):
    isolated=True
    def __init__(self,catalog=None,models=None,fail=None):
        super().__init__()
        self.catalog=catalog
        self.models=models if models is not None else [dict(id=self.preferred,inputModalities=['text','image'])]
        self.fail=fail
        self.history=[]
    def rpc(self,method,params):
        self.history.append(method)
        if method=='model/list':return dict(data=self.models)
        if method=='thread/start':
            if self.fail:
                error,self.fail=self.fail,None
                raise error
            return dict(thread=dict(id='new-thread',ephemeral=True),sandbox=dict(type='readOnly'),model=params.get('model','default'))
        raise AssertionError(method)
cache=ModelCatalog()
first=Startup(cache);first.start_model_thread()
assert first.history==['model/list','thread/start'] and first.model==first.preferred
second=Startup(cache);second.start_model_thread()
assert second.history==['thread/start'] and second.model==second.preferred
# No stale default or alternate model after a cached preferred model is rejected.
third=Startup(cache,models=[],fail=RpcRejected());third.start_model_thread()
assert third.history==['thread/start','model/list','thread/start'] and third.model=='default'
fourth=Startup(cache);fourth.start_model_thread()
assert fourth.history==['model/list','thread/start']
with patch('live_brain.time.monotonic',return_value=cache.until+1):
    expired=Startup(cache);expired.start_model_thread()
    assert expired.history==['model/list','thread/start']
fresh=Startup(cache);fresh.start_model_thread()
timeout=Startup(cache,fail=TemporaryFailure())
try:timeout.start_model_thread()
except TemporaryFailure:pass
else:raise AssertionError('Ambiguous timeout retried thread creation')
assert timeout.history==['thread/start']
# Never carry the catalog into a different linked Brain, or cache a text-only model.
b1,b2=Brain(),Brain()
a=b1.new_server();a.catalog.remember(a.preferred)
assert b1.new_server().catalog.get(a.preferred) and not b2.new_server().catalog.get(a.preferred)
b1.close();assert b1.new_server().catalog.get(a.preferred)
only=Startup(ModelCatalog(),models=[dict(id=a.preferred,inputModalities=['text'])]);only.start_model_thread()
assert only.model=='default' and not only.catalog.get(a.preferred)
print('OK | fresh isolated threads, positive model capability cache, stale selection and no ambiguous retry')

from live_brain import transient_error
def retry(fn):
    try:fn()
    except TemporaryFailure:return
    raise AssertionError('Explicit transport failure not recovered')
for code in ('responseStreamConnectionFailed','responseStreamDisconnected','responseStreamTooManyFailedAttempts'):
    for info in (code,{code:{}}):
        failure={'codexErrorInfo':info}
        assert transient_error(failure) and transient_error({'data':failure})
        s=Wire([dict(id=1,error=failure)])
        retry(lambda:s.rpc('turn/start',dict(threadId='t')))
        s=Wire([event('error',error=failure,willRetry=False)]);s.thread='t'
        retry(lambda:s.read_turn('a',None,None,0))
        s=Wire([event('turn/completed',turn=dict(id='a',status='failed',error=failure))]);s.thread='t'
        retry(lambda:s.read_turn('a',None,None,0))
        s=Wire([event('error',error=failure,willRetry=True),done,end]);s.thread='t'
        assert s.read_turn('a',None,None,0)=='klaar'
        s=Wire([dict(event('error',error=failure,willRetry=False),params=dict(threadId='t',turnId='wrong',error=failure,willRetry=False)),done,end]);s.thread='t'
        assert s.read_turn('a',None,None,0)=='klaar'
for failure in ({'message':'responseStreamDisconnected'},{'codexErrorInfo':'unauthorized'},
                {'codexErrorInfo':{'usageLimitExceeded':{}}},None):
    assert not transient_error(failure)
s=Wire([dict(id=1)])
try:s.rpc('turn/start',dict(threadId='t'))
except RpcRejected:raise AssertionError('Incomplete response is not a confirmed rejection')
except LiveError:pass
else:raise AssertionError('Incomplete response accepted')
print('OK | explicit transient stream failures, existing server retry, permanent errors and wrong turn isolation')

from live_brain import PhoneServer,QUIET_NOTIFICATIONS
class InitServer(PhoneServer):
    def __init__(self,fail=None):
        super().__init__();self.history=[];self.fail=fail
        self.until=time.monotonic()+10
    def launch(self):self.history.append('launch')
    def close_transport(self):self.history.append('close')
    def rpc(self,m,p):
        self.history.append((m,p))
        if self.fail:
            error,self.fail=self.fail,None
            raise error
        return {}
    def write(self,msg):self.history.append(msg)
    def start_model_thread(self):self.history.append('thread')

assert set(QUIET_NOTIFICATIONS)=={
    'item/agentMessage/delta','item/plan/delta','item/reasoning/summaryTextDelta',
    'item/reasoning/summaryPartAdded','item/reasoning/textDelta'}
s=InitServer();s.boot()
assert s.history[0]=='launch' and s.history[-1]=='thread'
assert s.history[1][1]['capabilities']['optOutNotificationMethods']==list(QUIET_NOTIFICATIONS)
assert s.history[2]=={'method':'initialized','params':{}}
s=InitServer(RpcRejected());s.boot()
assert s.history[2:4]==['close','launch']
assert s.history[4][1]['capabilities']=={'experimentalApi':True}
assert s.history[-1]=='thread'
s=InitServer(TemporaryFailure())
retry(s.boot)
assert s.history[0]=='launch' and len(s.history)==2
assert 'capabilities' not in Server().initialize_params()
print('OK | suppress only unused token notifications, isolated legacy fallback and no retry on ambiguous failure')

# Distinguish cold startup and later model rounds without retaining prompt
# or image content in the measurement object.
from unittest.mock import patch
import io,contextlib,tempfile
import model_link
class Timed(Server):
    def _structured(self,request,images,cancel,schema,effort):
        self.boot_ms=6;self.warmed=True
        self.sent_bytes+=42;self.received_bytes+=11
        return 'private answer'
s=Timed()
with patch('live_brain.time.monotonic',side_effect=[1.0,1.020]):
    assert s.structured({'doel':'private prompt'},[b'private image'],lambda:False,{})=='private answer'
record=s.last_round
assert record==(20,6,42,11,1)
with tempfile.TemporaryFile() as f,contextlib.redirect_stdout(io.StringIO()) as output:
    session=model_link.Session(f.fileno(),'c'*32)
    session.model_stats(record,None)
    session.model_stats(record,record)
    session.model_stats(('private prompt',6,42,11,1),None)
    assert output.getvalue().count('modelronde')==1 and 'private' not in output.getvalue()
    assert 'start 6 ms' in output.getvalue() and 'rest 14 ms' in output.getvalue()
s.close();assert s.last_round is None
print('OK | fresh numeric model-round measurements and no stale or text diagnostics')

compact=event('thread/compacted')
s=Wire([compact,ack()]);s.tools=object()
assert s.rpc('turn/start',dict(threadId='t'))['turn']['id']=='a'
assert s.read(phone=True)==compact
print('OK | early context compaction notice survives turn acknowledgement')

# Malformed identities, objects and final messages fail immediately with a
# normal LiveError rather than crashing the session or waiting 26 seconds.
from live_brain import turn_identity
for raw in (None,[],{},dict(turn=[]),dict(turn={}),dict(turn=dict(id=42)),dict(turn=dict(id=''))):
    rejected(lambda:turn_identity(raw))
assert turn_identity(dict(turn=dict(id='a')))=='a'
for packet in (dict(id=4,result={}),dict(method='item/completed',params=[]),
               event('item/completed',item=[]),event('turn/completed',turn=[]),
               event('item/completed',item=dict(type='agentMessage',text=['invalid']))):
    s=Wire([packet,end]);s.thread='t'
    rejected(lambda:s.read_turn('a',None,None,0))
for response in (None,[],dict(thread=[],sandbox={}),dict(thread=dict(ephemeral=True,id=7),sandbox=dict(type='readOnly'))):
    s=PhoneServer();s.setup={}
    with patch.object(s,'rpc',return_value=response):rejected(s.start_thread)
print('OK | malformed model protocol fails closed without an uncaught shape error')

# Connection variants carry HTTP status codes. The current schema uses
# responseTooManyFailedAttempts, with the old spelling also accepted.
from live_brain import account_error,model_failure
for code in ('httpConnectionFailed','responseTooManyFailedAttempts','responseStreamTooManyFailedAttempts',
             'responseStreamConnectionFailed','responseStreamDisconnected'):
    for status in (None,408,425,500,502,503,504):
        assert transient_error({'codexErrorInfo':{code:{'httpStatusCode':status}}})
    for status in (400,401,403,404,429,501,True,'503'):
        failure={'codexErrorInfo':{code:{'httpStatusCode':status}}}
        assert not transient_error(failure)
        assert not isinstance(model_failure(failure),TemporaryFailure)
        if status in (401,403,429):
            assert account_error(failure)
            s=Wire([dict(id=1,error=failure)])
            try:s.rpc('turn/start',dict(threadId='t'))
            except (TemporaryFailure,RpcRejected):raise AssertionError('Account rejection should not recreate a thread')
            except LiveError:pass
            else:raise AssertionError('Account rejection accepted')
        s=Wire([event('error',error=failure,willRetry=False)]);s.thread='t'
        try:s.read_turn('a',None,None,0)
        except TemporaryFailure:raise AssertionError('Permanent provider status was retried')
        except LiveError:pass
        else:raise AssertionError('Terminal provider error ignored')
assert not transient_error({'codexErrorInfo':{'responseStreamDisconnected':{},'unauthorized':{}}})
assert not transient_error({'codexErrorInfo':{'responseStreamDisconnected':'bad'}})
print('OK | correct response retry variants, typed HTTP limits, no retry storm on account errors')

class Redirected(Startup):
    def rpc(self,method,params):
        result=super().rpc(method,params)
        if method=='thread/start':result['model']='provider-default'
        return result
catalog=ModelCatalog()
catalog.remember(Server.preferred)
redirected=Redirected(catalog);redirected.start_model_thread()
assert redirected.history==['thread/start'] and not catalog.get(Server.preferred)
next_start=Startup(catalog);next_start.start_model_thread()
assert next_start.history==['model/list','thread/start']
print('OK | changed resolved model invalidates old capability cache without starting a second thread')

ambiguous=Wire([dict(id=1,result={},error={'codexErrorInfo':'responseStreamDisconnected'})])
try:ambiguous.rpc('turn/start',dict(threadId='t'))
except TemporaryFailure:raise AssertionError('Ambiguous response must not trigger reconnect')
except LiveError:pass
else:raise AssertionError('Ambiguous result and error was accepted')
print('OK | ambiguous RPC response fails closed, no automatic model retry')

class DeadSpare:
    def take(self,target):
        target.initializing=True
        return True
class WarmThenLegacy(InitServer):
    def finish_initialize(self):raise TemporaryFailure()
s=WarmThenLegacy(RpcRejected());s.warm_slot=DeadSpare();s.boot()
assert s.history.count('launch')==2 and s.history.count('thread')==1
assert s.history[-3][1]['capabilities']=={'experimentalApi':True}
assert not s.warmed
print('OK | interrupted spare falls back through the same bounded legacy handshake path')

from live_brain import WarmSlot
compat=WarmSlot()
s=InitServer(RpcRejected());s.warm_slot=compat;s.boot()
assert not compat.quiet_supported()
s=InitServer();s.warm_slot=compat;s.boot()
assert s.history.count('launch')==1 and s.history[1][1]['capabilities']=={'experimentalApi':True}
with patch('live_brain.time.monotonic',return_value=compat.legacy_until+1):
    assert compat.quiet_supported()
# An unsuccessful legacy handshake must not be cached.
class RejectBoth(InitServer):
    def rpc(self,m,p):raise RpcRejected()
fresh=WarmSlot();s=RejectBoth();s.warm_slot=fresh
rejected(s.boot);assert fresh.quiet_supported()
print('OK | verified legacy handshake avoids repeating an incompatible optional capability')
