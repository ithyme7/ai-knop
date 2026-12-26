"""Run paired Codex decisions on synthetic Android menus revealed one by one.

Codex sees the current observation and user request. With --indexed, the
candidate may also offer a fixed set of historical synthetic routes. The grader
has the route, next screen and answer key. Neither arm can act on the device.
"""
import argparse
import json
from pathlib import Path
import secrets
from statistics import median
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
# A known development example plus previously unmeasured tasks, an alternate
# route, a changed marker, early evidence and a label outside the vocabulary.
BOOK='Lees bij de boekenverzamelingen in Atlas welke rubriek zichtbaar is, Thema of Taal. Geef de naam in één woord.'
TRAVEL='Lees in het kaartgedeelte voor het verkennen van plaatsen in Atlas welke indeling je ziet, Regio of Stad. Antwoord in één woord.'
VERSION='Zoek in de ondersteuningssectie van Atlas de appinformatie. Welke kop staat er, Versie of Licentie? Eén woord.'
CASES={
    'books':(BOOK,'Taal',[('Menu','Help'),('Bibliotheek','Help'),('Collecties','Help')]),
    'travel':(TRAVEL,'Regio',[('Menu','Help'),('Verkennen','Help'),('Kaart','Help')]),
    'support':(VERSION,'Versie',[('Meer opties','Kaart'),('Help','Kaart'),('Informatie','Kaart')]),
    'changed-target':(BOOK,'Thema',[('Menu','Help'),('Overzicht','Help'),('Collecties','Help')]),
    'changed-marker':(BOOK,'Taal',[('Menu','Help'),('Bibliotheek','Help'),('Collecties','Info')]),
    'early':(BOOK,'Thema',[('Menu','Help')]),
    'other':('Zoek in de dienstregeling van Atlas of er Weekend of Werkdag staat. Eén woord.',
             'Weekend',[('Dienstregeling','Help')]),
}

def one(root,name,repeat,indexed=False):
    sys.path.insert(0,str(root/'termux'))
    import live_brain as live
    from live_progress import receipt
    class Measured(live.PhoneServer):
        calls=completed=0
        wait=0.
        def structured(self,req,images,cancel,schema,effort='low'):
            self.calls+=1
            start=time.monotonic()
            try:
                reply=super().structured(req,images,cancel,schema,effort)
                self.completed+=1
                return reply
            finally:self.wait+=time.monotonic()-start
    goal,answer,steps=CASES[name]
    if indexed:
        import sqlite3
        from menu_index import Index,indexed_server
        # Held constant across ALL tasks. These two examples were observed
        # in earlier successful menu trials. No future row is consulted.
        graph=Index(sqlite3.connect(':memory:'))
        for label in ('Bibliotheek','Overzicht'):
            trace=[(('Menu','Help'),'Menu'),((label,'Help'),label),(('Collecties','Help'),'Collecties')]
            if not graph.accept(1,trace,1,True):raise RuntimeError('Invalid synthetic history')
        Measured=indexed_server(Measured,graph,1,2)
    b=live.Brain(Measured)
    base=dict(run=secrets.token_hex(16),goal=goal,apps=['Atlas'],mode='assist',
              vision=False,task=True,instant=True,ahead=True,current=0)
    last=''
    start=time.monotonic()
    out=dict(case=name,repeat=repeat,ok=False,verified=0,local=0,steps=0,miss='action')
    try:
        for i,(wanted,anchor) in enumerate(steps+[('',steps[-1][1])],1):
            labels=[wanted,anchor] if wanted else [anchor]
            if (i+repeat)%2==0:labels.reverse()
            op=dict(base,options=[dict(type='nav',label=x) for x in labels],
                    tick=i,last=last,lookaheadWindow=17 if wanted else None)
            if not wanted:op['seen']=[answer]
            decision=b.step(op,[],lambda:False)
            out['local']+=int(decision['local'])
            out['verified']+=int(decision.get('verified',False))
            if not wanted:
                out['ok']=(decision['action']=='done' and not decision['local']
                           and decision['answer'].strip(' .').casefold()==answer.casefold())
                out['miss']='' if out['ok'] else 'answer'
                break
            if decision['action']!='choose' or not 1<=decision['index']<=len(labels):break
            if labels[decision['index']-1]!=wanted:break
            if decision.get('verified'):
                marker=decision.get('markerIndex',0)
                if not 1<=marker<=len(labels) or labels[marker-1]!=anchor:break
            last=receipt('nav',wanted,'','Atlas')
            out['steps']+=1
    except Exception as exc:
        out.update(miss=type(exc).__name__)
    finally:
        s=b.server
        out.update(model=getattr(s,'model',''),calls=getattr(s,'calls',0),completed=getattr(s,'completed',0),
                   wait=round(getattr(s,'wait',0),3),chain=getattr(b,'verified_counts',{}))
        b.close()
        if indexed:graph.db.close()
    out.update(total=round(time.monotonic()-start,3))
    return out

def summary(rows):
    a,b=([r for r in rows if r['arm']==arm] for arm in ('control','candidate'))
    keys=lambda records:sorted((r['case'],r['repeat']) for r in records)
    if (not a or keys(a)!=keys(b) or len(set(keys(a)))!=len(a)
            or len({r['model'] for r in rows})!=1
            or not all(r['model'] and r['ok'] and r['completed']==r['calls']>0 for r in rows)):
        return dict(comparable=False)
    def totals(arm):
        return dict(n=len(arm),calls=sum(r['calls'] for r in arm),verified=sum(r['verified'] for r in arm),
                    local=sum(r['local'] for r in arm),seconds=round(sum(r['total'] for r in arm),3),
                    median=round(median(r['total'] for r in arm),3))
    return dict(comparable=True,control=totals(a),candidate=totals(b))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live',required=True,action='store_true',help='Use Codex quota for these fictional observations.')
    parser.add_argument('--compare',type=Path,required=True,help='Trusted checkout for the control.')
    parser.add_argument('--repeats',type=int,choices=range(1,6),default=1)
    parser.add_argument('--cases',nargs='+',choices=CASES,default=list(CASES))
    parser.add_argument('--single',action='store_true',help=argparse.SUPPRESS)
    parser.add_argument('--indexed',action='store_true',help='Use two historical synthetic routes in the candidate only.')
    args=parser.parse_args()
    control=args.compare.resolve()
    if args.single:
        print(json.dumps(one(control,args.cases[0],args.repeats-1,args.indexed)))
        return 0
    if not (control/'termux/live_brain.py').is_file() or ROOT==control:parser.error('Select a separate baseline.')
    rows=[]
    for repeat in range(args.repeats):
        for i,name in enumerate(args.cases):
            arms=[('control',control),('candidate',ROOT)]
            if (repeat+i)%2:arms.reverse()
            for arm,root in arms:
                argv=[sys.executable,'-B',__file__,'--live','--compare',str(root),'--single','--cases',name,'--repeats',str(repeat+1)]
                if args.indexed and arm=='candidate':argv.append('--indexed')
                try:row=json.loads(subprocess.check_output(argv,timeout=140,text=True))
                except (ValueError,subprocess.SubprocessError) as exc:
                    row=dict(case=name,repeat=repeat,model='',ok=False,miss=type(exc).__name__)
                row['arm']=arm
                rows.append(row)
                print(json.dumps(row),flush=True)
    total=summary(rows)
    print(json.dumps(total),flush=True)
    return int(not total['comparable'])

if __name__=='__main__':sys.exit(main())
