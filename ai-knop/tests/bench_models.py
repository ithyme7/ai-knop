"""Opt-in timing with the existing login. Synthetic navigation only."""
import sys,time,secrets,statistics,re
from pathlib import Path
src=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(src.parent/'.local/share/ai'))
import live_brain as live
class Candidate(live.Server):
    preferred=''
    def rpc(self,method,params):
        if method=='thread/start' and name!='default':params=dict(params,model=name)
        out=super().rpc(method,params)
        if method=='thread/start':
            print('active',out.get('model'),flush=True)
            if name!='default':assert out.get('model')==name
        return out
goal=re.search('DEMO_GOAL="([^"]+)"',(src/'Live.java').read_text())[1]
for name in sys.argv[1:] or ['default']:
    brain=live.Brain(Candidate,accelerate=False)
    try:
        times=[];passed=0
        base=dict(run=secrets.token_hex(16),goal=goal,apps=['Oefenscherm'],current=0,mode='assist',vision=False)
        for n,(labels,idx,previous) in enumerate([(['Zoeken','Bibliotheek','Help'],2,''),(['Startpagina','Help','Collecties'],3,'Tik op ‘Bibliotheek’'),(['Meer opties','Zoeken','Startpagina'],0,'Tik op ‘Collecties’')],1):
            t=time.monotonic()
            ans=brain.step(dict(base,tick=n,options=[dict(type='nav',label=x) for x in labels],last=previous),[],lambda:False)
            times.append(round(1000*(time.monotonic()-t)))
            good=ans['action']==('choose' if idx else 'done') and ans['index']==idx
            print(name,n,ans['action'],ans['index'],times[-1],'ms',good,flush=True)
            if not good:break
            passed+=1
        print(name,passed,'/3  total',sum(times),'ms',flush=True)
    except live.LiveError as e:print(name,type(e).__name__,str(e))
    finally:brain.close()
