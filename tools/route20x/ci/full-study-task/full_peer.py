"""Read-only, deterministic synthetic peer. No fixture oracle, model or network.
Answers derive solely from numeric label text in the actual step envelope.
An absent/ambiguous observation is a failure to answer, not a guessed value.
"""
import re
from protocol import KEY,decode,encode,greeting
from wire_accounting import stop_gap

GOAL="Lees op dit scherm de waarden bij ‘Versie’ en ‘Aantal’."
GOALS=(GOAL,"Wat staat er op dit scherm bij ‘Versie’ en ‘Aantal’?",
       "Wat staat er bij ‘Versie’ en ‘Aantal’ op dit scherm?",
       "Geef op dit scherm de waarden bij ‘Versie’ en ‘Aantal’.")
APP="Routeproef Atlas"
UNAVAILABLE="Onvoldoende zichtbare gegevens voor deze proef."
PATTERNS={
    'version':re.compile(r'Versie: [0-9]{1,6}(?:\.[0-9]{1,6}){1,4}\Z'),
    'count':re.compile(r'Aantal: [0-9]{1,9}\Z'),
}

def valid_observation(request):
    if (request.get('goal') not in GOALS or request.get('apps')!=[APP] or
        type(request.get('current')) is not int or request['current']!=0 or
        request.get('mode')!='assist' or request.get('vision') is not False or
        request.get('images')!=[] or request.get('body') is not None or
        not isinstance(request.get('options'),list)):
        return False
    return all(type(item) is dict and isinstance(item.get('label'),str) for item in request['options'])

def observation_answer(request):
    if not valid_observation(request):return None
    # Option labels only: do not infer missing values from a bare title,
    # goal, last response, route hints, fixture identifiers, or external data.
    labels={k:[] for k in PATTERNS}
    for item in request['options']:
        if type(item) is not dict or not isinstance(item.get('label'),str):
            return None
        label=item['label']
        # Any duplicate or invalid label with the same prefix invalidates
        # this simple observation. We never use button values as facts.
        for key,pattern in PATTERNS.items():
            prefix='Versie' if key=='version' else 'Aantal'
            if label.casefold().startswith(prefix.casefold()+':'):
                if item.get('type')!='mark' or not pattern.fullmatch(label):
                    return None
                labels[key].append(label)
    if any(len(values)!=1 for values in labels.values()):return None
    return 'Android geeft op dit scherm door: '+labels['version'][0]+'; '+labels['count'][0]+'.'

class FullStudyPeer:
    def __init__(self,key,expires):
        greeting(key,expires)
        self.key=key;self.expires=expires;self.seq=0
        self.last=None;self.response=None;self.requests=[];self.last_skips=[]
    def receive(self,slot):
        request=decode(slot)
        if (type(request.get('v')) is not int or request['v']!=1 or
            request.get('key')!=self.key or type(request.get('seq')) is not int):
            raise ValueError('wrong synthetic session')
        sequence=request['seq']
        if sequence==self.seq and self.last is not None:
            if slot!=self.last:raise ValueError('changed duplicate sequence')
            return self.response
        kind=request.get('kind')
        self.last_skips=stop_gap(self.seq,sequence,kind,False)
        if self.seq==0:
            if (kind!='link' or request.get('client')!=66 or
                request.get('controls') is not True or type(request.get('capture')) is not bool):
                raise ValueError('unexpected task client capabilities')
            answer=dict(kind='ready',live=1,advice=1,notes=0,photo=0,testlog=0,availability=0,updates=0)
        elif kind in ('stop','bye','availability'):
            answer=dict(kind='ack')
        elif request.get('images') or 'wachtwoord: fictieve proef' in str(request).casefold():
            answer=dict(kind='error',answer=UNAVAILABLE)
        elif kind in ('advice','assistant') and request.get('goal' if kind=='advice' else 'question') in GOALS:
            # The task identifies the current viewport, but not any values.
            answer=dict(kind='advice',answer='Controleer de huidige app.',apps=['Huidige app'],vision=False)
        elif kind=='step':
            run=request.get('run');tick=request.get('tick')
            if not isinstance(run,str) or not KEY.fullmatch(run) or type(tick) is not int or tick<1:
                raise ValueError('invalid task identity')
            observed=observation_answer(request)
            if observed is None and valid_observation(request):
                answer=dict(kind='decision',run=run,tick=tick,action='ask',index=0,x=0,y=0,
                    value='',answer=UNAVAILABLE,local=False,reason='route')
            elif observed is None:answer=dict(kind='error',answer=UNAVAILABLE)
            else:answer=dict(kind='decision',run=run,tick=tick,action='done',index=0,x=0,y=0,
                value='',answer=observed,local=False)
        else:
            answer=dict(kind='error',answer=UNAVAILABLE)
        self.seq=sequence;self.last=slot
        self.requests.append(dict(sequence=sequence,kind=kind,response=answer['kind']))
        self.response=encode(dict(v=1,key=self.key,expires=self.expires,seq=sequence,**answer))
        return self.response
