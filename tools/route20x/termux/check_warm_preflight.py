"""Actual 10.6 pipe/Session bootstrap, a local fake child, no Codex/model/device."""
import argparse
import json
import os
from pathlib import Path
import select
import subprocess as sp
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

# A separate fake stdio process, with deterministic simulated response delays
# and split frames. It refuses every possible method carrying task data.
PROGRAM=r'''
import json,sys,time
path,mode,init_delay,list_delay,thread_delay=sys.argv[1:]
delays=dict(initialize=float(init_delay),**{'model/list':float(list_delay),'thread/start':float(thread_delay)})
with open(path,'a',buffering=1) as log:
    for line in sys.stdin:
        x=json.loads(line);method=x['method'];params=x['params']
        assert method in ('initialize','initialized','model/list','thread/start')
        log.write(json.dumps(dict(method=method,params=params))+'\n')
        if method=='initialize':
            assert set(params)=={'clientInfo','capabilities'}
            result={}
        elif method=='initialized':
            assert params=={}
            continue
        elif method=='model/list':
            assert params=={'limit':80}
            result={'data':[
                {'id':'gpt-6.1-terra','inputModalities':['text'] if mode=='no-image' else ['text','image']},
                {'id':'alternate','inputModalities':['image']}]}
        else:
            assert params['ephemeral'] is True
            assert params.get('environments')==[]
            assert params.get('selectedCapabilityRoots')==[]
            result={'thread':{'id':'one','ephemeral':mode!='bad-thread'},'sandbox':{'type':'readOnly'},
                    'model':params.get('model','default')}
        if mode=='die-list' and method=='model/list':sys.exit(0)
        if mode=='permission' and method=='model/list':
            print(json.dumps({'id':99,'method':'item/tool/call'}),flush=True)
            continue
        if mode=='bad-list' and method=='model/list':result={'data':{}}
        time.sleep(delays[method]/2)
        answer=json.dumps({'id':x['id'],'error':{'code':-32000,'message':'unavailable'}}
            if mode=='list-error' and method=='model/list' else {'id':x['id'],'result':result})
        sys.stdout.write(answer[:3]);sys.stdout.flush()
        time.sleep(delays[method]/2)
        sys.stdout.write(answer[3:]+'\n');sys.stdout.flush()
'''


class Fixture:
    def __init__(self,preflight=False,modes=('normal',),delays=(.04,.10,.025)):
        self.preflight=preflight
        self.modes=modes
        self.delays=delays
        self.procs=[];self.targets=[]
        self.dir=tempfile.TemporaryDirectory()
        self.fd=os.open(str(Path(self.dir.name)/'slot'),os.O_RDWR|os.O_CREAT,0o600)
        cfg={'prewarm_live':True} if preflight else {}
        self.s=link.Session(self.fd,'d'*32,prewarm=True,**cfg)
        self.s.connected=True;self.s.client=61
        outer=self

        def launch(server):
            i=len(outer.procs)
            mode=outer.modes[min(i,len(outer.modes)-1)]
            path=str(Path(outer.dir.name)/f'proc{i}.jsonl')
            server.p=sp.Popen([sys.executable,'-u','-c',PROGRAM,path,mode,*map(str,outer.delays)],
                stdin=sp.PIPE,stdout=sp.PIPE,bufsize=0,start_new_session=True)
            os.set_blocking(server.p.stdin.fileno(),False)
            outer.procs.append(server.p)
        self.mock=patch.object(live.Server,'launch',launch)
        self.mock.start()

    def records(self,i=0):
        p=Path(self.dir.name)/f'proc{i}.jsonl'
        return [json.loads(row) for row in p.read_text().splitlines()] if p.exists() else []

    def methods(self,i=0):return [r['method'] for r in self.records(i)]

    def phase(self,n):
        os.pwrite(self.fd,bytes([n]),30721)
        changed=self.s.phase!=n
        self.s.phase=n;self.s.prepare_idle(changed)

    def hint(self,n):
        os.pwrite(self.fd,bytes([n]),link.TEXT_HINT)
        self.s.prepare_idle(False)

    def until(self,condition,timeout=3):
        deadline=time.monotonic()+timeout
        while not condition():
            if time.monotonic()>=deadline:raise AssertionError('timeout in local fixture')
            self.s.prepare_idle(False)
            time.sleep(.001)

    def target(self,text=False):
        target=self.s.writer if text else self.s.brain.new_server()
        target.cancel=self.s.cancelled;target.until=time.monotonic()+4
        self.targets.append(target)
        return target

    def stop(self):
        link.write_frame(self.fd,0,dict(v=1,key=self.s.key,seq=1,kind='stop'),True)
        assert self.s.cancelled()
        self.s.process(self.s.incoming())
        self.s.prepare_idle(False)

    def close(self):
        try:
            self.s.discard_preparation()
            for target in self.targets:target.close()
            self.s.writer.close();self.s.brain.close()
        finally:
            self.mock.stop()
            os.close(self.fd)
            self.dir.cleanup()
        assert all(p.poll() is not None for p in self.procs), 'leaked fake child'


