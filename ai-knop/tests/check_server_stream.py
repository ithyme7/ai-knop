"""Exercise the local Codex stream without starting Codex or a phone."""
from pathlib import Path
import os
import sys
import threading
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
from live_brain import Server,LiveError

class Process:
    def __init__(self,stdout):self.stdout=stdout
    def poll(self):return None

def receive(chunks,expect_error=None):
    read_fd,write_fd=os.pipe()
    server=Server()
    server.p=Process(os.fdopen(read_fd,'rb',buffering=0))
    server.until=time.monotonic()+10
    def send():
        try:
            for chunk in chunks:
                os.write(write_fd,chunk)
        except BrokenPipeError:pass
        finally:os.close(write_fd)
    worker=threading.Thread(target=send);worker.start()
    try:
        if expect_error:
            try:server.read()
            except LiveError as error:assert expect_error in str(error),str(error)
            else:raise AssertionError('Expected invalid stream to fail')
        else:
            assert server.read()=={'x':'a'*150000}
            assert server.read()=={'next':1}
    finally:
        server.p.stdout.close()
        worker.join(timeout=3)
        assert not worker.is_alive()

receive([b'{"x":"']+[b'a'*1000]*150+[b'"}\n{"next":1}\n'])
receive([b'{invalid}\n'],'Onleesbaar')
receive([b'{"x":NaN}\n'],'Onleesbaar')
receive(['{"x":1}'.encode('utf-16')+b'\n'],'Onleesbaar')
receive([b'{"x":"\xff"}\n'],'Onleesbaar')
receive([b'a'*3000001+b'\n'],'Te groot')
print('Partial, multiple, malformed and oversized stream messages OK')

# Actual nonblocking outbound model pipe: exact UTF-8/JSON, 3 images,
# long commands, cancellation and timeout under backpressure.
import json
from unittest.mock import patch
from live_brain import Interrupted,TemporaryFailure
class Writer:
    def __init__(self,stdin):self.stdin=stdin
    def poll(self):return None
def transmit(message):
    rd,wr=os.pipe()
    sent=bytearray()
    server=Server()
    server.p=Writer(os.fdopen(wr,'wb',buffering=0));os.set_blocking(wr,False)
    server.until=time.monotonic()+5
    def drain():
        while chunk:=os.read(rd,8192):sent.extend(chunk)
        os.close(rd)
    worker=threading.Thread(target=drain);worker.start()
    try:server.write(message)
    finally:server.p.stdin.close();worker.join(5)
    assert not worker.is_alive() and json.loads(sent)==message
    assert sent.endswith(b'\n')
transmit(dict(method='turn/start',goal='123456789012345678901234567890 '+('🙂' * 99970),
              images=['A'*(350000), 'B'*(350000), 'C'*(350000)]))
rd,wr=os.pipe()
server=Server();server.p=Writer(os.fdopen(wr,'wb',buffering=0));os.set_blocking(wr,False)
server.until=time.monotonic()+5
try:
    with patch('live_brain.select.select',wraps=__import__('select').select) as ready:
        server.write({'tiny':'request'})
        assert ready.call_count==0, 'Writable pipe can send without a readiness syscall'
    assert json.loads(os.read(rd,8192))=={'tiny':'request'}
    start=time.monotonic()
    server.cancel=lambda:time.monotonic()-start>.08
    try:server.write(dict(large='x'*500000))
    except Interrupted:pass
    else:raise AssertionError('STOP ignored while writing')
    assert time.monotonic()-start<1
    server.cancel=lambda:False;server.until=time.monotonic()+.08
    try:server.write(dict(large='y'*500000))
    except TemporaryFailure:pass
    else:raise AssertionError('Timeout ignored while writing')
finally:server.p.stdin.close();os.close(rd)
print('OK | direct nonblocking writes, exact long Unicode and image payload, STOP and timeout on full pipe')

# Inspect buffered messages while a tool receipt is outstanding. Do not
# block on incomplete JSON, drop any packet, or change wire order.
rd,wr=os.pipe()
server=Server();server.p=Process(os.fdopen(rd,'rb',buffering=0));server.until=time.monotonic()+5
try:
    first={'method':'thread/compacted','params':{'threadId':'t','turnId':'a'}}
    second={'method':'item/completed','params':{'threadId':'t','turnId':'a','item':{'type':'reasoning'}}}
    remaining=json.dumps(second).encode()
    os.write(wr,json.dumps(first).encode()+b'\n'+remaining[:10])
    start=time.monotonic()
    events,uncertain=server.pending_events()
    assert time.monotonic()-start<.2 and events==(first,) and uncertain
    assert server.buf==remaining[:10]
    os.write(wr,remaining[10:]+b'\n')
    events,uncertain=server.pending_events()
    assert events==(first,second) and not uncertain
    assert server.read(phone=True)==first and server.read(phone=True)==second
    # A full budget returns uncertainty, preserving all later packets.
    server.buf.extend(b'{"x":"'+b'a'*140000+b'"}\n')
    events,uncertain=server.pending_events()
    assert not events and uncertain
    assert server.read(phone=True)=={'x':'a'*140000}
