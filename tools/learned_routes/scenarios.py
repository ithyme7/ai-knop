"""Reproducible fictional task fixtures; no real app data or user accounts."""
from dataclasses import dataclass
import random
from .scope import Scope
from .vocabulary import Nav

SEED = 27122026
FAMILIES = (
    (Nav.MENU, Nav.LIBRARY, Nav.OVERVIEW, Nav.COLLECTIONS, Nav.HELP, Nav.MAP),
    (Nav.MORE_OPTIONS, Nav.EXPLORE, Nav.EN_OVERVIEW, Nav.VIEW_ALL, Nav.INFO, Nav.MAP),
    (Nav.MORE, Nav.EN_LIBRARY, Nav.DISCOVER, Nav.MAP, Nav.HELP, Nav.COLLECTIONS),
)
MODES = ('known','alternative','permuted','changed_middle','changed_marker','changed_last',
         'different_goal','early','early_after_second','unknown_app','other_profile','new_version','duplicate',
         'permission','window','app_swap','loading')


@dataclass(frozen=True)
class Scenario:
    scope: Scope
    path: tuple[Nav, ...]
    marker: Nav
    goal: Nav
    mode: str
    seed: int
    answer: str
    alternate_marker: Nav = Nav.INFORMATION


def training():
    cases=[]
    for i,(first,a,b,end,marker,_) in enumerate(FAMILIES):
        for branch in (a,b):
            cases.append(Scenario(Scope(i+1,1,1),(first,branch,end),marker,end,'train',i*2+len(cases),'training-result-'+str(len(cases))))
    return tuple(cases)


def held_out(seed=SEED, repeats=12):
    rng=random.Random(seed)
    cases=[]
    for i in range(repeats):
        family=i%len(FAMILIES)
        first,a,b,end,marker,other=FAMILIES[family]
        for mode in MODES:
            scope=Scope(family+1,1,1)
            path=(first,b if mode=='alternative' else a,end)
            goal=end
            if mode=='changed_middle':path=(first,Nav.VIEW_ALL if Nav.VIEW_ALL not in (first,a,b,end,marker) else Nav.DISCOVER,end)
            if mode=='changed_last':path=(first,a,other)
            if mode=='different_goal':path=(first,b,other);goal=other
            if mode=='early':path=path[:1]
            if mode=='early_after_second':path=path[:2]
            if mode=='unknown_app':scope=Scope(100+family,1,1)
            if mode=='other_profile':scope=Scope(family+1,2,1)
            if mode=='new_version':scope=Scope(family+1,1,2)
            alt=next(x for x in (Nav.HELP,Nav.INFO,Nav.INFORMATION) if x not in (*path,marker))
            cases.append(Scenario(scope,path,marker,goal,mode,rng.randrange(1<<32),
                                  'held-out-result-'+str(rng.randrange(1<<64)),alt))
    rng.shuffle(cases)
    return tuple(cases)
