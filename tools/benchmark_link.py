"""Time only the selected local operations. The optional CLI path never starts a model turn."""
from pathlib import Path
import argparse, json, os, statistics, struct, sys, tempfile, time, zlib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'termux'))
import brief, live_brain as live, live_route, model_link

GOAL='012345678901234567890123456789 '*3100+' Schrijf in Noord exact 000000000000000000001.'
OP=dict(run='c'*32,tick=1,task=True,fullBrief=True,goal=GOAL,apps=['Notities'],current=0,
        mode='assist',vision=False,options=[dict(type='named',label='Noord'),
        dict(type='write',label='Leeg tekstveld'),dict(type='compose',label='Concept')],seen=['Noord'])

def local():
    def compare(label,op,n=80):
        times=[[],[]]
        for r in range(-1,5):
            for mode in (r%2,1-r%2):
                start=time.perf_counter_ns()
                op(n,mode)
                if r>=0:times[mode].append((time.perf_counter_ns()-start)/1e6/n)
        full,cached=map(statistics.median,times)
        print(f'{label} median ms/op {full:.6f} -> {cached:.6f} ({full/cached:.1f}x)')
    def goals(n,reuse):
        memo=live.GoalChecks() if reuse else None
        for i in range(n):
            req=live.observation(dict(OP,tick=i+1),[],memo)
            assert req['doel']==GOAL and req['beurt']==i+1
    compare('Goal checks',goals)
    req=dict(live.observation(OP,[]),doel=GOAL+' Stop zodra Noord zichtbaar is.')
    expected=live_route.conditions(req)
    def conditions(n,reuse):
        memo=live_route.ConditionMemo() if reuse else None
        for _ in range(n):assert live_route.conditions(req,memo)==expected
    compare('Conditions',conditions)
    with tempfile.TemporaryFile() as f:
        payload=GOAL.encode()
        frames=[struct.pack('>III',i+1,len(payload),0)+payload for i in range(80)]
        def body(n,reuse):
            cache=brief.BodyCache() if reuse else None
            for i,raw in enumerate(frames):
                os.pwrite(f.fileno(),raw,brief.OFFSET)
                op=dict(kind='step',run=OP['run'],tick=i+1,seq=i+1,goal='',
                        body=[len(raw),zlib.crc32(raw)])
                brief.read(f.fileno(),op,35,cache)
                assert op['goal']==GOAL
        compare('Exact body with CRC',body)
    obj=dict(action='choose',index=1,answer='Ik open Noord.',x=0,y=0,value='')
    def decisions(n,reuse):
        for _ in range(n):
            answer=live.decision_object(obj,req) if reuse else live.decision(json.dumps(obj),req)
            assert answer==obj
    compare('Decoded response',decisions,800)

def cli(prepared):
    calls=[]
    class Timed(live.PhoneServer):
        def write(self,msg):
            method=msg['method']
            if method not in ('initialize','initialized','model/list','thread/start'):
                raise AssertionError('No model turns allowed')
            if method=='initialize':assert set(msg['params'])=={'clientInfo','capabilities'}
            calls.append(method)
            return super().write(msg)
    with tempfile.TemporaryFile() as f:
        s=model_link.Session(f.fileno(),'c'*32,prewarm=True)
        s.client=61;s.connected=True;s.warm.factory=Timed;s.brain.factory=Timed
        target=s.brain.new_server()
        try:
            if prepared:
                os.pwrite(s.fd,b'\x01',model_link.TEXT_HINT)
                s.prepare_idle(False)
                time.sleep(1)  # simulated typing outside measured interval
                assert calls==['initialize'] and s.warm.spare.thread is None
            start=time.monotonic()
            target.cancel=s.cancelled;target.until=start+8
            target.boot()
            elapsed=(time.monotonic()-start)*1000
            assert target.warmed==prepared
            assert calls==['initialize','initialized','model/list','thread/start']
            assert target.model==live.PhoneServer.preferred
            return round(elapsed,2)
        finally:
            target.close();s.discard_preparation();s.writer.close();s.brain.close()

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--cli',action='store_true',help='Use local Codex to initialize ephemeral sessions, no inference')
    if not ap.parse_args().cli:local()
    else:
        samples=[[],[]]
        for i in range(7):
            for mode in (i%2,1-i%2):samples[mode].append(cli(bool(mode)))
        for name,values in zip(('cold','prepared'),samples):
            print(name,values,'median ms',statistics.median(values))
