"""Strict closed navigation peer, same actual-option policy as native combined test.
No fixture graph, route oracle, network, real model or arbitrary app actions.
"""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'native-combined'))
sys.path.insert(0,str(HERE.parent/'native-pair-task'))
sys.path.insert(0,str(HERE.parent/'link-peer'))
from combined_peer import decision,GOALS,APP,UNAVAILABLE
from protocol import KEY,decode,encode,greeting
from wire_accounting import stop_gap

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
        self.seq=sequence;self.last=slot
        self.response=encode(dict(v=1,key=self.key,expires=self.expires,seq=sequence,**answer))
        self.requests.append(dict(kind=kind,sequence=sequence,response=answer['kind'],action=answer.get('action')))
        return self.response
