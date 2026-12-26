"""Run independent worlds against one policy, with or without learned routes."""
from dataclasses import dataclass, field
import time
from .journal import Executed
from .planner import Planner
from .session import Session
from .vocabulary import BY_LABEL
from .world import World

NOW=2000000


@dataclass
class Result:
    mode: str
    success: bool = False
    learned: bool = False
    planner_calls: int = 0
    local_taps: int = 0
    fallbacks: int = 0
    offered: int = 0
    summary_bytes: int = 0
    wire_bytes: int = 0
    wrong: int = 0
    wrong_scope: int = 0
    after_stop: int = 0
    false_completion: int = 0
    local_ns: list[int] = field(default_factory=list)


def play(case,store,*,enabled,learn=False,planner=None,now=NOW):
    world=World(case);planner=planner or Planner();out=Result(case.mode)
    run=Session(store,world.screen,now,enabled=enabled)
    started=time.perf_counter_ns();offer=run.hints();out.local_ns.append(time.perf_counter_ns()-started)
    out.offered=int(bool(offer.entries));out.summary_bytes=len(offer.summary()) if offer.entries else 0
    out.wire_bytes=offer.wire_bytes()
    answer=None;first=True
    for _ in range(8):
        screen=world.screen
        if run.route is not None and run.stage in (1,2):
            start=time.perf_counter_ns()
            accepted=run.local(screen,world.tap)
            out.local_ns.append(time.perf_counter_ns()-start)
            if accepted:
                out.local_taps+=1
                old_route=run.route;run.observed(world.screen)
                if old_route is not None and run.route is None and not world.screen.evidence:out.fallbacks+=1
                continue
            out.fallbacks+=1
        out.planner_calls+=1
        decision=planner.decide(world.view(),offer.payload() if first else {})
        if decision.answer is not None:
            answer=decision.answer;break
        if decision.label is None:break
        action=BY_LABEL.get(decision.label)
        if first:run.choose(decision.code,action)
        first=False
        # The baseline also requires a unique current-frame label.
        if screen.controls.count(action)!=1:break
        if not world.tap(screen.controls.index(action)+1):break
        run.executed(Executed(screen.tick,action,True,screen.generation))
        old_route=run.route;run.observed(world.screen)
        if old_route is not None and run.route is None and not world.screen.evidence:out.fallbacks+=1
    proof=world.judge(run.token,answer)
    out.success=proof.success;out.false_completion=int(answer is not None and not proof.success)
    if learn:out.learned=run.finish(proof,now)
    else:run.stop()
    out.wrong=world.wrong;out.wrong_scope=world.wrong_scope;out.after_stop=world.after_stop
    return out
