from dataclasses import replace
from learned_routes.scope import Scope
from learned_routes.observation import Screen
from learned_routes.vocabulary import Nav
from learned_routes.route import Route
from learned_routes.journal import Executed, Outcome
from learned_routes.session import Session

SCOPE = Scope(1, 1, 1)
NOW = 1000000
A, B, C, M = Nav.MENU, Nav.LIBRARY, Nav.COLLECTIONS, Nav.HELP


def frames(scope=SCOPE, branch=B, destination=C):
    generation=object()
    return (Screen(scope, 3, 1, (A, M),generation), Screen(scope, 3, 2, (branch, M),generation),
            Screen(scope, 3, 3, (destination, M),generation), Screen(scope, 3, 4, (),generation,evidence=True))


def route(branch=B, destination=C):
    a,b,c,_=frames(branch=branch,destination=destination)
    return Route(a.shape,A,b.shape,branch,c.shape,destination,M)


def train(store, screens=None, now=NOW, success=True):
    screens = screens or frames()
    run = Session(store, screens[0], now)
    for i, current in enumerate(screens[:-1]):
        run.executed(Executed(current.tick, current.controls[0], True,current.generation))
        run.observed(screens[i+1])
    return run.finish(Outcome(run.token, screens[-1].tick, success, (1, 2, 3)), now)


def armed(store):
    screens=frames()
    run=Session(store,screens[0],NOW+1)
    assert run.hints().entries
    assert run.choose('pad1',A)
    assert run.executed(Executed(1,A,True,screens[0].generation))
    assert run.observed(screens[1])
    return run,screens
