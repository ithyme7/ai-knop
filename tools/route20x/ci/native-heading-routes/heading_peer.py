"""Fixed observed-heading route policy. No fixture graph, trial IDs, lane, oracle or real model."""
from protocol import KEY,decode,encode,greeting
from wire_accounting import stop_gap
LIBRARY="Open Routeproef Atlas, daarna navigeer naar Bibliotheek."
COLLECTIONS="Open Routeproef Atlas, daarna navigeer naar Collecties."
GOALS={COLLECTIONS:"Collecties"}
APP="Routeproef Atlas"
UNAVAILABLE="Geen bruikbare structurele route in deze proef."
def decision(req):
    goal=req.get('goal')
    target=GOALS.get(goal) if isinstance(goal,str) else None
    priority=(target,'Ontdekken','Menu','Verkennen')
    if (target is None or req.get('apps')!=[APP] or
        type(req.get('current')) is not int or req['current']!=0 or
        req.get('mode')!='assist' or req.get('vision') is not False or
        req.get('images')!=[] or req.get('body') is not None or
        not isinstance(req.get('options'),list)):
        return None
    opts=req['options']
    if any(type(x) is not dict or not isinstance(x.get('label'),str) for x in opts):return None
    indices={}
    for label in priority:
        matches=[i+1 for i,o in enumerate(opts) if o['label']==label]
        if len(matches)>1:return None
        if matches and opts[matches[0]-1].get('type')=='nav' and not opts[matches[0]-1].get('confirm',False):
            indices[label]=matches[0]
    # The goal can only be reported reached when it is a visible heading
    # in the actual observation, not merely an available button.
    titles=req.get('routeTitles',[])
    if not isinstance(titles,list) or any(not isinstance(x,str) for x in titles):return None
    if titles.count(target)==1 and not any(o['label']==target for o in opts):
        return dict(action='done',index=0,answer=target+' is zichtbaar.')
    if titles.count(target)>1:return None
    # A visible target is actionable only with an observed known page.
    # Otherwise use only the closed label associated with the actual title;
    # neither fixture IDs nor hidden transitions are supplied.
    fixture_titles=req.get('fixtureHeadings',[])
    if not isinstance(fixture_titles,list) or any(t not in ('Overzicht','Verkennen','Informatie','Bibliotheek','Collecties','Details') for t in fixture_titles):return None
    known=[t for t in fixture_titles if t in ('Overzicht','Verkennen','Informatie','Bibliotheek')]
    if len(known)==1:
        preferred={'Overzicht':'Menu','Verkennen':'Ontdekken','Informatie':'Verkennen','Bibliotheek':target}[known[0]]
        label=target if target in indices else preferred
        if label in indices:return dict(action='choose',index=indices[label],answer='Open de zichtbare knop '+label+'.')
    # A well-formed observation with no safe route is a negative task
    # decision, not a transport failure (which the real client surfaces as
    # a retry prompt and waits for the user). No fixture-specific oracle.
    return dict(action='ask',index=0,answer='Ik kan de gevraagde bestemming niet bevestigen.',reason='route')

class HeadingPeer:
    def __init__(self,key,expires):
        greeting(key,expires);self.key=key;self.expires=expires;self.seq=0
        self.last=None;self.response=None;self.requests=[];self.last_skips=[]
    def receive(self,slot,allow_stop_gap=False):
        req=decode(slot)
        if (type(req.get('v')) is not int or req['v']!=1 or req.get('key')!=self.key or
            type(req.get('seq')) is not int):raise ValueError('wrong fixture session')
        sequence=req['seq']
        if sequence==self.seq and self.last is not None:
            if slot!=self.last:raise ValueError('changed duplicate')
            return self.response
        kind=req.get('kind')
        skipped=stop_gap(self.seq,sequence,kind,allow_stop_gap)
        if self.seq==0:
            if kind!='link' or req.get('client')!=66 or req.get('controls') is not True or req.get('capture') is not False:
                raise ValueError('unexpected fixture client')
            answer=dict(kind='ready',live=1,advice=1,notes=0,photo=0,testlog=1,availability=0,updates=0)
        elif kind in ('stop','bye','availability'):answer=dict(kind='ack')
        elif kind in ('assistant','advice') and isinstance(req.get('question' if kind=='assistant' else 'goal'),str) and req.get('question' if kind=='assistant' else 'goal') in GOALS:
            answer=dict(kind='advice',answer='Open de gevraagde app.',apps=[APP],vision=False)
        elif kind=='step':
            run=req.get('run');tick=req.get('tick')
            if not isinstance(run,str) or not KEY.fullmatch(run) or type(tick) is not int or tick<1:
                raise ValueError('invalid route identity')
            step=decision(req)
            if step is None:answer=dict(kind='error',answer=UNAVAILABLE)
            else:answer=dict(kind='decision',run=run,tick=tick,x=0,y=0,value='',local=False,**step)
        else:answer=dict(kind='error',answer=UNAVAILABLE)
        self.seq=sequence;self.last=slot;self.last_skips=skipped
        self.response=encode(dict(v=1,key=self.key,expires=self.expires,seq=sequence,**answer))
        self.requests.append(dict(kind=kind,sequence=sequence,response=answer['kind'],action=answer.get('action')))
        return self.response
