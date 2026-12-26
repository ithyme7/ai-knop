"""Model wait cancellation polling on real local descriptors; no Android or model."""
from pathlib import Path
import os,sys,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import model_link as m

# Cancellation polls must still read the exact slot, yet repeated decoding
# of the same stale request is wasted work on every model stream packet.
from unittest.mock import patch
import time
with tempfile.TemporaryFile() as f:
    s=m.Session(f.fileno(),'c'*32);s.client=31;s.connected=True;s.last=2
    stale=dict(v=1,key=s.key,seq=2,kind='step',goal='exact 123456789012345678901234567890 '+('x'*11000))
    m.write_frame(s.fd,0,stale)
    with patch('model_link.decode_frame',wraps=m.decode_frame) as spy:
        started=time.perf_counter()
        for _ in range(3000):assert s.incoming()=={}
        fast=(time.perf_counter()-started)*1000
        assert spy.call_count==1
    started=time.perf_counter()
    for _ in range(3000):
        obj=m.read_frame(s.fd,0,True);assert obj['seq']==s.last
    baseline=(time.perf_counter()-started)*1000
    # The next write may damage the old frame before it commits. The cache
    # must not hide a new complete STOP with the same length or magic.
    stop=dict(v=1,key=s.key,seq=3,kind='stop')
    m.write_frame(s.fd,0,stop)
    raw=os.pread(s.fd,m.SLOT,0)
    os.pwrite(s.fd,bytes(4),m.SLOT-4)
    assert not s.incoming() and not s.incoming()
    os.pwrite(s.fd,raw[-4:],m.SLOT-4)
    assert s.incoming()==stop and s.incoming()==stop
    assert s.cancelled()
    s.last=3;assert not s.incoming()
    m.write_frame(s.fd,0,dict(stop,seq=4,key='d'*32))
    assert not s.incoming()
    m.write_frame(s.fd,0,dict(stop,seq=4))
    assert s.incoming()==dict(stop,seq=4)
    print('OK | 3000 identical stale slots: 1 decode; %.1f ms cached vs %.1f ms repeated decoding (local synthetic timing)'%(fast,baseline))

# A malformed deeply nested frame must not terminate the link or hide a
# later authenticated STOP. CRC alone does not establish a valid payload.
import struct,zlib
with tempfile.TemporaryFile() as f:
    s=m.Session(f.fileno(),'c'*32);s.client=31;s.connected=True
    raw=b'['*2000+b'0'+b']'*2000
    body=('%05d'%len(raw)).encode()+raw
    os.pwrite(f.fileno(),body.ljust(m.LIMIT+5,b'\0')+struct.pack('>4sI',m.FRAME_TAG,zlib.crc32(body)),0)
    assert not s.incoming()
    m.write_frame(f.fileno(),0,dict(v=1,key=s.key,seq=1,kind='stop'))
    assert s.cancelled()
for fn,req in [(m.answer,{'knoppen':[]}),(m.plan_answer,{'vraag':'x'})]:
    try:fn('['*2000+'0'+']'*2000,req)
    except m.LinkError:pass
    else:raise AssertionError
print('OK | deeply nested malformed Android or model payload cannot interrupt STOP')

# Exact byte compatibility with both generations, including clearing a
# previous longer message and CRC trailer, and non-ASCII text.
with tempfile.TemporaryFile() as f:
    for checked,obj in [(False,{'kind':'hello'}),(True,{'text':'é森 0012 '*700}),
                        (False,{'kind':'ready'}),(True,{'text':'x'})]:
        data=m.json.dumps(obj,ensure_ascii=False,separators=(',',':')).encode()
        body=('%05d'%len(data)).encode()+data
        old=body.ljust(m.LIMIT+5,b'\0')
        expected=old+struct.pack('>4sI',m.FRAME_TAG,zlib.crc32(body)) if checked else old+(bytes(8) if os.fstat(f.fileno()).st_size>len(old) else b'')
        m.write_frame(f.fileno(),0,obj,checked)
        assert os.pread(f.fileno(),m.SLOT,0)==expected
        assert m.read_frame(f.fileno(),0,checked)==obj
print('OK | single allocation frame and zero-copy checksum retain exact old wire bytes')

# Diagnostic output is never a prompt, event, screen, model ID or secret.
import io,contextlib
with tempfile.TemporaryFile() as f,contextlib.redirect_stdout(io.StringIO()) as output:
    s=m.Session(f.fileno(),'c'*32)
    record=(20,3,200,100,1)
    s.model_stats(record,None,(12,34,5678))
    s.model_stats(record,record,(12,34,5678))
    s.model_stats((21,4,200,100,0),record,('private',0,0))
    log=output.getvalue()
assert log.count('modelronde')==2 and log.count('modeltransport')==1
assert 'private' not in log and '5678' in log
print('OK | numeric detailed transport diagnostics emitted only for genuine newly completed rounds')

# Valid CRC and header are not permission to accept alternate encodings,
# malformed UTF-8 or nonstandard JSON numeric values.
import struct,zlib
def slot(body):
    frame=bytearray(m.SLOT);frame[:5]=('%05d'%len(body)).encode()
    frame[5:5+len(body)]=body
    struct.pack_into('>4sI',frame,m.SLOT-8,m.FRAME_TAG,zlib.crc32(frame[:5+len(body)]))
    return bytes(frame)
for bad in ('{"v":1}'.encode('utf-16'),b'{"v":NaN}',b'{"v":Infinity}',b'{"v":"\xff"}'):
    assert m.decode_frame(slot(bad),True)=={}
assert m.decode_frame(slot('{"v":1,"goal":"森 0001"}'.encode()),True)=={'v':1,'goal':'森 0001'}
print('OK | checked slots accept only strict UTF-8 JSON, including exact printable Unicode')

with tempfile.TemporaryFile() as f:
    s=m.Session(f.fileno(),'c'*32);s.client=35
    for v in (True,1.0,'1',None):
        m.write_frame(f.fileno(),0,dict(v=v,key=s.key,seq=1,kind='stop'))
        assert not s.incoming() and not s.incoming() and s.last==0
    m.write_frame(f.fileno(),0,dict(v=1,key=s.key,seq=1,kind='stop'))
    assert s.incoming()['kind']=='stop'
    s.brain.close()
print('OK | malformed version fields cannot authorize even a byte-identical repeated request')
