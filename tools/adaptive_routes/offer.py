"""Route offers contain exclusively closed navigation labels and opaque short codes."""
from dataclasses import dataclass
from learned_routes.offer import compact,BUDGET
from learned_routes.vocabulary import LABELS
from .rank import rank

INSTRUCTION=('Menusegmenten [eerste,tussen,optioneel derde]: kies passende code én eerste knop. '
             'Kort-code: alleen eerste plus tussen. Combinatie alleen als beide passen. '
             'Geen bewijs of eindbeslissing; bij afwijking of zichtbaar antwoord stop.')


@dataclass(frozen=True)
class Choice:
    paths: tuple
    steps: int


@dataclass(frozen=True,repr=False)
class Offer:
    entries: tuple

    @classmethod
    def build(cls,entries,target=None):
        selected=[]
        for entry in rank(entries,target):
            tentative=cls(tuple(selected+[(f's{len(selected)+1}',entry.segment)]))
            if len(tentative.summary())<=BUDGET:selected.append(tentative.entries[-1])
            if len(selected)==2:break
        return cls(tuple(selected))

    def mapping(self):
        return {code:[LABELS[a] for a in path.actions] for code,path in self.entries}

    def summary(self):return compact(self.mapping())

    def combination(self):
        if len(self.entries)!=2:return ''
        (a,p),(b,q)=self.entries
        if (p.source==q.source and p.actions[0] is q.actions[0]
                and p.actions[-1] is q.actions[-1] and p.length==q.length
                and p.shapes[1]!=q.shapes[1]):return a+'+'+b
        return ''

    def choices(self):
        out={'':None}
        for code,path in self.entries:
            out[code]=Choice((path,),path.length)
            if path.length==3:out[code+'kort']=Choice((path,),2)
        combo=self.combination()
        if combo:out[combo]=Choice(tuple(p for _,p in self.entries),self.entries[0][1].length)
        return out

    def schema(self):return {'type':'string','enum':list(self.choices())}

    def payload(self):
        if not self.entries:return {}
        payload={'menusegmenten':self.mapping(),'segment_instructie':INSTRUCTION}
        if self.combination():payload['segment_combinatie']=self.combination()
        return payload

    def wire_bytes(self):return len(compact(self.payload()))+len(compact({'segment':self.schema()})) if self.entries else 0

    def select(self,code,action):
        choice=self.choices().get(code) if type(code) is str else None
        if choice and all(action is p.actions[0] for p in choice.paths):return choice
        return None
