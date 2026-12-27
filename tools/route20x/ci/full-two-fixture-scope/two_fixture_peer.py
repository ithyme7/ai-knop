"""Strict synthetic corpus navigation peer with no graph, case id, journal or oracle.
No fixture graph, route oracle, network, real model or arbitrary app actions.
"""
import sys,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'native-combined'))
sys.path.insert(0,str(HERE.parent/'native-pair-task'))
sys.path.insert(0,str(HERE.parent/'link-peer'))
from combined_peer import APP,UNAVAILABLE
from protocol import KEY,decode,encode,greeting
from wire_accounting import stop_gap

GOAL=re.compile(r"(?:Open|Vind en open) ‘((?:Bibliotheek|Collectie|Onderwerpen|Details|Dossier) [1-9][0-9]{2}-[0-9]{1,3})’ in (Routeproef Atlas|Routeproef Kompas)[.]")
STRUCTURAL=('Menu','Bibliotheek','Collecties','Meer opties','Overzicht','Dossiers','Overige','Resultaten')
CLOSED=('Dossiers','Overige','Resultaten')
def target(goal):
    m=GOAL.fullmatch(goal) if isinstance(goal,str) else None
    return m[1] if m else None
def goal_app(goal):
    m=GOAL.fullmatch(goal) if isinstance(goal,str) else None
    return m[2] if m else None
def decision(req):
    wanted=target(req.get('goal'));app=goal_app(req.get('goal'))
    if (wanted is None or req.get('apps')!=[app] or type(req.get('current')) is not int or
        req['current']!=0 or req.get('mode')!='assist' or req.get('vision') is not False or
        req.get('images')!=[] or req.get('body') is not None or not isinstance(req.get('options'),list)):
        return None
    opts=req['options']
    if any(type(o) is not dict or not isinstance(o.get('label'),str) for o in opts):return None
    titles=req.get('routeTitles',[])
    if not isinstance(titles,list) or any(not isinstance(t,str) for t in titles):return None
    seen=req.get('seen',[])
    if not isinstance(seen,list) or any(not isinstance(t,str) for t in seen):return None
    if titles.count(wanted)>1 or seen.count(wanted)>1:return None
    # The unmodified scanner exposes exact user-named visible text in seen.
    # This is not a unique native heading proof, so the independent journal
    # must still verify the actual destination; no hidden title is supplied.
    if (titles.count(wanted)==1 or seen.count(wanted)==1) and not any(o['label']==wanted for o in opts):
        return dict(action='done',index=0,answer=wanted+' is zichtbaar.')
    # Only actual unique visible structural options or exact user-intent target.
    # The three exact closed reviews are proposals only; the independently
    # observed native user card still owns approval. No graph, hidden expected result, position guess, coordinate, or click-
    # approval override. Propose only the exact target if manual review is
    # required; the real app and separate synthetic user still own approval.
    # Named controls remain subject to the live app's
    # normal permission/review mechanism.
    for label in (wanted,*STRUCTURAL):
        matches=[i+1 for i,o in enumerate(opts) if o['label']==label]
        if len(matches)>1:return None
        if matches:
            item=opts[matches[0]-1]
            if type(item.get('confirm',False)) is not bool:return None
            if label==wanted and item.get('type')=='named' or item.get('type')=='nav' and not item.get('confirm',False) or label in CLOSED and item.get('type')=='review' and item.get('confirm') is True:
                return dict(action='choose',index=matches[0],answer='Open de zichtbare knop '+label+'.')
    if not opts:
        return dict(action='wait',index=0,answer='Ik wacht op zichtbare navigatie.',reason='laden')
    return dict(action='ask',index=0,answer='Ik kan de gevraagde bestemming niet bevestigen.',reason='route')
def observation(req):
    # Categorical read-only telemetry; no raw goal, arbitrary option label,
    # image, coordinate or model answer is retained in this ledger.
    if req.get('kind')!='step':return {}
    wanted=target(req.get('goal'));opts=req.get('options')
    if not isinstance(opts,list) or any(type(o) is not dict for o in opts):return dict(malformed_options=True)
    return dict(option_count=len(opts),
        named_target_count=sum(wanted is not None and o.get('type')=='named' and o.get('label')==wanted for o in opts),
        closed_review_count=sum(o.get('type')=='review' and o.get('label') in CLOSED and o.get('confirm') is True for o in opts),
        target_seen=bool(wanted is not None and isinstance(req.get('seen'),list) and wanted in req['seen']))
class NavigationPeer:
    def __init__(self,key,expires):
        greeting(key,expires);self.key=key;self.expires=expires;self.seq=0
        self.last=None;self.response=None;self.requests=[]
    def receive(self,slot):
        req=decode(slot)
        if (type(req.get('v')) is not int or req['v']!=1 or req.get('key')!=self.key or
            type(req.get('seq')) is not int):raise ValueError('wrong fixture session')
        sequence=req['seq'];kind=req.get('kind')
        if sequence==self.seq and self.last is not None:
            if slot!=self.last:raise ValueError('changed duplicate')
            return self.response
        stop_gap(self.seq,sequence,kind,False)
        if self.seq==0:
            if kind!='link' or req.get('client')!=66 or req.get('controls') is not True or type(req.get('capture')) is not bool:
                raise ValueError('unexpected full client')
            answer=dict(kind='ready',live=1,advice=1,notes=0,photo=0,testlog=0,availability=0,updates=0)
        elif kind in ('stop','bye','availability'):answer=dict(kind='ack')
        elif req.get('images') or 'wachtwoord: fictieve proef' in str(req).casefold():
            answer=dict(kind='error',answer=UNAVAILABLE)
        elif kind in ('assistant','advice') and isinstance(req.get('question' if kind=='assistant' else 'goal'),str) and target(req.get('question' if kind=='assistant' else 'goal')) is not None:
            answer=dict(kind='advice',answer='Open de gevraagde app.',apps=[goal_app(req.get('question' if kind=='assistant' else 'goal'))],vision=False)
        elif kind=='step':
            run=req.get('run');tick=req.get('tick')
            if not isinstance(run,str) or not KEY.fullmatch(run) or type(tick) is not int or tick<1:
                raise ValueError('invalid route identity')
            step=decision(req)
            if step is None:answer=dict(kind='error',answer=UNAVAILABLE)
            else:answer=dict(kind='decision',run=run,tick=tick,x=0,y=0,value='',local=False,**step)
        else:answer=dict(kind='error',answer=UNAVAILABLE)
        self.seq=sequence;self.last=slot
        self.response=encode(dict(v=1,key=self.key,expires=self.expires,seq=sequence,**answer))
        self.requests.append(dict(kind=kind,sequence=sequence,response=answer['kind'],action=answer.get('action'),**observation(req)))
        return self.response
