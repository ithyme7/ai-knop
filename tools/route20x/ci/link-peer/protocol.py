"""Strict local synthetic peer for the pinned LinkFrame v1 file protocol.
This is not Termux, not a model backend, and never opens a real link file.
Only explicit host test bytes / owned-emulator private fixture bytes.
"""
import base64
import json
import re
import struct
import zlib

OFFSET=16384
LIMIT=12288
SLOT=LIMIT+5+8
TAG=0x41494B32
KEY=re.compile(r'[a-f0-9]{32}\Z')

def reject_constant(value):
    raise ValueError('nonfinite JSON value')

def unique_pairs(items):
    result={}
    for key,value in items:
        if key in result:raise ValueError('duplicate key')
        result[key]=value
    return result

def raw_packet(obj):
    raw=json.dumps(obj,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode('utf-8')
    return packet(raw)

def packet(raw):
    if not isinstance(raw,bytes) or not 2<=len(raw)<=LIMIT:
        raise ValueError('packet length')
    # Match the actual Java decoder's rejection of replacement characters.
    if '\ufffd' in raw.decode('utf-8',errors='strict'):
        raise ValueError('replacement character')
    return f'{len(raw):05d}'.encode('ascii')+raw

def slot_from_packet(p):
    if len(p)<7 or len(p)>LIMIT+5 or not p[:5].isdigit() or int(p[:5])!=len(p)-5:
        raise ValueError('invalid length frame')
    return p.ljust(SLOT-8,b'\0')+struct.pack('>II',TAG,zlib.crc32(p)&0xffffffff)

def encode(obj):
    return slot_from_packet(raw_packet(obj))

def decode_raw(slot):
    if not isinstance(slot,bytes) or len(slot)!=SLOT or not slot[:5].isdigit():
        raise ValueError('slot length/format')
    n=int(slot[:5])
    if not 2<=n<=LIMIT:raise ValueError('payload bounds')
    tag,crc=struct.unpack('>II',slot[-8:])
    p=slot[:n+5]
    if tag!=TAG or crc!=(zlib.crc32(p)&0xffffffff):raise ValueError('torn/corrupt slot')
    raw=p[5:]
    if '\ufffd' in raw.decode('utf-8',errors='strict'):raise ValueError('replacement character')
    return raw

def decode(slot):
    obj=json.loads(decode_raw(slot),object_pairs_hook=unique_pairs,parse_constant=reject_constant)
    if type(obj) is not dict:raise ValueError('nonobject envelope')
    return obj

def greeting(key,expires):
    if not isinstance(key,str) or not KEY.fullmatch(key) or type(expires) is not int or expires<=0:
        raise ValueError('invalid fixture session')
    return raw_packet(dict(v=1,key=key,expires=expires,kind='hello',seq=0))

class HandshakeOnly:
    """Narrow test peer: validates a single real link envelope and returns
    a synthetic ready frame. No task answers, no inferred facts, no model.
    Any further command is tracked and explicitly rejected, not fabricated.
    """
    def __init__(self,key,expires):
        greeting(key,expires)
        self.key=key;self.expires=expires;self.seq=0;self.last=None;self.response=None;self.requests=[]
    def receive(self,slot):
        request=decode(slot)
        if type(request.get('v')) is not int or request['v']!=1 or request.get('key')!=self.key or type(request.get('seq')) is not int:
            raise ValueError('wrong fixture session')
        sequence=request['seq']
        # A poll may reread the same intact request; it must not count twice.
        if sequence==self.seq and self.last is not None:
            if slot!=self.last:raise ValueError('changed duplicate sequence')
            return self.response
        if sequence!=self.seq+1:raise ValueError('unexpected sequence')
        kind=request.get('kind')
        if self.seq==0:
            if kind!='link' or type(request.get('client')) is not int or type(request.get('controls')) is not bool or type(request.get('capture')) is not bool:
                raise ValueError('expected actual link envelope')
            answer=dict(kind='ready',live=1,advice=0,notes=0,photo=0,testlog=1,availability=0,updates=0)
        elif kind in ('stop','bye','availability'):
            answer=dict(kind='ack')
        else:
            answer=dict(kind='error',answer='Synthetische testkoppeling: geen taakantwoord of model.')
        self.seq=sequence;self.last=slot;self.requests.append(kind)
        self.response=encode(dict(v=1,key=self.key,expires=self.expires,seq=sequence,**answer))
        return self.response
