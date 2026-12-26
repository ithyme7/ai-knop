"""Production Android codec through the Termux decoder, synthetic bodies only."""
from pathlib import Path
import io,tempfile,subprocess as sp,sys,os,struct,time,copy,zlib
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import brief,live_brain,android_runtime
sp.run(['javac','-cp','classes','-d','tests','tests/TestBrief.java'],check=True)
raw=io.BytesIO(sp.check_output(['java','-cp','classes:tests','nl.lokaal.aiknop.TestBrief'],timeout=20))
last=' Einde van de opdracht. Verwijder niets.'
large='森'*(100000-len(last))+last
old='🌿'*50000
def reject(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('accepted damaged request')
lengths=[]
with tempfile.TemporaryFile() as temp:
    fd=temp.fileno()
    for current,prior in [('X'*1201,''),(large,''),(old,''),(large,old),(large,large)]:
        n,crc=struct.unpack('>II',raw.read(8))
        data=raw.read(n)
        assert len(data)==n and zlib.crc32(data)==crc
        os.pwrite(fd,data,brief.OFFSET)
        t=time.monotonic_ns()
        for kind in (['step'] if prior else ['assistant','chat','memory','advice','note','step']):
            key='question' if kind in ('assistant','chat','memory') else 'goal'
            op={'kind':kind,'seq':17,'body':[n,crc],key:''}
            if prior:op['prior']=dict(goal='',answer='vorige stap')
            read=copy.deepcopy(op)
            brief.read(fd,read,35)
            assert read[key]==current and 'body' not in read
            if prior:assert read['prior']['goal']==prior
            reject(lambda:brief.read(fd,copy.deepcopy(op),34))
            for bad in [dict(seq=18),dict(body=[n-1,crc]),dict(body=[n,crc^1]),
                       dict(body=[True,0]),dict(body=[brief.LIMIT+1,0]),dict(kind='stop'),{key:'iets anders'}]:
                reject(lambda:brief.read(fd,dict(copy.deepcopy(op),**bad),35))
        lengths.append(n)
        os.pwrite(fd,b'\xff',brief.OFFSET+19)
        reject(lambda:brief.read(fd,copy.deepcopy(op),35))
        os.ftruncate(fd,brief.OFFSET+12)
        reject(lambda:brief.read(fd,copy.deepcopy(op),35))
    assert not raw.read()
    assert lengths[-1]==brief.LIMIT-4*len(last)
assert not brief.valid(old+'x') and not brief.valid('eind\u2028') and not brief.valid('tekst\u200b')
assert brief.valid(large) and brief.valid(old)
data=dict(doel=large,beurt=2)
short=android_runtime.same_turn_brief(data,large)
assert len(short['doel'])<120 and data['doel']==large
assert android_runtime.same_turn_brief(data,None) is data
assert android_runtime.same_turn_brief(data,old) is data
assert android_runtime.same_turn_brief(dict(doel='Open dit scherm'),'Open dit scherm')['doel']=='Open dit scherm'
print('Same turn only, body bytes',len(large.encode()),'->',len(short['doel'].encode()))
print('Android -> Termux brief OK, 100000 UTF-16 units, last line, emoji, prior, mixed slots, STOP and truncation',lengths)

