"""Exercise the actual session and split JSON replies without model access."""
import json,os,subprocess as sp,sys,tempfile,time
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import live_brain as live
import model_link as link

PROGRAM=r'''
import sys,json,time
with open(sys.argv[1],'a',buffering=1) as log:
    for line in sys.stdin:
        x=json.loads(line)
        method=x['method']
        log.write(method+'\n')
        if method=='initialize':
            assert set(x['params'])=={'clientInfo','capabilities'}
            result={}
        elif method=='initialized':continue
        elif method=='model/list':result={'data':[]}
        elif method=='thread/start':
            assert x['params']['ephemeral'] is True
            result={'thread':{'id':'one','ephemeral':True},'sandbox':{'type':'readOnly'}}
        else:raise AssertionError(method)
        answer=json.dumps({'id':x['id'],'result':result})
        sys.stdout.write(answer[:3]);sys.stdout.flush()
        time.sleep(.015)
        sys.stdout.write(answer[3:]+'\n');sys.stdout.flush()
'''

def trial(mode):
    with tempfile.TemporaryFile() as temp,tempfile.TemporaryDirectory() as d:
        fd=temp.fileno()
        log=Path(d)/'events'
        def methods():
            return log.read_text().splitlines() if log.exists() else []
        launched=[]
        def launch(self):
            self.p=sp.Popen([sys.executable,'-u','-c',PROGRAM,str(log)],stdin=sp.PIPE,
                 stdout=sp.PIPE,bufsize=0,start_new_session=True)
            os.set_blocking(self.p.stdin.fileno(),False)
            launched.append(self.p)
        s=link.Session(fd,'c'*32,prewarm=True)
        s.client=61;s.connected=True
        def hint(code):
            os.pwrite(fd,bytes([code]),link.TEXT_HINT)
            s.prepare_idle(False)
        def stop():
            link.write_frame(fd,0,dict(v=1,key=s.key,seq=1,kind='stop'),True)
            assert s.cancelled()
            s.process(s.incoming());s.prepare_idle(False)
            assert not s.warm.spare and not s.brain.active and s.brief_cache.entry is None
        target=s.writer if mode=='text' else s.brain.new_server()
        try:
            with patch.object(live.Server,'launch',launch):
                if mode=='legacy':
                    s.client=60;hint(1)
                    assert not launched
                    s.phase=5;s.prepare_idle(True)
                else:hint(1)
                spare=s.warm.spare
                assert spare and spare.p.poll() is None and not spare.thread
                p=spare.p
                if mode=='stop':
                    s.brief_cache.entry=('test',)
                    stop()
                elif mode=='expire':
                    birth=s.warm.born
                    for i,t in enumerate((15,30,45,59),2):
                        with patch('live_brain.time.monotonic',return_value=birth+t):
                            hint(i)
                            assert s.warm.spare is spare and s.warm.until<=birth+60
                    with patch('live_brain.time.monotonic',return_value=birth+60):
                        s.prepare_idle(False)
                    assert s.warm.spare is None
                elif mode=='dismiss':hint(0)
                elif mode in ('handoff','abort-handoff','pause-handoff'):
                    # Android publishes phase 5 before dropping the editor
                    # hint. An intermediate snapshot may carry both.
                    s.phase=5;s.prepare_idle(True,1)
                    s.prepare_idle(False,0)
                    assert s.warm.spare is spare
                    if mode=='abort-handoff':stop()
                    elif mode=='pause-handoff':
                        s.phase=3;s.prepare_idle(True,0)
                        assert not s.warm.spare
                    else:
                        target.cancel=s.cancelled;target.until=time.monotonic()+4
                        target.boot()
                        assert target.warmed and target.p is p and target.prepared_ms>=0
                        assert methods()==['initialize','initialized','model/list','thread/start']
                        target.close()
                elif mode=='legacy':
                    s.phase=3;s.prepare_idle(True)
                else:
                    until=time.monotonic()+3
                    while not methods() and time.monotonic()<until:time.sleep(.005)
                    assert methods()==['initialize']
                    if mode=='ready-stop':stop()
                    else:
                        if mode=='dead':p.terminate();p.wait(timeout=2)
                        target.cancel=s.cancelled;target.until=time.monotonic()+4
                        target.boot()
                        assert target.warmed==(mode!='dead') and s.warm.spare is None
                        expected=['initialize','initialized']+([] if mode=='text' else ['model/list'])+['thread/start']
                        assert methods()==(['initialize'] if mode=='dead' else [])+expected,methods()
                        target.close()
                assert p.poll() is not None
                assert len(launched)==(2 if mode=='dead' else 1)
        finally:
            target.close();s.discard_preparation();s.writer.close();s.brain.close()
        assert all(p.poll() is not None for p in launched)

for mode in ('stop','ready-stop','dismiss','expire','text','live','legacy','dead','handoff','pause-handoff','abort-handoff'):trial(mode)
print('OK | split handshake, text and Live adoption, expired and dead processes, old client, STOP and teardown')
