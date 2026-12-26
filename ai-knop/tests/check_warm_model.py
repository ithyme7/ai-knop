"""One-shot unassigned model transport; real local pipes, no actual Codex."""
from pathlib import Path
import json,os,subprocess as sp,sys,tempfile,time
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
from live_brain import Server,PhoneServer,WarmSlot,Brain,Interrupted,LiveError,ModelCatalog
from termux_shell import TextAgent
import model_link as link

# Strict synthetic App Server records the wire in a private temp file. We
# deliberately delay startup to make overlap measurable, not model latency.
PROGRAM='''
import json,sys,time
path,delay,catalog_delay,mode=sys.argv[1:]
time.sleep(float(delay))
with open(path,'a',buffering=1) as log:
    for line in sys.stdin:
        x=json.loads(line);method=x.get('method');log.write(json.dumps(x)+'\\n')
        if method=='initialize':result={}
        elif method=='initialized':continue
        elif method=='model/list':
            time.sleep(float(catalog_delay))
            if mode=='paged':
                result=({'data':[],'nextCursor':'second-page'} if 'cursor' not in x['params'] else
                        {'data':[{'id':'gpt-6.1-terra','inputModalities':['text','image']}]})
            else:
                result={'data':[{'id':'gpt-6.1-terra','inputModalities':['text','image'] if mode=='image' else ['text']}]}
        elif method=='thread/start':result={'thread':{'id':'new','ephemeral':True},'sandbox':{'type':'readOnly'},'model':x['params'].get('model','default')}
        else:raise AssertionError(method)
        print(json.dumps({'id':x['id'],'result':result}),flush=True)
'''
with tempfile.TemporaryDirectory() as folder:
    logfile=Path(folder)/'wire'
    launched=[]
    class Pipe(Server):
        def launch(self):
            self.temp=tempfile.TemporaryDirectory()
            self.p=sp.Popen([sys.executable,'-u','-c',PROGRAM,str(logfile),'.2',getattr(self,'catalog_delay','0'),getattr(self,'catalog_mode','image')],
                stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.DEVNULL,bufsize=0,start_new_session=True)
            os.set_blocking(self.p.stdin.fileno(),False)
            launched.append(self.p)
    class Phone(Pipe):
        isolated=True
    class Text(Pipe):
        isolated=True
        preferred=None
    def methods():
        return [json.loads(x) for x in logfile.read_text().splitlines()] if logfile.exists() else []
    def wait_for(n):
        until=time.monotonic()+3
        while len(methods())<n and time.monotonic()<until:time.sleep(.005)
        assert len(methods())==n,methods()
    def advance_until(slot,condition):
        end=time.monotonic()+3
        while not condition():
            assert slot.spare is not None and time.monotonic()<end
            fd=slot.wait_fd()
            assert fd is not None
            if select.select([fd],[],[],max(0,end-time.monotonic()))[0]:slot.advance()
        assert slot.spare is not None
    slot=WarmSlot(Pipe)
    slot.prime(lambda:False)
    p=slot.spare.p
    assert slot.spare.thread is None
    slot.prime(lambda:False)
    assert len(launched)==1
    wait_for(1)
    assert methods()[0]['method']=='initialize'
    assert 'doel' not in str(methods()) and 'thread/start' not in str(methods())
    target=Phone();target.warm_slot=slot;target.until=time.monotonic()+5
    target.instructions='Unique actual task instructions'
    started=time.monotonic();target.boot();warm_ms=(time.monotonic()-started)*1000
    wait_for(4)
    assert target.p is p and target.thread=='new' and slot.spare is None
    assert [x['method'] for x in methods()]==['initialize','initialized','model/list','thread/start']
    assert methods()[-1]['params']['baseInstructions']==target.instructions
    assert methods()[-1]['params']['ephemeral'] is True
    assert target.counter==3 and len(launched)==1
    target.close();assert p.poll() is not None
    # Fresh cold startup, same model and validation; no previous conversation.
    logfile.unlink()
    target=Phone();target.warm_slot=slot;target.until=time.monotonic()+5
    started=time.monotonic();target.boot();cold_ms=(time.monotonic()-started)*1000
    assert len(launched)==2 and target.p is not p
    target.close()
    print('Synthetic startup delay 200 ms: cold %.1f ms; prepared %.1f ms (not model inference)'%(cold_ms,warm_ms))
    # A fresh text agent can claim a spare, but no non-isolated client can.
    logfile.unlink()
    slot.prime(lambda:False);p=slot.spare.p
    legacy=Pipe();legacy.until=time.monotonic()+5
    assert not slot.take(legacy)
    text=Text();text.warm_slot=slot;text.until=time.monotonic()+5
    text.boot()
    assert text.p is p and text.thread=='new' and 'model/list' not in [x['method'] for x in methods()]
    text.close()
    # Expiry, cancellation, process death: no spare crosses a link boundary.
    slot.prime(lambda:False);p=slot.spare.p
    with patch('live_brain.time.monotonic',return_value=slot.until+1):slot.expire()
    assert slot.spare is None and p.poll() is not None
    slot.prime(lambda:True);assert slot.spare is None
    slot.prime(lambda:False);p=slot.spare.p;p.kill();p.wait()
    target=Phone();target.until=time.monotonic()+5;target.warm_slot=slot;target.boot()
    assert target.p is not p
    target.close()
    slot.prime(lambda:False);p=slot.spare.p
    target=Phone();target.until=time.monotonic()+5;target.cancel=lambda:True
    try:slot.take(target)
    except Interrupted:pass
    else:raise AssertionError('STOP ignored when claiming spare')
    assert target.p is None
    slot.close();assert p.poll() is not None
    # Session only primes after link or active phase, and STOP kills it.
    with tempfile.TemporaryFile() as f:
        session=link.Session(f.fileno(),'c'*32,prewarm=True)
        session.warm=session.brain.warm_slot=session.writer.warm_slot=WarmSlot(Pipe)
        def request(kind,**extra):
            op=dict(v=1,key=session.key,seq=session.last+1,kind=kind,**extra)
            link.write_frame(f.fileno(),0,op);session.process(op)
        session.warm_idle();assert session.warm.spare is None
        request('link',client=31,controls=True,capture=True)
        session.warm_idle();p=session.warm.spare.p
        assert session.writer.warm_slot is session.brain.new_server().warm_slot
        request('stop');assert session.warm.spare is None and p.poll() is not None
        session.warm_idle();assert session.warm.spare is None
    assert all(p.poll() is not None for p in launched)