finally:server.p.stdout.close();os.close(wr)
print('OK | nonblocking suspended-turn inspection, partial messages, bounded queue and exact FIFO')

# The idle startup reader never blocks on a partial response and uses the
# same RPC identity check as the foreground reader.
from live_brain import NO_RPC_REPLY
rd,wr=os.pipe()
server=Server();server.p=Process(os.fdopen(rd,'rb',buffering=0));server.until=time.monotonic()+5
server.counter=1
try:
    raw=b'{"id":1,"result":{}}\n'
    os.write(wr,raw[:8])
    assert server.poll_rpc() is NO_RPC_REPLY
    os.write(wr,raw[8:])
    assert server.poll_rpc()=={}
    os.write(wr,b'{"id":2,"result":{}}\n')
    try:server.poll_rpc()
    except LiveError:pass
    else:raise AssertionError('Unexpected idle RPC identity accepted')
finally:server.p.stdout.close();os.close(wr)
print('OK | nonblocking idle handshake, exact RPC identity and partial response')

# Actual retained bytes remain bounded even across acknowledgement and
# several suspended-tool inspections. Queue reads release their byte budget.
server=Server();server.until=time.monotonic()+5;server.counter=1
first={'method':'item/completed','params':{'threadId':'t','item':{'text':'森'*960000}}}
raw=json.dumps(first,ensure_ascii=False,separators=(',',':')).encode()+b'\n'
server.buf.extend(raw+b'{"id":1,"result":{}}\n')
assert server.finish_rpc('turn/start',{'threadId':'t'})=={}
assert server.early_bytes==len(raw)
server.buf.extend(b'{"x":"'+b'a'*125000+b'"}\n')
try:server.pending_events()
except LiveError:pass
else:raise AssertionError('Accumulated preflight bytes exceeded queue cap')
assert server.read()==first and server.early_bytes==0
print('OK | actual byte accounting, combined bounded queue and no second JSON serialization')


# Recursion limits differ between Python JSON implementations; an internal
# recursion failure must always become the same handled wire error.
server=Server();server.buf.extend(b'{}')
with patch('live_brain.json.loads',side_effect=RecursionError()):
    try:server.pop_wire(2,False)
    except LiveError:pass
    else:raise AssertionError('Uncaught decoder nesting error')

# Short remaining deadlines must not round up to a full polling interval.
rd,wr=os.pipe()
server=Server();server.p=Process(os.fdopen(rd,'rb',buffering=0));server.until=time.monotonic()+.018
try:
    with patch('live_brain.select.select',wraps=__import__('select').select) as ready:
        try:server.read()
        except TemporaryFailure:pass
        else:raise AssertionError('Expected deadline')
        assert ready.call_count and all(0<=c.args[3]<=.018 for c in ready.call_args_list)
finally:server.p.stdout.close();os.close(wr)
print('OK | model wait bounded by remaining deadline, not fixed polling period')

rd,wr=os.pipe()
server=Server();server.p=Process(os.fdopen(rd,'rb',buffering=0));server.until=time.monotonic()+5
server.stdout_nonblocking=True;os.set_blocking(rd,False);server.counter=1
try:
    raw=b'{"notification":"ready"}\n{"id":1,"result":{}}\n'
    os.write(wr,raw)
    with patch('live_brain.select.select',side_effect=AssertionError('unnecessary readiness syscall')):
        assert server.read()=={'notification':'ready'}
        assert server.poll_rpc()=={}
        assert server.poll_rpc() is NO_RPC_REPLY
        assert server.received_bytes==len(raw)
finally:server.p.stdout.close();os.close(wr)
print('OK | direct nonblocking model reads, idle EAGAIN and exact stream accounting')

import fcntl
rd,wr=os.pipe()
try:
    high=fcntl.fcntl(rd,fcntl.F_DUPFD,1024)
except OSError:high=None
try:
    if high is not None:
        os.write(wr,b'{}\n')
        assert __import__('live_brain').pipe_ready([high],[],0)[0]==[high]
        assert os.read(high,3)==b'{}\n'
        assert not __import__('live_brain').pipe_ready([high],[],.001)[0]
finally:
    if high is not None:os.close(high)
    os.close(rd);os.close(wr)
print('OK | high-numbered Android descriptors have a poll fallback')

class ClosedProcess:
    def __init__(self):
        self.stdin=__import__('unittest').mock.Mock()
        self.stdin.close.side_effect=OSError('already closed')
        self.stdout=__import__('unittest').mock.Mock()
    def poll(self):return 0
server=Server();p=ClosedProcess();server.p=p;server.thread='old';server.catalog_pending=True
server.temp=__import__('unittest').mock.Mock();tmp=server.temp
server.buf.extend(b'old');server.queue_event({'old':'message'},12)
server.close_transport()
assert server.p is None and server.thread is None and not server.buf and not server.early
assert server.early_bytes==0 and not server.catalog_pending and server.temp is None
p.stdout.close.assert_called_once();tmp.cleanup.assert_called_once()
print('OK | closing after a broken stream releases the other pipe and all queued task state')

