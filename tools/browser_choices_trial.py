"""Run Codex with shuffled Android actions and fictional browser pages.

No browser, user screenshots or actual search request. The model sees a
search widget or a results page based solely on its chosen action. Grading
uses unseen generated prices, the strict bound, names, order and coverage.
"""
import argparse
import json
import random
import re
import time
import uuid

from route_trial import render, live, progress
from goal_advice import public_queries


def grade(pairs,expected,answer,path):
    """Match complete names and amounts against the generated rows, not a tab index."""
    if not path or path[-1][2]!='done' or not {2,3}.issubset({step[1] for step in path}):
        return False
    names='|'.join(re.escape(name) for name,_ in pairs)
    seen=re.findall(r'(?<!\w)(?:'+names+r'|[0-9]+)(?!\w)',answer,re.I)
    return [s.casefold() for s in seen]==[value for key,n in expected for value in (key.casefold(),str(n))]


class TrialServer(live.PhoneServer):
    """Optional one-time transport fault on the presentation text of a final reply only."""
    def __init__(self,fault):
        super().__init__()
        self.fault=fault
        self.injected=0

    def structured(self,request,images,cancel,schema,effort='low'):
        raw=super().structured(request,images,cancel,schema,effort)
        if not self.fault or self.injected:return raw
        fields=json.loads(raw)
        if fields.get('action')!='done' or 'answer' not in fields:return raw
        self.injected=request['beurt']
        fields['answer']={'empty':'','length':'a'*(live.FINAL_UNITS+1),'format':'X\u200bY'}[self.fault]
        return json.dumps(fields)


def trial(descending=False,fault=None):
    r=random.SystemRandom()
    site=r.choice(['Ameland','Vlieland','Terschelling','Texel','Schiermonnikoog'])
    thing=r.choice(['kajaks','fietsen','surfplanken','e-bikes'])
    limit=r.randint(25,41)
    goal=f'Zoek in Chrome drie verhuurders van {thing} op {site} die minder dan {limit} euro per dag vragen. Geef alleen hun namen en dagprijzen, gesorteerd van goedkoop naar duur.'
    if descending:goal=goal.replace('van goedkoop naar duur','van duur naar goedkoop')
    names=r.sample(['Windroos','Kreek','Schelp','Bonte Pier','Bocht','Molen','Branding','Lantaarn','Zilt','Maanlicht','Vlieger','Stroom'],6)
    prices=r.sample(range(11,limit),3)+[limit,limit+7,limit+1]
    pairs=[(names[i],prices[i]) for i in [3,0,4,1,2,5]]
    views=[render('Browser',[('Nieuw tabblad','Zoek op internet')],0),
           render('Zoeken',[('Zoekveld','Zoekterm ingevuld'),('Suggesties','Vier voorgestelde websites')],1)]
    for page,group in enumerate([pairs[:4],pairs[3:]]):
        views.append(render(thing.capitalize()+' huren op '+site,[(a,str(b)+' euro per dag') for a,b in group],page+2))
    expected=sorted([p for p in pairs if p[1]<limit],key=lambda p:p[1],reverse=descending)
    start=time.monotonic()
    terms=public_queries(goal,lambda:False)
    assert terms
    server=TrialServer(fault)
    brain=live.Brain(lambda:server)
    brain.wide_answers=True
    msg=dict(run=uuid.uuid4().hex,goal=goal,mode='assist',vision=True,task=True,fastView=True,
        apps=['Chrome'],current=0,browserPlan=dict(app=0,terms=terms),ahead=True)
    pos=0;last='';path=[];answer='';ok=False
    try:
        for tick in range(1,9):
            choices=[dict(type='search',label='Zoeken in deze app'),dict(type='search',label='Google resultaten openen in deze browser')]
            if pos==2:choices.append(dict(type='scroll',label='Omlaag'))
            if pos==3:choices.append(dict(type='scroll',label='Omhoog'))
            r.shuffle(choices)
            state=dict(webView=pos>=2,forward=pos==2,backward=pos==3,focused=pos==1,query=int(pos==1))
            d=brain.step(dict(msg,browserState=state,tick=tick,last=last,options=choices),[views[pos]],lambda:False)
            index=d.get('index',0)
            sel=choices[index-1] if index else None
            path.append([tick,pos,d['action'],sel and sel['label'],round(time.monotonic()-start,2)])
            if d['action']=='wait':
                last='Wacht op de app';continue
            if d['action']=='choose' and sel['type']=='search':
                assert d['value'] in terms
                pos=1 if sel['label'].startswith('Zoeken') else 2
                last=progress.receipt('search',sel['label'],d['value'],'Chrome')+' '+(progress.FIELD if pos==1 else progress.UNKNOWN)
                continue
            if d['action']=='choose' and sel['type']=='scroll':
                last=progress.receipt('scroll',sel['label'],'','Chrome')
                pos=3 if sel['label']=='Omlaag' else 2
                continue
            if d['action']=='done':
                answer=d['answer']
                ok=grade(pairs,expected,answer,path)
            break
    finally:brain.close()
    recovered=bool(server.injected and ok and not any(
        tick>server.injected and action=='choose' for tick,_,action,_,_ in path))
    print(json.dumps(dict(channel='simulation with real Codex',goal=goal,expected=expected,
        answer=answer,path=path,verified=ok,fault=fault,injected=server.injected,
        recovered_without_new_action=recovered if fault else None)))
    return recovered if fault else ok


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model',required=True,action='store_true',
                        help='Use real Codex quota with fictional pages')
    parser.add_argument('--descending',action='store_true')
    parser.add_argument('--fault',choices=('empty','length','format'))
    args=parser.parse_args()
    raise SystemExit(0 if trial(args.descending,args.fault) else 1)