print('OK | unassigned process, single-use, private pipes, text/Live isolation, expiry, STOP and cold fallback')

# The existing link inotify loop can wake on the unassigned process's
# stdout, complete the handshake in idle time, and still handle STOP first.
import threading,select
with tempfile.TemporaryDirectory() as folder:
    logfile=Path(folder)/'wire';launched=[]
    with tempfile.NamedTemporaryFile() as f:
        session=link.Session(f.fileno(),'c'*32,prewarm=True,ttl=8)
        session.warm=session.brain.warm_slot=session.writer.warm_slot=WarmSlot(Pipe)
        worker=threading.Thread(target=session.loop);worker.start()
        try:
            def send(seq,kind,**extra):
                link.write_frame(f.fileno(),0,dict(v=1,key=session.key,seq=seq,kind=kind,**extra))
                end=time.monotonic()+3
                while time.monotonic()<end:
                    if link.read_frame(f.fileno(),link.REPLY).get('seq')==seq:return
                    time.sleep(.005)
                raise AssertionError('No link reply')
            send(1,'link',client=31,controls=True,capture=True)
            wait_for(2)
            assert [x['method'] for x in methods()]==['initialize','initialized']
            assert session.warm.spare is not None and session.warm.spare.initialized
            assert session.warm.wait_fd() is None
            p=session.warm.spare.p
            os.pwrite(f.fileno(),b'\x05',30721)
            wait_for(3)
            assert methods()[-1]['method']=='model/list'
            send(2,'stop')
            assert session.warm.spare is None and p.poll() is not None
            link.write_frame(f.fileno(),0,dict(v=1,key=session.key,seq=3,kind='bye'))
        finally:
            session.closed=True;worker.join(3)
            assert not worker.is_alive()
    # Claim a completely initialized spare with no extra handshake.
    logfile.unlink()
    slot=WarmSlot(Pipe);slot.prime(lambda:False)
    assert select.select([slot.wait_fd()],[],[],3)[0]
    slot.advance();assert slot.spare.initialized and slot.wait_fd() is None
    target=Phone();target.warm_slot=slot;target.until=time.monotonic()+5
    target.boot()
    wait_for(4)
    assert [x['method'] for x in methods()]==['initialize','initialized','model/list','thread/start']
    target.close()
