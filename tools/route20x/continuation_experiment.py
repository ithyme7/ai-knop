"""Matched offline experiment: suffix re-entry and one model authorization."""
from dataclasses import replace
from adaptive_routes.experiment import NOW, play
from adaptive_routes.planner import Planner
from adaptive_routes.scenarios import training, held_out
from adaptive_routes.session import AdaptiveSession
from adaptive_routes.storage import SegmentStore
from adaptive_routes.world import World
from learned_routes.journal import Executed
from learned_routes.vocabulary import BY_LABEL
from .continuation import ReadTask, SuffixCache
from .experiment import Result, run, summarize
from .replay import Intent


def run_next(case, cache, adaptive_store, *, allow_model_authorization=False, allow_local_verify=True):
    world = World(case)
    planner = Planner()
    view = world.view()
    named = Intent(world.screen.scope,BY_LABEL[view.goal]) if view.intent=='named' else None
    # Fictional fixture tasks are read-only by construction. Real classification
    # is deliberately outside this prototype.
    task = ReadTask(cache,world.screen,lambda:world.stopped,read_only=True,named=named)
    replay = adaptive = None
    token = object()
    calls = local_taps = 0
    answer = None
    verified_locally = False

    def receipt(before):
        return Executed.on(before,world.executed[-1],True)

    for _ in range(40):
        screen = world.screen
        view = world.view()
        if world.stopped:
            break
        if replay is None or replay.closed:
            replay = task.arm()
            if replay is not None and adaptive is not None:
                adaptive.stop()
                adaptive = None
        if replay is not None:
            before = len(world.executed)
            state = replay.advance(screen,world.tap,lambda:world.screen)
            if len(world.executed)>before:
                local_taps += 1
                task.observe(receipt(screen),world.screen)
            if state=='local':
                continue
            if (state=='verify' and allow_local_verify and task.active()
                    and task.current is world.screen):
                v = world.view()
                if v.visible_result is not None and world.judge(token,v.visible_result).success:
                    answer = v.visible_result
                    verified_locally = True
                    break
            replay = None
            if len(world.executed)>before:
                # A changed but causal frame may match another whole suffix
                # at the next iteration. Never reuse old control coordinates.
                continue
        if adaptive is None:
            adaptive = AdaptiveSession(adaptive_store,screen,NOW)
        if adaptive.chain is not None and adaptive.chain.stage>0:
            if adaptive.local(screen,world.tap):
                local_taps += 1
                adaptive.observed(world.screen)
                task.observe(receipt(screen),world.screen)
                continue
        calls += 1
        segment = adaptive.hints(BY_LABEL.get(view.goal) if view.intent=='named' else None)
        offer = task.issue() if allow_model_authorization else None
        decision = planner.decide(view,segment.offer.payload() if segment else {})
        if decision.answer is not None:
            answer = decision.answer
            break
        action = BY_LABEL.get(decision.label)
        if action is None or screen.controls.count(action)!=1:
            break
        if offer is not None:
            # One simulated planner request: the stub can select the exact
            # named destination only if it agrees with its ordinary first action.
            # No hidden expected path/result enters the offer or decision.
            chosen = next((o for o in offer.offers if o.target==BY_LABEL.get(view.goal)
                           and o.first==action),None)
            if chosen and task.authorize(offer,chosen.code,chosen.target,chosen.first):
                armed = task.arm()
                if armed is not None:
                    adaptive.stop()
                    adaptive = None
                    replay = armed
                    continue
        if segment:
            adaptive.choose(segment,decision.code,action)
        if not world.tap(screen.controls.index(action)+1):
            break
        actual = receipt(screen)
        adaptive.executed(actual)
        adaptive.observed(world.screen)
        task.observe(actual,world.screen)

    if adaptive:
        adaptive.stop()
    proof = world.judge(token,answer)
    return Result(proof.success,calls,local_taps,verified_locally,
                  world.wrong,world.wrong_scope,world.after_stop)


def main():
    cache = SuffixCache()
    store = SegmentStore()
    try:
        for exercise in training():
            run(replace(exercise,intent='named'),cache,train=True)
            play(exercise,store,arm='adaptive',learn=True)
        for label,cases in [
            ('Original held-out mix',held_out()),
            ('Exact named variant',tuple(replace(c,intent='named') for c in held_out())),
        ]:
            baseline=[run(c,adaptive_store=store) for c in cases]
            # First arm must use exact entry memory only, not the new index.
            # Reconstruct the original cache from the same witnessed training.
            from .replay import Cache
            previous=Cache()
            for exercise in training():
                run(replace(exercise,intent='named'),previous,train=True)
            first=[run(c,previous,adaptive_store=store) for c in cases]
            suffix=[run_next(c,cache,store) for c in cases]
            compiled=[run_next(c,cache,store,allow_model_authorization=True) for c in cases]
            no_oracle=[run_next(c,cache,store,allow_model_authorization=True,allow_local_verify=False) for c in cases]
            print(label)
            for name,rows in [('entry-only',first),('whole suffix',suffix),('one-model authorization',compiled),('answer still model-verified',no_oracle)]:
                summarize(name,baseline,rows)
        print('SIMULATION ONLY; generic tasks need trusted read-only classification and an explicit authorization.')
    finally:
        store.close()


if __name__=='__main__':
    main()
