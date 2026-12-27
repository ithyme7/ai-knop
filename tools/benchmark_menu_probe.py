"""Isolated generated menus. Only synthetic labels, no phone connection."""
import sys,json,time,secrets
from pathlib import Path
src=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(src/'termux'))
import live_brain as live
from live_progress import receipt
def nav(label):return dict(type='nav',label=label)
class Probe(live.PhoneServer):
    calls=0
    sessions=0
    def start_thread(self):
        self.sessions+=1;return super().start_thread()
    def structured(self,req,images,cancel,schema,effort='low'):
        self.calls+=1
        t=time.monotonic()
        result=super().structured(req,images,cancel,schema,effort)
        p=json.loads(result)
        print('MODEL',req['beurt'],p.get('action'),p.get('index'),p.get('na_openen','_'),p.get('vooruit',[]),round(time.monotonic()-t,2),flush=True)
        return result

def one(late=False):
    b=live.Brain(Probe)
    base=dict(run=secrets.token_hex(16),goal='Lees bij de boekenverzamelingen in Atlas welke rubriek zichtbaar is, Thema of Taal. Geef de naam in één woord.',apps=['Atlas'],mode='assist',vision=False,task=True,instant=True,ahead=True,lookaheadWindow=17)
    last='';t=time.monotonic();done=False
    try:
        path=('Menu','Bibliotheek','Collecties','')
        if late:path=('Home',*path)
        for i,label in enumerate(path,1):
            opts=[nav(label),nav('Help')] if label else [nav('Help')]
            if late and i==1:opts=[nav(label)]
            if i%2==0:opts.reverse()
            op=dict(base,current=0,tick=i,options=opts,last=last)
            if late and i==1:op.update(lookaheadWindow=None)
            if not label:op.update(seen=['Taal'],lookaheadWindow=None)
            d=b.step(op,[],lambda:False)
            kind=d['action']
            chosen=opts[d['index']-1]['label'] if kind=='choose' else ''
            print('RESPONSE',i,kind,chosen,d['local'],d.get('verified',False),flush=True)
            if not label:
                done=kind=='done' and d['answer'].strip(' .').casefold()=='taal'
                break
            if kind!='choose' or chosen!=label:break
            last=receipt('nav',label,'','Atlas')
        print('RESULT',done,b.server.calls,b.server.sessions,b.server.tools.turns if b.server.tools else 0,getattr(b,'verified_counts',{}),round(time.monotonic()-t,2))
    finally:b.close()
    return done

if __name__=='__main__':
    if sys.argv[1:] not in (['--live'],['--live','--late']):
        sys.exit('Use --live for real model requests on fictional menus. Add --late to start outside the menu.')
    sys.exit(not one('--late' in sys.argv))