print('OK | idle event-driven handshake completes before task; one adopted process, no speculative model call')

# Only Live approval primes the read-only capability catalog. Cache hits,
# incomplete replies, other routes, and absent image support stay distinct.
with tempfile.TemporaryDirectory() as folder:
    logfile=Path(folder)/'wire';launched=[]
    class Slow(Pipe):
        catalog_delay='.3'
    def prime_list(factory=Slow):
        global logfile
        if logfile.exists():logfile.unlink()
        cache=ModelCatalog();slot=WarmSlot(factory)
        slot.prime(lambda:False,cache)
        advance_until(slot,lambda:slot.spare is not None and slot.spare.catalog_pending);wait_for(3)
        assert slot.spare.catalog_pending and slot.spare.thread is None
        return slot,cache
    def claim(slot,cache,cls=Phone):
        target=cls();target.catalog=cache;target.warm_slot=slot;target.until=time.monotonic()+5
        target.boot()
        return target
    slot,cache=prime_list()
    p=slot.spare.p
    advance_until(slot,lambda:cache.get(Phone.preferred))
    assert cache.get(Phone.preferred) and slot.wait_fd() is None
    target=claim(slot,cache);wait_for(4)
    assert target.p is p and methods()[-1]['params']['model']==Phone.preferred
    assert [x['method'] for x in methods()]==['initialize','initialized','model/list','thread/start']
    target.close()
    # Existing verified model capability needs no list at all.
    logfile.unlink();slot=WarmSlot(Slow);slot.prime(lambda:False,cache)
    assert select.select([slot.wait_fd()],[],[],3)[0];slot.advance()
    assert slot.wait_fd() is None
    target=claim(slot,cache);wait_for(3)
    assert [x['method'] for x in methods()]==['initialize','initialized','thread/start']
    target.close()
    # Claim the in-flight response rather than issue another list.
    slot,cache=prime_list();p=slot.spare.p
    target=claim(slot,cache);wait_for(4)
    assert target.p is p and sum(x['method']=='model/list' for x in methods())==1
    target.close()
    # A text task never waits on the Live-only catalog.
    slot,cache=prime_list();p=slot.spare.p
    target=claim(slot,None,Text);wait_for(6)
    assert target.p is not p and p.poll() is not None
    assert [x['method'] for x in methods()][-3:]==['initialize','initialized','thread/start']
    assert 'model' not in methods()[-1]['params']
    target.close()
    class NoImage(Slow):
        catalog_mode='text'
    slot,cache=prime_list(NoImage)
    assert select.select([slot.wait_fd()],[],[],3)[0];slot.advance()
    assert not cache.get(Phone.preferred) and slot.spare.catalog_prepared=={}
    target=claim(slot,cache);wait_for(4)
    assert 'model' not in methods()[-1]['params']
    target.close()
    logfile.unlink()
    target=claim(slot,cache);wait_for(4)
    assert sum(x['method']=='model/list' for x in methods())==1
    target.close()
    class Paged(Slow):
        catalog_mode='paged'
    slot,cache=prime_list(Paged)
    target=claim(slot,cache);wait_for(5)
    listings=[x['params'] for x in methods() if x['method']=='model/list']
    assert listings==[{'limit':80},{'limit':80,'cursor':'second-page'}]
    assert methods()[-1]['params']['model']==Phone.preferred and cache.get(Phone.preferred)
    target.close()
    assert all(p.poll() is not None for p in launched)
print('OK | prefetched catalog, in-flight adoption, positive cache, no negative cache, text isolation')

