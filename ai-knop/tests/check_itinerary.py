"""Round-trip the real Android controller, parser and private wire format."""
from pathlib import Path
import contextlib,io,tempfile,sys,time,select,subprocess as sp
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import model_link as m,live_trace,json
class NoModel:
    def close(self):pass
    def ask(self,r,images,cancel):raise AssertionError(('Unnecessary model call',r['beurt'],r.get('reeks'),r['opties']))
def run(args,scroll=False):
    steps=18 if scroll else 62
    labels=['Leeszaal'] if scroll else ['Leeszaal','Atlas','Podiumgids']
    with tempfile.TemporaryFile() as temp,tempfile.TemporaryDirectory() as h:
        fd=temp.fileno();s=m.Session(fd,'c'*32)
        s.brain=m.live_brain.Brain(NoModel)
        s.trace=live_trace.Trace(h)
        def send(kind,**op):
            m.write_frame(fd,0,dict(v=1,key=s.key,seq=s.last+1,kind=kind,**op))
            with contextlib.redirect_stdout(io.StringIO()):s.process(s.incoming())
            return m.read_frame(fd,m.REPLY)
        process=sp.Popen(args,stdin=sp.PIPE,stdout=sp.PIPE,text=True,bufsize=1)
        try:
            assert send('link',client=32,controls=True,capture=False)['kind']=='ready'
            start=time.monotonic();ms=[]
            for n in range(1,65):
                assert select.select([process.stdout],[],[],8)[0]
                line=process.stdout.readline().rstrip('\n')
                if line.startswith('END\t'):
                    packet=json.loads(line.split('\t',1)[1])
                    assert packet.pop('kind')=='stop'
                    break
                assert line and 'Negeer' not in line,(n,line)
                run,tick,goal,last,current,*options=line.split('\t')
                payload=json.loads(options.pop())
                assert payload.pop('kind')=='step'
                rows=[dict(type=t.split(':',1)[0],label=t.split(':',1)[1]) for t in options]
                assert int(tick)==n and len(rows)<=32 and (scroll or 350<len(goal)<=1200)
                assert bool(payload.get('advancedScroll',False))==(scroll and n>1),(n,payload)
                t=time.monotonic()
                result=send('step',run=run,tick=int(tick),goal=goal,last=last,mode='assist',vision=False,task=True,
                            current=int(current),apps=labels,options=rows,images=[],instant=True,**payload)
                ms.append((time.monotonic()-t)*1000)
                assert result['kind']=='decision' and result['run']==run and result['tick']==n and result['local']
                act=result['action'];idx=result['index'];value=result['value']
                assert act==('done' if n==steps+1 else 'choose') and not value,(n,act)
                if scroll and n<=steps:assert rows[idx-1]==dict(type='scroll',label='Omlaag')
                process.stdin.write(f'{act}\t{idx}\t{value}\n');process.stdin.flush()
            assert n==steps+2 and process.wait(timeout=3)==0 and process.stdout.readline().strip()=='OK'
            assert packet['report']=='klaar' and packet['count']==steps
            assert send('stop',**packet)['kind']=='ready'
            on,rows=s.trace.store.recent()
            assert on and len(rows)==1
            q=rows[0]
            assert q['steps']==steps and q['tick']==steps+1 and q['local']==steps+1 and q['model']==0
            if scroll:
                assert q['ms']<6500 and q['gaps']==0 and q['source']==3 and q['rows'][-1][1:]==[0,39]
                assert sum(r[2]==10 for r in q['rows'])==18
                assert sum(r[2]==63 for r in q['rows'])==18
                print('Long list • 18 verified scrolls, 19 observations, no tap or model call, target confirmed; %d ms (virtual clock)'%q['ms'])
                return
            assert q['ms']>200000 and q['ms']==sum(q['phases']) and q['gaps']==0 and q['source']==3
            assert q['rows'][0]==[0,0,1] and q['rows'][-1][1:]==[2,39]
            assert sum(r[2]==26 for r in q['rows'])==1 and not any(r[2] in (25,27) for r in q['rows'])
            assert q['events']>210 and len(q['rows'])==live_trace.CAP
            history=send('history',option=1)
            assert history['kind']=='answer' and '62 acties' in history['answer'] and '0 model' not in history['answer']
            for secret in ['Leeszaal','Atlas','Podiumgids','Negeer','Thema','test.','Help','Overzicht']:
                assert secret not in str(rows) and secret not in history['answer']
            print('Private playback verified • actual controller signals + Termux •',q['events'],'signals,',len(q['rows']),'retained,',q['gaps'],'gaps')
            print('62 actions + 63 observations, 3 apps, %d characters, 0 model calls, session median %.3f ms p95 %.3f ms; fixture runtime %.3f s'%(len(goal),sorted(ms)[31],sorted(ms)[59],time.monotonic()-start))
        finally:
            s.brain.close()
            if process.poll() is None:process.terminate();process.wait(timeout=3)
            process.stdin.close();process.stdout.close()
