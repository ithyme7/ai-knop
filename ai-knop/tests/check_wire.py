"""Verify disjoint slots, concurrent reads and one application per complete message."""
import json,os,sys,tempfile,threading,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import model_link as m
from check_model import java

def raw(fd,obj,offset=0):
    m.write_frame(fd,offset,obj)
    return os.pread(fd,m.SLOT,offset)

def stable():
    assert m.SLOT<m.REPLY and m.REPLY+m.SLOT<m.UPDATE_STATE
    # Android rejects a new descriptor with anything beyond the legacy
    # greeting. Only the authenticated handshake switches to tagged frames.
    with tempfile.TemporaryFile() as x:
        fd=x.fileno()
        s=m.Session(fd,'c'*32)
        s.reply('hello')
        assert os.fstat(fd).st_size==m.REPLY+m.LIMIT+5
        assert m.read_frame(fd,m.REPLY)['kind']=='hello' and not m.read_frame(fd,m.REPLY,True)
        msg=dict(v=1,key=s.key,seq=1,kind='link',client=31,controls=True,capture=False)
        raw(fd,msg)
        s.process(s.incoming())
        assert m.read_frame(fd,m.REPLY,True)['kind']=='ready'
        assert os.fstat(fd).st_size==m.REPLY+m.SLOT
        s.brain.close()
    with tempfile.TemporaryFile() as x:
        fd=x.fileno()
        obj={'vraag':'Kies ‘☀️’ in de lijst.','v':1,'seq':63,'answer':'Málaga 🎵'}
        message=json.dumps(obj,ensure_ascii=False,separators=(',',':')).encode()
        packet=raw(fd,obj)
        assert java('pack',message)==packet and java('unpack',packet)==message
        assert java('unpack',packet[:-1])==b''
        damaged=bytearray(packet);damaged[10]^=1
        assert java('unpack',bytes(damaged))==b''
        assert m.decode_frame(packet,True)==obj
        # The hello and legacy clients use the old slot size. Reject an
        # v31 link without its checksum and keep checking established links.
        with tempfile.TemporaryFile() as legacy:
            old=legacy.fileno()
            m.write_frame(old,0,dict(kind='ready',client=31))
            assert m.read_frame(old,0,True)['client']==31
            m.write_frame(old,0,dict(kind='link',client=30),False)
            assert m.read_frame(old,0)['client']==30 and not m.read_frame(old,0,True)
            assert os.pread(old,8,m.SLOT-8)==bytes(8)
            os.ftruncate(old,m.SLOT-8)
            assert m.read_frame(old,0)['client']==30 and not m.read_frame(old,0,True)
            m.write_frame(old,0,dict(kind='link',client=31),False)
            assert not m.read_frame(old,0)
            m.write_frame(old,0,dict(kind='link',client=31))
            m.wipe(old,0)
            assert os.pread(old,m.SLOT,0)==bytes(m.SLOT)
        # Reproduce a syntactically valid mixed frame in all relevant zones.
        checked=0
        for size in (464,4096,8125,12288):
            def body(tag):
                d={'seq':tag,'answer':'','code':tag}
                d['answer']=str(tag)*(size-len(json.dumps(d,separators=(',',':'))))
                return d
            a,b=body(1),body(2)
            v1=raw(fd,a);v2=raw(fd,b)
            assert len(v1)==len(v2)==m.SLOT and m.decode_frame(v2,True)==b
            for i in [*range(1,100),*range(100,m.SLOT,67),4096,8192,len(v2)-8]:
                mixed=v2[:i]+v1[i:]
                out=m.decode_frame(mixed,True)
                if out:assert out in (a,b)
                else:checked+=1
            mixed=v2[:38]+v1[38:]
            assert m.decode_frame(mixed[:-8]) not in (a,b,{})
            assert not m.decode_frame(mixed,True)
        assert checked>450
        # A damaged high sequence consumes no turn, and the prior decision
        # cannot become the next reply while the new value is being replaced.
        s=m.Session(fd,'b'*32);s.client=31;s.connected=True;s.last=2
        old=dict(v=1,key=s.key,seq=2,kind='step',tick=1,last='Menu',trail=[[1,0,9]])
        new=dict(old,seq=3,tick=2,last='Help',trail=[[2,0,9]])
        a,b=raw(fd,old),raw(fd,new)
        cut=b.index(b'Help')
        bad=b[:cut]+a[cut:]
        os.pwrite(fd,bad,0)
        assert not s.incoming() and s.last==2
        os.pwrite(fd,b,0)
        assert s.incoming()==new
        s.last=3;assert not s.incoming()
        print('OK • Java and Python bytes match, %d invalid combinations dropped, legacy hello, no duplicate ticks'%checked)

def concurrent():
    # Bound reads to avoid starving the writer on a single available CPU.
    with tempfile.TemporaryFile() as slot:
        fd=slot.fileno()
        count=valid=dropped=old_mixed=0
        errors=[]
        for size in (480,4098,11264):
            data=[dict(seq=1+i,v=1,body=chr(65+i)*size,answer=1+i) for i in range(2)]
            first,second=[raw(fd,item) for item in data]
            def writer():
                try:
                    for i in range(3000):
                        assert os.pwrite(fd,first if i%2 else second,0)==m.SLOT
                except BaseException as exc:errors.append(exc)
            t=threading.Thread(target=writer);t.start()
            for i in range(8000):
                packet=os.pread(fd,m.SLOT,0)
                result=m.decode_frame(packet,True)
                legacy=m.decode_frame(packet[:m.LIMIT+5])
                if legacy and legacy not in data:old_mixed+=1
                count+=1
                if not result:dropped+=1
                else:
                    assert result in data
                    valid+=1
                if i%50==0:
                    if not t.is_alive():break
                    time.sleep(0)
            t.join(timeout=10)
            assert not t.is_alive() and not errors
            assert m.read_frame(fd,0,True)==data[0]
        assert valid>0
        print('OK • 9000 concurrent writes, %d reads, %d intact, %d rejected, 0 mixed messages accepted'%(count,valid,dropped))
        print('The old decoding rule accepted %d mixed bodies on the same reads'%old_mixed)
if __name__=='__main__':stable();concurrent()
