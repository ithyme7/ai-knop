"""Exact reuse of a single validated long Live body, not a hash shortcut."""
import os,struct,tempfile,time,zlib,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/".local/share/ai"))
from unittest.mock import patch
import brief

goal='123456789012345678901234567890 '+('森'*99960)+' laatste.'
prior='Vorige opdracht met exact 00000000000000001.'
with tempfile.TemporaryFile() as f:
    cache=brief.BodyCache()
    def request(seq,tick,goal=goal,prior=prior,run='a'*32,**bad):
        main,old=goal.encode(),prior.encode()
        raw=struct.pack('>III',seq,len(main),len(old))+main+old
        os.pwrite(f.fileno(),raw,brief.OFFSET)
        op=dict(kind='step',run=run,tick=tick,seq=seq,goal='',body=[len(raw),zlib.crc32(raw)])
        if old:op['prior']={'goal':'','answer':'Bevestigd'}
        op.update(bad)
        return op
    def read(op,expected=goal):
        brief.read(f.fileno(),op,35,cache)
        assert op['goal']==expected and 'body' not in op
        if 'prior' in op:assert op['prior']['goal']==prior
    def reject(op):
        try:brief.read(f.fileno(),op,35,cache)
        except ValueError:pass
        else:raise AssertionError('Accepted malformed long body')
        assert cache.entry is None
    with patch('brief.valid',wraps=brief.valid) as validate:
        read(request(1,1))
        assert validate.call_count==2
        previous=cache.entry
        read(request(2,2))
        assert validate.call_count==2 and cache.entry is previous
        changed=goal[:-2]+'!?'
        read(request(3,3,goal=changed),changed)
        assert validate.call_count==4
        read(request(4,4,goal=changed,run='b'*32),changed)
        assert validate.call_count==6
        read(request(5,1,goal=changed,run='b'*32),changed)
        assert validate.call_count==8
        op=request(6,2,goal=changed,run='b'*32)
        op['body'][1]^=1
        reject(op)
        read(request(7,3,goal=changed,run='b'*32),changed)
        assert validate.call_count==10
        op=request(8,4,goal=changed,run='b'*32);op['seq']=9
        reject(op)
        read(request(10,5))
        reject(dict(request(11,6),prior={'goal':'different'}))
        read(request(12,7))
        op=request(13,8);os.pwrite(f.fileno(),b'\xff',brief.OFFSET+13);reject(op)
        read(request(14,9))
        # Plain and non-Live instructions do not retain the old body.
        brief.read(f.fileno(),dict(kind='step'),35,cache);assert cache.entry is None
        op=request(15,1,prior='');op.update(kind='chat',question='');op.pop('goal')
        brief.read(f.fileno(),op,35,cache);assert op['question']==goal and cache.entry is None
    # Isolate parsing cost: identical input bytes still re-read and CRC checked.
    count=30
    samples=[]
    for reuse in (False,True):
        start=time.perf_counter()
        for i in range(count):
            op=request(i+100,i+1)
            brief.read(f.fileno(),op,35,cache if reuse else None)
        samples.append((time.perf_counter()-start)*1000)
    print('Synthetic 100k-character body, %d reads: full %.1f ms; exact reuse %.1f ms'%(count,*samples))
print('OK | every byte, CRC, sequence and scope checked; unchanged long command exactly reused')

# The exact Android UTF-16 budget still applies to non-BMP text; ASCII and
# shorter Unicode do not allocate another encoded copy just to count units.
assert brief.valid('0'*100000)
assert brief.valid('森'*100000)
assert brief.valid('🙂'*50000)
assert not brief.valid('🙂'*50001)
assert brief.valid('a'*99998+'🙂')
assert not brief.valid('a'*99999+'🙂')
assert not brief.valid('a'+'\ud800') and not brief.valid('x\x00')
print('OK | UTF-16 input limit enforced exactly without encoding ordinary long ASCII commands')
