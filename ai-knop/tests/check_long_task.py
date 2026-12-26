"""A 100,000-action endurance test of the actual task loop, with a
deterministic substitute for the model. No real touches, API calls or files."""
from pathlib import Path
import sys,time
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import live_brain as live
from live_progress import receipt
from live_route import CANON
N=100000
class Replay(live.Server):
    def ask(self,r,images,cancel):
        if r['beurt']==1:
            self.objectives=self.observed
            self.objectives.items=[dict(app='Atlas',resultaat='Beginpunt'),dict(app='Atlas',resultaat='Eindpunt')]
            self.objectives.proofs=[1,0]
        if r['beurt']==N+1:
            self.objectives.proofs=[1,N+1]
            return dict(action='done',index=0,x=0,y=0,value='',answer='Eindpunt bereikt.')
        return dict(action='choose',index=1,x=0,y=0,value='',answer='Verder')
def main():
    before=time.perf_counter()
    op=dict(run='4'*32,goal='Controleer de volgende kaartbladen en eindig in Atlas',apps=['Atlas'],
            current=0,mode='assist',vision=False,task=True,last='',options=[],tick=1)
    brain=live.Brain(Replay)
    # Simulated monotonic clock spans more than eleven hours. Neither an
    # actual OS session nor a real model process is kept open by this test.
    class Timer:
        now=0
        def monotonic(self):return self.now
    clock=Timer()
    try:
        with patch.object(live,'time',clock):
            for i in range(1,N+2):
                clock.now+=.4
                label=CANON[i%40]
                op.update(tick=i,options=[dict(type='nav',label=label),dict(type='nav',label=CANON[(i+2)%40])])
                result=brain.step(op,[],lambda:False)
                if i<=N:
                    assert result['action']=='choose' and result['index']==1,(i,result)
                    op['last']=receipt('nav',label,'','Atlas')
                else:assert result['action']=='done'
                if i%10000==0:
                    p=brain.progress;plan=brain.server.objectives
                    assert len(p.visits)<=32 and len(p.trail)<=32 and len(plan.facts)<=32
                    assert 1 in plan.facts and i in plan.facts
                    assert not brain.expired() and brain.task.actions==i-1
            assert brain.task.actions==N
            clock.now+=181;assert brain.expired()
    finally:brain.close()
    print('Python task • 100000 synthetic acknowledgement cycles + final proof, pinned #1, capped history and idle timeout OK • %.3f s'%(time.perf_counter()-before))
if __name__=='__main__':main()
