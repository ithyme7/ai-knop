"""Opt-in real Codex run. Only synthetic screens, no browser or network searches."""
import argparse
import time
import uuid
from route_trial import render,live,progress
from goal_advice import public_queries

def trial(style,broad):
    goal='Onderzoek via de browser welke drie fietsverhuurders op een eiland minder dan 25 euro per dag vragen. Geef de namen en prijzen.'
    if not broad:goal=goal.replace('op een eiland','op Texel')
    first=render('Browser',[('Nieuw tabblad','Zoek op internet')],style)
    results=render('Fietsverhuur eiland Texel',[
        ('Verhuur Baken','21 euro per dag'),('Fietsplus','27 euro per dag'),
        ('Noordpunt','24 euro per dag'),('De Brug','25 euro per dag'),
        ],(style+1)%4)
    more=render('Fietsverhuur eiland Texel',[
        ('De Brug','25 euro per dag'),('Wielhuis','17 euro per dag'),
        ('Zon','29 euro per dag')],(style+2)%4)
    start=time.monotonic()
    terms=public_queries(goal,lambda:False)
    print('Codex plan',len(terms),'queries',round(time.monotonic()-start,2),'s',flush=True)
    if not terms:return False
    brain=live.Brain()
    msg=dict(run=uuid.uuid4().hex,goal=goal,mode='assist',vision=True,task=True,fastView=True,
             apps=['Chrome'],current=0,browserPlan=dict(app=0,terms=terms),ahead=True)
    shown=first
    last=''
    asked=[]
    try:
        for tick in range(1,7):
            options=[dict(type='search',label='Zoeken in deze app')]
            if shown is results:options.append(dict(type='scroll',label='Omlaag'))
            r=brain.step(dict(msg,tick=tick,last=last,options=options),[shown],lambda:False)
            print('round',tick,r['action'],r.get('reason',''),brain.diagnostics(),round(time.monotonic()-start,2),'s',r['answer'],flush=True)
            if r['action']=='wait':
                last='Wacht op de app'
                continue
            if r['action']=='choose' and r['index']==2 and shown is results:
                shown=more
                last=progress.receipt('scroll','Omlaag','','Chrome')
                continue
            if r['action']=='choose' and r['index']==1:
                if r['value'] not in terms or r['value'] in asked:return False
                asked.append(r['value'])
                shown=results
                last=progress.receipt('search','',r['value'],'Chrome')+' '+progress.UNKNOWN
                continue
            if r['action']!='done' or not asked or shown is not more:return False
            answer=r['answer'].lower()
            print(answer,flush=True)
            return all(s in answer for s in ('baken','21','noordpunt','24','wielhuis','17')) and len(asked)==1
        return False
    finally:
        brain.close()

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live',required=True,action='store_true',help='Use local Codex quota with fictional data')
    parser.add_argument('--style',type=int,choices=range(4),default=0)
    parser.add_argument('--broad',action='store_true',help='Leave the destination open')
    args=parser.parse_args()
    passed=trial(args.style,args.broad)
    print('PASS' if passed else 'FAIL')
    raise SystemExit(0 if passed else 1)