# Recovery preparation is scheduled only after a bounded Live wait, and
# never for terminal errors, another active model, or a cancelled link.
with tempfile.TemporaryDirectory() as folder:
    logfile=Path(folder)/'wire';launched=[]
    with tempfile.TemporaryFile() as f:
        session=link.Session(f.fileno(),'c'*32,prewarm=True)
        session.warm=session.brain.warm_slot=session.writer.warm_slot=WarmSlot(Pipe)
        session.connected=True
        session.brain.active=('run',)
        session.brain.server=session.brain.new_server()
        session.prepare_recovery({'action':'ask','reason':'verbinding'})
        session.prepare_recovery({'action':'wait','reason':'controle'})
        assert not session.prime_pending
        session.prepare_recovery({'action':'wait','reason':'verbinding'})
        assert session.prime_pending and session.prime_catalog and not launched
        session.warm_idle()
        assert session.warm.spare is not None and session.warm.catalog_target is session.brain.catalog
        assert select.select([session.warm.wait_fd()],[],[],3)[0]
        session.warm.advance()
        target=claim(session.warm,session.brain.catalog);wait_for(4)
        assert [x['method'] for x in methods()]==['initialize','initialized','model/list','thread/start']
        target.close()
        session.prepare_recovery({'action':'wait','reason':'verbinding'})
        session.cancel_warm();session.warm_idle()
        assert session.warm.spare is None and len(launched)==1
        session.brain.close()
print('OK | recover connection during fresh observation, without starting another turn or delaying wait reply')

with tempfile.TemporaryFile() as f:
    session=link.Session(f.fileno(),'c'*32,prewarm=True)
    session.brain.catalog.remember(Server.preferred);session.warm.note_legacy()
    session.process(dict(v=1,key=session.key,seq=1,kind='link',client=31,controls=True,capture=True))
    assert not session.brain.catalog.get(Server.preferred) and session.warm.quiet_supported()
    session.cancel_warm()
print('OK | fresh Android pairing clears provider capability caches')

# Only an editor-presence counter; no text is sent and no model thread/list
# is created. Dismissal closes the spare; STOP consumes a stale counter.
with tempfile.TemporaryDirectory() as folder:
    logfile=Path(folder)/'wire';launched=[]
    with tempfile.TemporaryFile() as f:
        session=link.Session(f.fileno(),'c'*32,prewarm=True)
        session.warm=session.brain.warm_slot=session.writer.warm_slot=WarmSlot(Pipe)
        session.connected=True;session.client=58
        os.pwrite(f.fileno(),b'\x01',link.TEXT_HINT)
        session.text_preparation();assert session.prime_pending and not session.prime_catalog
        session.warm_idle();p=session.warm.spare.p
        assert select.select([session.warm.wait_fd()],[],[],3)[0];session.warm.advance()
        wait_for(2)
        assert [x['method'] for x in methods()]==['initialize','initialized']
        os.pwrite(f.fileno(),b'\0',link.TEXT_HINT);session.text_preparation()
        assert session.warm.spare is None and p.poll() is not None
        os.pwrite(f.fileno(),b'\x02',link.TEXT_HINT)
        session.process(dict(kind='stop',v=1,key=session.key,seq=1))
        session.text_preparation();assert not session.prime_pending
        os.pwrite(f.fileno(),b'\x03',link.TEXT_HINT);session.phase=5
        session.text_preparation();assert not session.prime_pending
        session.cancel_warm()
print('OK | text editor hint, no speculative inference or catalog, cancel and Live isolation')

# Continued typing preserves an initialized connection, but cannot keep a
# spare alive indefinitely or renew a task/catalog handshake.
from unittest.mock import patch
with tempfile.TemporaryDirectory() as folder:
    logfile=Path(folder)/'wire';launched=[]
    slot=WarmSlot(Pipe);slot.prime(lambda:False)
    assert select.select([slot.wait_fd()],[],[],3)[0];slot.advance()
    born=slot.born;p=slot.spare.p
    for seconds in (15,30,45,59):
        with patch('live_brain.time.monotonic',return_value=born+seconds):
            slot.renew_text()
            assert slot.spare.p is p
            assert slot.until<=born+60
    with patch('live_brain.time.monotonic',return_value=born+60):
        slot.expire()
    assert slot.spare is None and p.poll() is not None
print('OK | active typing renews only a bounded idle connection')

