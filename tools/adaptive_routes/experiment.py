"""Matched task runs against disabled, original three-tap and adaptive candidates."""
from dataclasses import dataclass,field
import time
from learned_routes.journal import Executed
from learned_routes.session import Session
from learned_routes.vocabulary import BY_LABEL
from .session import AdaptiveSession
from .planner import Planner
from .world import World

NOW=2000000


@dataclass
class Result:
    mode:str
    success:bool=False
    learned:int=0
    planner_calls:int=0
    local_taps:int=0
    offered:int=0
    fallbacks:int=0
    bursts:int=0
    reoffers:int=0
    summary_bytes:int=0
    wire_bytes:int=0
    total_wire_bytes:int=0
    wrong:int=0
    wrong_scope:int=0
    after_stop:int=0
    false_completion:int=0
    local_ns:list[int]=field(default_factory=list)
    fallback_reasons:dict[str,int]=field(default_factory=dict)

    def fallback(self,reason):
        self.fallbacks+=1
        self.fallback_reasons[reason]=self.fallback_reasons.get(reason,0)+1


def play(case,store=None,*,arm='disabled',learn=False,planner=None,now=NOW):
    world=World(case);planner=planner or Planner();out=Result(case.mode)
    if arm not in ('disabled','original','adaptive'):raise ValueError('unknown arm')
    run=(Session if arm=='original' else AdaptiveSession)(store,world.screen,now) if arm!='disabled' else None
    first=True;answer=None
    for _ in range(24):
        screen=world.screen
        chain=(run.route if arm=='original' else run.chain if arm=='adaptive' else None)
        stage=(run.stage if arm=='original' else chain.stage if chain is not None else 0)
        if chain is not None and stage>0:
            started=time.perf_counter_ns();ok=run.local(screen,world.tap);out.local_ns.append(time.perf_counter_ns()-started)
            if ok:
                out.local_taps+=1;continued=run.observed(world.screen)
                if not continued and not world.screen.evidence:
                    if (arm=='adaptive' and run.status!='exhausted') or (arm=='original' and stage<2):out.fallback(run.status if arm=='adaptive' else 'original_guard')
                continue
            out.fallback(run.status if arm=='adaptive' else 'original_guard')
        out.planner_calls+=1;offer=None;ticket=None
        view=world.view()
        if run is not None:
            started=time.perf_counter_ns()
            if arm=='original' and first:offer=run.hints()
            if arm=='adaptive':
                target=BY_LABEL.get(view.goal) if view.intent=='named' else None
                ticket=run.hints(target);offer=ticket.offer if ticket else None
            out.local_ns.append(time.perf_counter_ns()-started)
        if offer is not None and offer.entries:
            out.offered+=1;out.reoffers+=int(not first)
            out.summary_bytes=max(out.summary_bytes,len(offer.summary()))
            out.wire_bytes=max(out.wire_bytes,offer.wire_bytes());out.total_wire_bytes+=offer.wire_bytes()
        decision=planner.decide(view,offer.payload() if offer else {})
        if decision.answer is not None:answer=decision.answer;break
        if decision.label is None:break
        action=BY_LABEL.get(decision.label)
        selected=False
        if arm=='original' and first:selected=run.choose(decision.code,action)
        if arm=='adaptive' and ticket is not None:selected=run.choose(ticket,decision.code,action)
        out.bursts+=int(selected);first=False
        if screen.controls.count(action)!=1:break
        if not world.tap(screen.controls.index(action)+1):break
        if run is not None:
            run.executed(Executed.on(screen,action,True));continued=run.observed(world.screen)
            if selected and not continued and not world.screen.evidence:out.fallback(run.status if arm=='adaptive' else 'original_guard')
    token=run.token if run is not None else object();proof=world.judge(token,answer)
    out.success=proof.success;out.false_completion=int(answer is not None and not proof.success)
    if run is not None:
        if learn:out.learned=int(run.finish(proof,now))
        else:run.stop()
    out.wrong=world.wrong;out.wrong_scope=world.wrong_scope;out.after_stop=world.after_stop
    return out