# Both wire paths are byte-equivalent at the large-line split, including
# non-ASCII text and no inserted newline between JSON chunks.
for text in ('x'*65520,'x'*65536,'🙂'*65536):
    transmit({'text':text})
print('OK | large UTF-8 lines avoid an extra whole-line copy and preserve one JSON delimiter')

# Numeric per-round timing uses microseconds, not payload text.
server=Server()
with patch.object(server,'_structured',side_effect=lambda *a:setattr(server,'encode_ns',12000) or 'ok'):
    assert server.structured({},[],lambda:False,{})=='ok'
assert server.last_wire_timing==(12,0,0)
server.close();assert server.last_wire_timing is None
print('OK | local serialization cost measured privately per model round')

server=Server();server.buf.extend(b'{"id":1,"result":{}}\n')
with patch('live_brain.time.perf_counter_ns',side_effect=[1000,22000]):
    assert server.pop_wire(len(server.buf)-1,False)['id']==1
assert server.decode_ns==21000
print('OK | decoding CPU time counted once for each actual wire frame')

server=Server()
with patch('live_brain.time.perf_counter_ns',side_effect=[5000,35000]),patch('live_brain.pipe_ready',return_value=([],[],[])) as wait:
    assert server.wait_ready([],[],.01)==([],[],[])
    wait.assert_called_once_with([],[],.01)
assert server.wait_ns==30000
print('OK | pipe backpressure and provider waits recorded without changing STOP checks or deadlines')

server=Server();server.last_round=(20,4,10,20,0);server.last_wire_timing=(3,5,7)
class Repair:
    def repair_result(self,host,*a):
        host.encode_ns+=10000;host.decode_ns+=20000;host.wait_ns+=30000
        return 'fixed'
server.tools=Repair()
assert server.repair_model_choice({}, {}, '')=='fixed'
assert server.last_wire_timing==(13,25,37)
print('OK | the repair budget also includes the local wire timing of the correction')

# Partial packets split into tiny transport reads are scanned linearly.
class Scans(bytearray):
    offsets=[]
    def find(self,needle,start=0):
        self.offsets.append(start)
        return super().find(needle,start)
server=Server();server.until=time.monotonic()+5;server.buf=Scans()
line=json.dumps({'method':'event','params':{'long':'x'*10000}}).encode()+b'\n'
pieces=iter([line[i:i+37] for i in range(0,len(line),37)]+[None])
server.read_available=lambda limit:next(pieces)
events,uncertain=server.pending_events()
assert not uncertain and len(events)==1 and events[0]['params']['long']=='x'*10000
assert max(server.buf.offsets)>9900
print('OK | suspended-turn preflight scans newly appended bytes, preserving FIFO and pending partial semantics')

server=Server();server.until=time.monotonic()+5;server.counter=1;server.buf=Scans();server.buf.offsets=[]
line=json.dumps({'id':1,'result':{'large':'x'*10000}}).encode()+b'\n'
pieces=iter([line[i:i+37] for i in range(0,len(line),37)])
server.read_available=lambda limit:next(pieces)
assert server.poll_rpc()=={'large':'x'*10000}
assert max(server.buf.offsets)>9900 and not server.buf
print('OK | partial preparation RPCs scan only new bytes without blocking or losing valid catalog contents')

# A legacy server can ignore quiet-notification negotiation. Its display-only
# deltas must not crowd actual compaction or tool/terminal packets out of FIFO.
server=Server();server.until=time.monotonic()+5
delta={'method':'item/reasoning/textDelta','params':{'threadId':'t','delta':'test'}}
compacted={'method':'thread/compacted','params':{'threadId':'t','turnId':'a'}}
after={'method':'item/completed','params':{'threadId':'t','turnId':'a'}}
server.buf.extend(b''.join(json.dumps(row).encode()+b'\n' for row in [delta]*100+[compacted]+[delta]*100+[after]))
server.read_available=lambda limit:None
events,uncertain=server.pending_events()
assert events==(compacted,after) and not uncertain
assert server.read(phone=True)==compacted and server.read(phone=True)==after
server.buf.extend(json.dumps(dict(delta,id=19)).encode()+b'\n')
try:server.pending_events()
except LiveError:pass
else:raise AssertionError('RPC request disguised as delta was dropped')
print('OK | irrelevant legacy deltas never consume the suspended-tool event queue or hide requests')

server=Server();server.until=time.monotonic()+5
server.buf.extend(b''.join(json.dumps(row).encode()+b'\n' for row in [delta]*100+[after]))
assert server.read()==after and not server.buf
server.buf.extend(json.dumps(dict(delta,params=None)).encode()+b'\n')
assert server.read()==dict(delta,params=None)
print('OK | normal turn reader skips only intact display delta notifications and retains terminal events')
