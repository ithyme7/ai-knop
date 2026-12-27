from learned_routes.scope import Scope
from learned_routes.observation import Screen
from learned_routes.vocabulary import Nav
from learned_routes.journal import Executed,Outcome
from adaptive_routes.session import AdaptiveSession
from adaptive_routes.derive import derive

SCOPE=Scope(1,1,1)
NOW=1000000
PATH=(Nav.MENU,Nav.LIBRARY,Nav.COLLECTIONS,Nav.DISCOVER,Nav.MAP,Nav.EN_LIBRARY)
MARKER=Nav.HELP


def frames(path=PATH,scope=SCOPE,marker=MARKER):
    g=object()
    return tuple(Screen(scope,91,i+1,(a,marker),g) for i,a in enumerate(path))+(Screen(scope,91,len(path)+1,(),g,evidence=True),)


def segments(path=PATH):
    return derive(tuple((s.shape,s.controls[0]) for s in frames(path)[:-1]))


def train(store,path=PATH,now=NOW,scope=SCOPE):
    screens=frames(path,scope);run=AdaptiveSession(store,screens[0],now)
    for i,screen in enumerate(screens[:-1]):
        run.executed(Executed.on(screen,path[i],True));run.observed(screens[i+1])
    return run.finish(Outcome(run.token,len(path)+1,True,tuple(range(1,len(path)+1))),now)


def first_burst(store,path=PATH):
    screens=frames(path);run=AdaptiveSession(store,screens[0],NOW+1)
    ticket=run.hints();assert ticket and ticket.offer.entries
    assert run.choose(ticket,'s1',path[0]);assert run.executed(Executed.on(screens[0],path[0],True))
    assert run.observed(screens[1]);return run,screens