class PreflightTests(unittest.TestCase):
    def begin(self,**kwargs):
        f=Fixture(preflight=True,**kwargs)
        self.addCleanup(f.close)
        return f

    def assertAdopted(self,f,t,expected_model='gpt-6.1-terra'):
        self.assertTrue(t.warmed)
        self.assertEqual(t.model,expected_model)
        self.assertEqual(len(f.procs),1)
        self.assertEqual(f.methods(),['initialize','initialized','model/list','thread/start'])
        self.assertIsNone(t.warm_stage)
        self.assertIsNone(t.warm_model_ids)
        self.assertIsNone(f.s.warm.spare)

    def test_ready_adoption_does_not_duplicate_list_or_open_early_thread(self):
        f=self.begin();f.phase(5)
        f.until(lambda:f.s.warm.stage=='ready')
        self.assertEqual(f.methods(),['initialize','initialized','model/list'])
        self.assertIsNone(f.s.warm.spare.thread)
        self.assertEqual(f.s.warm.watching(),(None,False,0))
        t=f.target();t.boot();self.assertAdopted(f,t)

    def test_partial_initialize_buffer_transfers_on_adoption(self):
        f=self.begin(delays=(.10,.10,.025));f.phase(5)
        f.until(lambda:f.s.warm.spare and f.s.warm.stage=='initialize' and len(f.s.warm.spare.buf)>0)
        self.assertNotIn(b'\n',f.s.warm.spare.buf)
        t=f.target();t.boot();self.assertAdopted(f,t)

    def test_pending_list_with_partial_frame_transfers_on_adoption(self):
        f=self.begin(delays=(.02,.16,.025));f.phase(5)
        f.until(lambda:f.s.warm.stage=='listing' and len(f.s.warm.spare.buf)>0)
        self.assertNotIn(b'\n',f.s.warm.spare.buf)
        t=f.target();t.boot();self.assertAdopted(f,t)

    def test_missing_image_capability_keeps_default_model(self):
        f=self.begin(modes=('no-image',));f.phase(5)
        f.until(lambda:f.s.warm.stage=='ready')
        t=f.target();t.boot();self.assertAdopted(f,t,'default')
        self.assertNotIn('model',f.records()[-1]['params'])

    def test_valid_list_error_retains_existing_default_fallback(self):
        for stage in ('listing','ready'):
            f=self.begin(modes=('list-error',));f.phase(5)
            f.until(lambda:f.s.warm.stage==stage)
            t=f.target();t.boot();self.assertAdopted(f,t,'default')
            self.assertNotIn('model',f.records()[-1]['params'])

    def test_typing_hint_does_not_prefetch_model_list(self):
        f=self.begin();f.hint(1)
        f.until(lambda:f.methods()==['initialize'])
        time.sleep(.08);f.s.prepare_idle(False)
        self.assertEqual(f.methods(),['initialize'])
        self.assertFalse(f.s.warm.preflight_until)
        t=f.target(text=True);t.boot()
        self.assertTrue(t.warmed)
        self.assertEqual(f.methods(),['initialize','initialized','thread/start'])

    def test_phase_exit_revokes_live_preflight(self):
        for phase in (0,1,2,3,4):
            with self.subTest(phase=phase):
                f=self.begin();f.phase(5)
                f.until(lambda:f.s.warm.stage=='listing')
                f.phase(phase)
                self.assertIsNone(f.s.warm.spare)
                self.assertIsNotNone(f.procs[0].poll())
                self.assertNotIn('thread/start',f.methods())

    def test_stop_during_all_live_preflight_stages(self):
        for stage in ('initialize','listing','ready'):
            with self.subTest(stage=stage):
                f=self.begin();f.phase(5)
                f.until(lambda:f.s.warm.stage==stage)
                f.stop()
                self.assertIsNone(f.s.warm.spare)
                self.assertIsNotNone(f.procs[0].poll())
                self.assertNotIn('thread/start',f.methods())

    def test_bad_list_or_permission_request_does_not_open_thread(self):
        for mode in ('bad-list','permission','die-list'):
            with self.subTest(mode=mode):
                f=self.begin(modes=(mode,'normal'));f.phase(5)
                f.until(lambda:f.s.warm.spare is None)
                self.assertNotIn('thread/start',f.methods())
                t=f.target();t.boot()
                self.assertFalse(t.warmed)
                self.assertEqual(t.model,'gpt-6.1-terra')
                self.assertEqual(f.methods(1),['initialize','initialized','model/list','thread/start'])

    def test_permission_or_malformed_list_during_adoption_fails_closed(self):
        for mode in ('permission','bad-list'):
            f=self.begin(modes=(mode,));f.phase(5)
            f.until(lambda:f.s.warm.stage=='listing')
            t=f.target()
            with self.assertRaises(live.LiveError):t.boot()
            self.assertIsNone(t.thread)
            self.assertNotIn('thread/start',f.methods())

    def test_fallback_slot_wait_can_wake_on_cli_without_consuming_it(self):
        read,write=os.pipe()
        watcher=link.SlotWatch.__new__(link.SlotWatch)
        watcher.fd=watcher.wake=-1
        try:
            os.write(write,b'x')
            start=time.monotonic()
            self.assertEqual(watcher.wait(.4,.3,read),0)
            self.assertLess(time.monotonic()-start,.25)
            self.assertEqual(os.read(read,1),b'x')
        finally:
            os.close(read);os.close(write);watcher.close()

    def test_ordinary_thread_is_still_checked(self):
        f=self.begin(modes=('bad-thread',));f.phase(5)
        f.until(lambda:f.s.warm.stage=='ready')
        t=f.target()
        with self.assertRaises(live.LiveError):t.boot()
        self.assertIsNone(t.thread)
        self.assertEqual(f.methods(),['initialize','initialized','model/list','thread/start'])

    def test_metadata_never_reused_across_processes(self):
        f=self.begin(modes=('normal','no-image'));f.phase(5)
        f.until(lambda:f.s.warm.stage=='ready')
        first=f.target();first.boot();first.close()
        f.phase(0);f.phase(5)
        f.until(lambda:f.s.warm.stage=='ready')
        second=f.target();second.boot()
        self.assertEqual(second.model,'default')
        self.assertNotIn('model',f.records(1)[-1]['params'])
        self.assertEqual(len(f.procs),2)

    def test_expiry_kills_preflight_without_starting_thread(self):
        f=self.begin();f.phase(5)
        f.until(lambda:f.s.warm.stage=='ready')
        with patch.object(live.time,'monotonic',return_value=f.s.warm.until):
            f.s.prepare_idle(False)
        self.assertIsNone(f.s.warm.spare)
        self.assertIsNotNone(f.procs[0].poll())
        self.assertNotIn('thread/start',f.methods())

    def test_idle_limit_then_pending_reply_can_be_adopted(self):
        f=self.begin(delays=(.03,.15,.025));f.phase(5)
        f.until(lambda:f.s.warm.stage=='listing')
        f.s.warm.preflight_until=time.monotonic()-.01
        self.assertEqual(f.s.warm.watching(),(None,False,0))
        f.s.prepare_idle(False)
        self.assertEqual(f.s.warm.stage,'listing')
        t=f.target();t.boot();self.assertAdopted(f,t)

    def test_active_task_owner_stops_watching_cli_pipe(self):
        f=self.begin();f.phase(5)
        f.until(lambda:f.s.warm.stage=='listing')
        f.s.brain.active=('fake-local-task',)
        f.s.prepare_idle(False)
        self.assertEqual(f.s.warm.watching(),(None,False,0))
        f.s.brain.active=None
        t=f.target();t.boot();self.assertAdopted(f,t)

    def test_racing_text_task_does_not_adopt_live_metadata(self):
        f=self.begin();f.phase(5)
        f.until(lambda:f.s.warm.stage=='ready')
        t=f.target(text=True);t.boot()
        self.assertFalse(t.warmed)
        self.assertEqual(f.methods(),['initialize','initialized','model/list'])
        self.assertEqual(f.methods(1),['initialize','initialized','thread/start'])

    def test_server_buffered_row_limits_and_permission_guards(self):
        t=live.Server()
        for row in (b'[]\n',b'{broken}\n',b'x'*3_000_001,b'{"id":1,"method":"item/tool/call"}\n'):
            t.buf=bytearray(row)
            with self.assertRaises(live.LiveError):t.buffered_row()
        t.buf=bytearray(b'{"id":1,')
        self.assertIsNone(t.buffered_row())
        t.buf.extend(b'"result":{}}\n{"hello":1}\n')
        self.assertEqual(t.buffered_row(),{'id':1,'result':{}})
        self.assertEqual(t.buffered_row(),{'hello':1})
        self.assertIsNone(t.buffered_row())

    def test_actual_idle_loop_wakes_for_split_replies_then_sleeps(self):
        f=self.begin()
        s=f.s;calls=0;original=s.incoming
        def incoming():
            nonlocal calls
            calls+=1
            return original()
        s.incoming=incoming
        errors=[]
        def loop():
            try:s.loop()
            except Exception as exc:errors.append(exc)
        worker=threading.Thread(target=loop)
        worker.start()
        try:
            os.pwrite(f.fd,bytes([5]),30721)
            deadline=time.monotonic()+3
            while s.warm.stage!='ready' and time.monotonic()<deadline:time.sleep(.002)
            self.assertEqual(s.warm.stage,'ready')
            self.assertEqual(f.methods(),['initialize','initialized','model/list'])
            time.sleep(.03);before=calls;time.sleep(.08)
            if s.events.fd>=0:self.assertEqual(calls,before)
            link.write_frame(f.fd,0,dict(v=1,key=s.key,seq=1,kind='stop'),True)
            deadline=time.monotonic()+3
            while s.last!=1 and time.monotonic()<deadline:time.sleep(.002)
            self.assertEqual(s.last,1)
            deadline=time.monotonic()+2
            while s.warm.spare is not None and time.monotonic()<deadline:time.sleep(.002)
            self.assertIsNone(s.warm.spare)
        finally:
            s.closed=True;worker.join(3)
        self.assertFalse(worker.is_alive())
        self.assertFalse(errors,errors)
        self.assertNotIn('thread/start',f.methods())