with tempfile.TemporaryFile() as f:
    session=link.Session(f.fileno(),'c'*32,prewarm=True)
    session.connected=True;session.client=58
    session.writer.p=object()
    os.pwrite(f.fileno(),b'\x01',link.TEXT_HINT)
    session.text_preparation();assert not session.prime_pending
    session.writer.p=None
    session.prepare_text_idle();assert session.prime_pending
    session.cancel_warm();session.text_hint_at-=21
    session.prepare_text_idle();assert not session.prime_pending
    session.process(dict(kind='stop',v=1,key=session.key,seq=1))
    session.prepare_text_idle();assert not session.prime_pending
print('OK | a recently active editor can replace an expired text thread, but stale hints cannot')

with tempfile.TemporaryFile() as f:
    session=link.Session(f.fileno(),'c'*32,prewarm=True)
    session.connected=True;session.client=58
    os.pwrite(f.fileno(),b'\x01',link.TEXT_HINT)
    session.text_preparation();session.cancel_warm()
    with patch.object(session.writer,'begin',return_value='Klaar'):
        session.process(dict(kind='chat',v=1,key=session.key,seq=1,
                             question='test',thread='d'*32))
    assert session.prime_pending and session.warm.spare is None
    session.cancel_warm()
    session.writer.pending=object()
    session.prepare_text_idle();assert not session.prime_pending
    session.writer.pending=None
print('OK | local text results can prepare the next connection only after answering')

# A page-reading task can overlap first-batch startup with the last few
# accepted scrolls; no preparatory process for unrelated choices.
with tempfile.TemporaryFile() as f:
    s=link.Session(f.fileno(),'c'*32,prewarm=True)
    s.brain.active=('approved',);s.brain.server=s.brain.new_server()
    s.brain.reader=link.live_brain.live_pages.Reader()
    reader=s.brain.reader;reader.pending='Omlaag'
    reader.frames=[bytearray(b'x') for _ in range(5)]
    s.prepare_page_connection({'action':'choose'});assert not s.prime_pending
    reader.frames.append(bytearray(b'x'))
    s.prepare_page_connection({'action':'wait'});assert not s.prime_pending
    s.prepare_page_connection({'action':'choose'})
    assert s.prime_pending and s.prime_catalog and s.warm.spare is None
    s.cancel_warm();s.brain.close()
print('OK | approved multi-screen read prepares the first model connection near its batch boundary')

with tempfile.TemporaryFile() as f:
    s=link.Session(f.fileno(),'c'*32,prewarm=True)
    s.brain.active=('approved',);s.brain.server=s.brain.new_server();s.brain.server.p=object()
    reader=s.brain.reader=link.live_brain.live_pages.Reader();reader.pending='Omlaag'
    reader.notes=[{'feiten':'a'}]
    s.prepare_page_connection({'action':'choose'});assert not s.prime_pending
    reader.notes.append({'feiten':'b'})
    s.prepare_page_connection({'action':'choose'});assert s.prime_pending and s.prime_catalog
    s.cancel_warm();reader.rotated=True
    s.prepare_page_connection({'action':'choose'});assert not s.prime_pending
    s.brain.server.p=None;s.brain.close()
print('OK | final page summary can use an already prepared context reset without sending pages early')

# A real private-pipe simulator explicitly rejects the optional capability.
with tempfile.TemporaryDirectory() as folder:
    logfile=Path(folder)/'wire';launched=[]
    original=PROGRAM
    PROGRAM=original.replace("if method=='initialize':result={}", """if method=='initialize':
            if 'optOutNotificationMethods' in x['params'].get('capabilities',{}):
                print(json.dumps({'id':x['id'],'error':{'code':-32602,'message':'unsupported'}}),flush=True)
                continue
            result={}""")
    try:
        slot=WarmSlot(Pipe);slot.prime(lambda:False)
        assert select.select([slot.wait_fd()],[],[],3)[0];slot.advance()
        assert slot.spare is not None and slot.spare.initializing and not slot.spare.hello_quiet
        assert select.select([slot.wait_fd()],[],[],3)[0];slot.advance()
        assert slot.spare.initialized and not slot.quiet_supported()
        wait_for(3)
        assert [x['method'] for x in methods()]==['initialize','initialize','initialized']
        target=Text();target.warm_slot=slot;target.until=time.monotonic()+5
        target.boot();assert target.warmed and len(launched)==2
        target.close()
    finally:PROGRAM=original
print('OK | idle explicit quiet rejection is resolved before a real task; legacy cached only after success')
