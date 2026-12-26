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