def sample(preflight,lead_ms):
    f=Fixture(preflight=preflight)
    try:
        # Cold is a separate arm, with no hint or idle preparation.
        if lead_ms is not None:
            start=time.monotonic()
            f.phase(5)
            deadline=start+lead_ms/1000
            while time.monotonic()<deadline:
                if preflight:
                    f.s.prepare_idle(False)
                    fd,buffered,limit=f.s.warm.watching()
                    if buffered:continue
                    delay=max(0,deadline-time.monotonic())
                    if fd is not None:select.select([fd],[],[],min(delay,max(0,limit-time.monotonic())))
                    elif delay:time.sleep(delay)
                else:time.sleep(max(0,deadline-time.monotonic()))
        t=f.target()
        start=time.perf_counter_ns();t.boot();ms=(time.perf_counter_ns()-start)/1e6
        expected=['initialize','initialized','model/list','thread/start']
        if f.methods()!=expected or t.model!='gpt-6.1-terra' or len(f.procs)!=1:
            raise AssertionError('different bootstrap semantics: '+str(f.methods()))
        return dict(lead_ms=lead_ms,thread_ready_ms=ms,warmed=t.warmed,correct=True,
                    actual_model_calls=0,device_runs=0,measurement='local_fake_stdio_bootstrap')
    finally:f.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('--sample',choices=('cold','0','25','75','150','250'))
    parser.add_argument('--preflight',action='store_true')
    args=parser.parse_args()
    sys.path.insert(0,str(args.root.resolve()/'termux'))
    import live_brain as live
    import model_link as link
    if args.sample is not None:
        print(json.dumps(sample(args.preflight,None if args.sample=='cold' else int(args.sample))))
    else:unittest.main(argv=[sys.argv[0]],verbosity=2)
