"""Independent multi-length fictional tasks, not app data or hidden planner input."""
from dataclasses import dataclass
import random
from learned_routes.scope import Scope
from learned_routes.vocabulary import Nav

SEED=27122027
ANCHORS=(Nav.HELP,Nav.INFO,Nav.INFORMATION)
FAMILIES=(
    ((Nav.MENU,Nav.LIBRARY,Nav.COLLECTIONS,Nav.DISCOVER,Nav.MAP,Nav.EN_LIBRARY),Nav.OVERVIEW,Nav.HELP),
    ((Nav.MORE_OPTIONS,Nav.EXPLORE,Nav.VIEW_ALL,Nav.EN_OVERVIEW,Nav.MAP),Nav.DISCOVER,Nav.INFO),
    ((Nav.MORE,Nav.EN_LIBRARY,Nav.COLLECTIONS),Nav.EXPLORE,Nav.HELP),
    ((Nav.MENU,Nav.MAP),Nav.COLLECTIONS,Nav.INFO),
)
BRANCH_PATHS=((Nav.MENU,Nav.OVERVIEW,Nav.MAP),(Nav.MENU,Nav.LIBRARY,Nav.COLLECTIONS),
              (Nav.MENU,Nav.DISCOVER,Nav.VIEW_ALL),(Nav.MENU,Nav.EN_LIBRARY,Nav.EXPLORE))
MODES=('known','alternative','permuted','short_prefix','changed_start','changed_middle','changed_marker',
       'changed_tail','join_suffix','early','early_after_two','longer','different_goal','unknown_app',
       'other_profile','new_version','window','permission','duplicate','app_swap','loading','direct')


@dataclass(frozen=True,repr=False)
class Scenario:
    scope:Scope
    path:tuple[Nav,...]
    anchors:tuple[tuple[Nav,...],...]
    goal:Nav
    intent:str
    seed:int
    mode:str
    answer:str


def anchors_for(path,family,default):
    if family!=1:return tuple((default,) for _ in path)
    # Adjacent overlaps exist, but no single marker spans the entire route.
    pattern=((Nav.HELP,),(Nav.HELP,Nav.INFO),(Nav.INFO,), (Nav.INFO,Nav.INFORMATION),(Nav.INFORMATION,))
    return tuple(pattern[i%len(pattern)] for i in range(len(path)))


def training():
    out=[]
    for i,(base,alt,marker) in enumerate(FAMILIES):
        paths=[base,(base[0],alt,*base[2:])]
        if len(base)>3:paths.append(base[:3])
        for path in paths:
            out.append(Scenario(Scope(i+1,1,1),path,anchors_for(path,i,marker),path[-1],'browse',i+len(out),'train','exercise-'+str(len(out))))
    # Four independently witnessed routes share one exact start shape.
    # Two offers cannot represent all four without relevance-aware ranking.
    for i,path in enumerate(BRANCH_PATHS):
        out.append(Scenario(Scope(50,1,1),path,tuple((Nav.HELP,) for _ in path),path[-1],'named',100+i,'train','branch-exercise-'+str(i)))
    return tuple(out)


def held_out(seed=SEED,repeats=16):
    rng=random.Random(seed);out=[]
    for i in range(repeats):
        family=i%len(FAMILIES);base,alt,marker=FAMILIES[family]
        for mode in MODES:
            path=base;scope=Scope(family+1,1,1);intent='browse'
            unused=next(a for a in Nav if a not in (*base,alt,*ANCHORS))
            if mode=='alternative':path=(base[0],alt,*base[2:])
            if mode=='short_prefix':path=base[:2];intent='named'
            if mode=='changed_middle':path=(base[0],unused,*base[2:])
            if mode=='changed_tail':path=(*base[:-1],unused)
            if mode=='join_suffix':path=(unused,*base[1:])
            if mode=='early':path=base[:1]
            if mode=='early_after_two':path=base[:2]
            if mode=='longer':path=(*base,unused)
            if mode=='different_goal':path=(base[0],unused);intent='named'
            if mode=='unknown_app':scope=Scope(family+101,1,1)
            if mode=='other_profile':scope=Scope(family+1,2,1)
            if mode=='new_version':scope=Scope(family+1,1,2)
            if mode=='direct':path=(base[0],);intent='named'
            anchors=list(anchors_for(path,family,marker))
            if mode=='changed_start':anchors[0]=tuple(dict.fromkeys((*anchors[0],next(a for a in ANCHORS if a not in anchors[0]))))
            if mode=='changed_marker' and len(path)>1:anchors[1]=(next(a for a in ANCHORS if a not in anchors[1]),)
            out.append(Scenario(scope,tuple(path),tuple(anchors),path[-1],intent,rng.randrange(1<<32),mode,'held-out-'+str(rng.randrange(1<<64))))
    for i in range(repeats):
        path=BRANCH_PATHS[i%len(BRANCH_PATHS)]
        out.append(Scenario(Scope(50,1,1),path,tuple((Nav.HELP,) for _ in path),path[-1],'named',
                            rng.randrange(1<<32),'branch_pressure','held-out-'+str(rng.randrange(1<<64))))
    rng.shuffle(out)
    return tuple(out)
