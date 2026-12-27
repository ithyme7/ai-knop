"""Read-only fixed structural heading peer, no app graph, fixture IDs or oracle."""
from protocol import KEY,decode,encode,greeting
from wire_accounting import stop_gap
GOAL="Ga naar Collecties op dit scherm."
APP="Routeproef Atlas"
TITLE="Collecties"
ANSWER="Android toont de paginatitel ‘Collecties’. Je bent al op de gevraagde pagina."
UNAVAILABLE="Ik kan de gevraagde paginatitel niet bevestigen."
def decision(req):
    if (req.get('goal')!=GOAL or req.get('apps')!=[APP] or type(req.get('current')) is not int or
        req['current']!=0 or req.get('mode')!='assist' or req.get('vision') is not False or
        req.get('images')!=[] or req.get('body') is not None or not isinstance(req.get('options'),list)):
        return None
    opts=req['options'];titles=req.get('routeTitles',[])
    if (any(type(x) is not dict or not isinstance(x.get('label'),str) for x in opts) or
        not isinstance(titles,list) or any(not isinstance(x,str) for x in titles)):return None
    if titles.count(TITLE)==1 and not any(o['label'].casefold()==TITLE.casefold() for o in opts):
        return dict(action='done',index=0,answer=ANSWER)
    return dict(action='ask',index=0,answer=UNAVAILABLE,reason='route')
class DestinationPeer:
    def __init__(self,key,expires):
        greeting(key,expires);self.key=key;self.expires=expires;self.seq=0
        self.last=None;self.response=None;self.last_skips=[]
    def receive(self,slot,allow_stop_gap=False):
        req=decode(slot)
        if type(req.get('v')) is not int or req['v']!=1 or req.get('key')!=self.key or type(req.get('seq')) is not int:
            raise ValueError('wrong fixture session')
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
        elif kind in ('assistant','advice') and req.get('question' if kind=='assistant' else 'goal')==GOAL:
            answer=dict(kind='advice',answer='Controleer de huidige app.',apps=[APP],vision=False)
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
        return self.response
