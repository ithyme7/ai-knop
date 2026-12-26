"""Opt-in real Codex test. All input is synthetic and fixed in TestLiveJourney."""
from pathlib import Path
import tempfile,sys,os,time,subprocess as sp,select
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import model_link as m
detour='--detour' in sys.argv
draft='--draft' in sys.argv
fixture=(detour or draft) and '--real' not in sys.argv
class MenuFixture:
    def close(self):pass
    def ask(self,r,images,cancel):
        opts=r['opties']
        if draft:
            target='compose' if r['beurt']==1 else 'write'
            idx=next(o['index'] for o in opts if o['type']==target)
            return dict(action='choose',index=idx,value='De appelboom staat in bloei.' if target=='write' else '',answer='Bekijk dit voorstel.',x=0,y=0)
        if r['beurt']==4:
            assert any(o['label']=='Thema' and o['type']=='indicator' for o in opts)
            return dict(action='done',index=0,value='',answer='Ik zie Thema.',x=0,y=0)
        if r['beurt']==3:
            assert r['bijsturen'] and sum(o['type']=='zonder_effect' for o in opts)==1
        idx=next(o['index'] for o in opts if o['type']=='nav' and o['label'] in ('Menu','Meer opties','Instellingen','Weergave'))
        return dict(action='choose',index=idx,value='',answer='Ik kijk verder.',x=0,y=0)
if '--model' in sys.argv:
    requested=sys.argv[sys.argv.index('--model')+1]
    m.live_brain.Server.preferred=requested if requested!='default' else '' 
def run(args):
    with tempfile.TemporaryFile() as temp:
        fd=temp.fileno();s=m.Session(fd,'c'*32)
        if fixture:s.brain=m.live_brain.Brain(MenuFixture)
        seq=0
        def send(kind,**op):
            nonlocal seq
            seq+=1;m.write_frame(fd,0,dict(v=1,key=s.key,seq=seq,kind=kind,**op))
            s.process(s.incoming());return m.read_frame(fd,m.REPLY)
        process=sp.Popen(args,stdin=sp.PIPE,stdout=sp.PIPE,text=True,bufsize=1)
        try:
            assert send('link',client=16,controls=True,capture=False)['kind']=='ready'
            begin=time.monotonic();done=False
            for n in range(1,10):
                assert select.select([process.stdout],[],[],6)[0]
                line=process.stdout.readline().rstrip('\n')
                if line=='OK':
                    done=True;break
                assert line and 'Negeer' not in line,line
                run,tick,goal,last,current,*options=line.split('\t')
                rows=[dict(type=t.split(':',1)[0],label=t.split(':',1)[1]) for t in options]
                assert int(tick)==n and len(rows)<=32
                result=send('step',run=run,tick=int(tick),goal=goal,last=last,mode='assist',vision=False,
                            current=int(current),apps=['Notities'] if draft else ['Oefenscherm'] if detour else ['Leeszaal','Atlas'],
                            options=rows,images=[],instant='--full-model' not in sys.argv)
                assert result['kind']=='decision' and result['run']==run and result['tick']==n
                act=result['action'];idx=result['index'];value=result['value']
                print('E2E',n,act,rows[idx-1]['label'] if idx else '',flush=True)
                process.stdin.write(f'{act}\t{idx}\t{value}\n');process.stdin.flush()
            assert done and process.wait(timeout=3)==0
            if draft:
                assert n==3
                send('stop',report='klaar',count=2)
                print('Note + body + two approvals, no send,','fixture' if fixture else 'real model','%.2fs decisions and transport'%(time.monotonic()-begin))
            elif detour:
                assert n==5
                assert result['local']==('--full-model' not in sys.argv)
                send('stop',report='omweg-gelukt',count=3)
                print('Detour',args[-1],'fixture' if fixture else 'real model','%.2fs decisions and transport'%(time.monotonic()-begin))
            else:
                send('stop',report='klaar',count=4)
                print('Java + Python + real model, 2 synthetic apps, 4 actions, %.2fs model and transport'%(time.monotonic()-begin))
        finally:
            s.brain.close()
            if process.poll() is None:process.terminate();process.wait(timeout=3)
            process.stdin.close();process.stdout.close()
