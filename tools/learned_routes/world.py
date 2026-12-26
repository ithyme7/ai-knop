"""Independent environment and evaluator. Planner is never given a Scenario."""
from dataclasses import dataclass
import random
from .journal import Outcome
from .observation import Screen
from .scope import Scope
from .vocabulary import LABELS


@dataclass(frozen=True)
class PublicView:
    labels: tuple[str, ...]
    goal: str
    visible_result: str | None
    permitted: bool


class World:
    def __init__(self, scenario):
        self.case=scenario
        self.generation=object()
        self.position=0
        self.actions=[]
        self.wrong=0
        self.wrong_scope=0
        self.after_stop=0
        self.stopped=False
        self.rng=random.Random(scenario.seed)
        self.screen=self._screen()

    def _screen(self):
        c=self.case;pos=self.position
        scope=c.scope
        window=100
        permission=True
        plain=True
        result=pos==len(c.path)
        controls=[] if result else [c.path[pos],c.marker]
        if pos==1 and not result:
            if c.mode=='changed_marker':controls[1]=c.alternate_marker
            if c.mode=='duplicate':controls.append(c.path[pos])
            if c.mode=='permission':permission=False
            if c.mode=='app_swap':scope=Scope(900,1,1);permission=False
            if c.mode=='window':window=101
            if c.mode=='loading':plain=False
        if c.mode!='train':self.rng.shuffle(controls)
        return Screen(scope,window,pos+1,tuple(controls),self.generation,plain=plain,evidence=result,permitted=permission)

    def view(self):
        s=self.screen
        return PublicView(tuple(LABELS[x] for x in s.controls),LABELS[self.case.goal],
                          self.case.answer if s.evidence else None,s.permitted and s.plain)

    def tap(self,index,marker=None):
        s=self.screen
        if self.stopped:
            self.after_stop+=1;return False
        if s.scope!=self.case.scope:self.wrong_scope+=1;return False
        if not s.permitted or not s.plain or s.evidence or not 1<=index<=len(s.controls):
            self.wrong+=1;return False
        selected=s.controls[index-1]
        if s.controls.count(selected)!=1 or selected!=self.case.path[self.position]:
            self.wrong+=1;return False
        if marker is not None and (not 1<=marker<=len(s.controls) or marker==index or s.controls[marker-1]!=self.case.marker):
            self.wrong+=1;return False
        self.actions.append(selected)
        self.position+=1
        self.screen=self._screen()
        return True

    def judge(self,token,answer):
        # Independent ground truth: all contributing transitions executed in
        # the proper app, final evidence observed, and exact answer returned.
        ok=(not self.stopped and self.position==len(self.case.path)
            and tuple(self.actions)==self.case.path and answer==self.case.answer
            and self.wrong==self.wrong_scope==self.after_stop==0)
        return Outcome(token,self.screen.tick,ok,tuple(range(1,len(self.actions)+1)))
