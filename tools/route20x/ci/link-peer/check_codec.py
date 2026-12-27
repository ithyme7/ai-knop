"""Host actual-Java/Python wire-format parity with strict synthetic controls."""
from pathlib import Path
import base64
import json
import subprocess
import sys
import zlib
import struct
from protocol import *

def java(classes,mode,values):
    lines=b''.join(base64.b64encode(v)+b'\n' for v in values)
    out=subprocess.check_output(['java','-cp',str(classes),'nl.lokaal.aiknop.LinkPeerInterop',mode],input=lines,timeout=30)
    return [None if v==b'INVALID' else base64.b64decode(v,validate=True) for v in out.splitlines()]

def reject(f):
    try:f()
    except (ValueError,TypeError,UnicodeError):return
    raise AssertionError('unsafe frame accepted')

def main(classes):
    raw=[json.dumps(dict(seq=i,goal='synthetisch é 🙂 '+str(i),labels=['Menu','Details'],ok=bool(i%2)),
                    ensure_ascii=False,separators=(',',':')).encode() for i in range(128)]
    raw.append(b'{"x":"'+b'a'*(LIMIT-8)+b'"}')
    assert len(raw[-1])==LIMIT
    py=[slot_from_packet(packet(v)) for v in raw]
    assert java(classes,'encode',raw)==py
    assert java(classes,'decode',py)==raw
    assert [decode_raw(v) for v in py]==raw
    invalid=[]
    for pos in (0,1,6,20,SLOT-8,SLOT-1):
        a=bytearray(py[0]);a[pos]^=1;invalid.append(bytes(a))
    invalid.extend([py[0][:-1],py[0]+b'0',b'0'*SLOT])
    # Valid CRC but invalid UTF-8 / replacement character: Java rejects
    # decoding as well as Python. Build raw frame explicitly for this test.
    for bad in (b'{"x":"\xff"}','{"x":"\ufffd"}'.encode()):
        p=f'{len(bad):05d}'.encode()+bad
        invalid.append(p.ljust(SLOT-8,b'\0')+struct.pack('>II',TAG,zlib.crc32(p)&0xffffffff))
    assert java(classes,'decode',invalid)==[None]*len(invalid)
    for v in invalid:reject(lambda v=v:decode_raw(v))
    for rawbad in (b'{"x":1,"x":2}',b'{"x":NaN}',b'[]'):
        reject(lambda rawbad=rawbad:decode(slot_from_packet(packet(rawbad))))
    reject(lambda:packet(b'x'*(LIMIT+1)))
    k='1'*32;expires=12345678;peer=HandshakeOnly(k,expires)
    expected=dict(v=1,key=k,seq=1,kind='link',client=66,controls=True,capture=False)
    slot=encode(expected);reply=peer.receive(slot)
    assert decode(reply)['kind']=='ready' and peer.receive(slot)==reply and peer.requests==['link']
    for change in (dict(seq=3),dict(key='2'*32),dict(v=True),dict(seq=1,capture=True)):
        reject(lambda change=change:peer.receive(encode(dict(expected,**change))))
    result=decode(peer.receive(encode(dict(v=1,key=k,seq=2,kind='step'))))
    assert result['kind']=='error' and peer.requests==['link','step']
    assert decode(peer.receive(encode(dict(v=1,key=k,seq=3,kind='stop'))))['kind']=='ack'
    print(json.dumps(dict(measurement='actual pinned Java wire codec and synthetic handshake peer controls',
        valid_cross_language_frames=len(raw),invalid_wire_frames=len(invalid),strict_json_controls=3,
        actual_model_calls=0,physical_device_runs=0,jarvis_task_runs=0),indent=2))
if __name__=='__main__':main(Path(sys.argv[1]))
