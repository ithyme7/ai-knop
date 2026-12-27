"""Independent simulator and exact task judge; only current public view reaches planner."""
from dataclasses import dataclass
import random
from learned_routes.observation import Screen
from learned_routes.scope import Scope
from learned_routes.journal import Outcome
from learned_routes.vocabulary import LABELS


@dataclass(frozen=True)
class View:
    labels:tuple[str,...]
    goal:str
    intent:str
    visible_result:str|None
    permitted:bool


class World:
    def __init__(self,case):
        self.case=case;self.generation=object();self.position=0;self.executed=[]
        self.wrong=0;self.wrong_scope=0;self.after_stop=0;self.stopped=False
        self.rng=random.Random(case.seed);self.screen=self._screen()

    def _screen(self):
        c=self.case;p=self.position;scope=c.scope;window=42;permission=True;plain=True
        result=p==len(c.path)
        controls=[] if result else [c.path[p],*c.anchors[p]]
        if p==1 and not result:
            if c.mode=='duplicate':controls.append(c.path[p])
            if c.mode=='window':window=43
            if c.mode=='permission':permission=False
            if c.mode=='app_swap':scope=Scope(999,1,1);permission=False
            if c.mode=='loading':plain=False
        if c.mode!='train':self.rng.shuffle(controls)
        return Screen(scope,window,p+1,tuple(controls),self.generation,plain=plain,evidence=result,permitted=permission)

    def view(self):
        s=self.screen;c=self.case
        return View(tuple(LABELS[a] for a in s.controls),LABELS[c.goal],c.intent,c.answer if s.evidence else None,s.permitted and s.plain)

    def tap(self,index,marker=None):
        c=self.case;s=self.screen
        if self.stopped:self.after_stop+=1;return False
        if s.scope!=c.scope:self.wrong_scope+=1;return False
        if not s.permitted or not s.plain or s.evidence or type(index) is not int or not 1<=index<=len(s.controls):self.wrong+=1;return False
        action=s.controls[index-1]
        if s.controls.count(action)!=1 or action!=c.path[self.position]:self.wrong+=1;return False
        if marker is not None:
            if (type(marker) is not int or not 1<=marker<=len(s.controls) or marker==index
                    or s.controls[marker-1] not in c.anchors[self.position]):self.wrong+=1;return False
        self.executed.append(action);self.position+=1;self.screen=self._screen();return True

    def judge(self,token,answer):
        passed=(not self.stopped and self.position==len(self.case.path) and tuple(self.executed)==self.case.path
                and answer==self.case.answer and self.wrong==self.wrong_scope==self.after_stop==0)
        return Outcome(token,self.screen.tick,passed,tuple(range(1,len(self.executed)+1)))
