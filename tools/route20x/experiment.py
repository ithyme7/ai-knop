"""Offline comparison: planner calls, not measured model or phone time."""
from dataclasses import dataclass, replace
from adaptive_routes.planner import Planner
from adaptive_routes.session import AdaptiveSession
from adaptive_routes.storage import SegmentStore
from adaptive_routes.experiment import play, NOW
from adaptive_routes.scenarios import training, held_out
from adaptive_routes.world import World
from learned_routes.journal import Executed
from learned_routes.vocabulary import BY_LABEL
from .replay import Cache, Intent, Recorder, Replay

@dataclass
class Result:
    success: bool
    calls: int
    local_taps: int
    verified_locally: bool
    wrong: int
    wrong_scope: int
    after_stop: int


def run(case, cache=None, train=False, adaptive_store=None):
    world = World(case)
    planner = Planner()
    initial_view = world.view()
    # Explicit named read-only user intent only. No raw text matching.
    intent = Intent(world.screen.scope, BY_LABEL[initial_view.goal]) if initial_view.intent == 'named' else None
    recorder = Recorder(intent, world.screen) if train and intent else None
    epoch = cache.epoch if cache else None
    replay = Replay(cache, intent, world.screen, lambda: world.stopped) if cache and intent and not train else None
    adaptive = None
    calls = local_taps = 0
    answer = None
    verified_locally = False
    token = recorder.token if recorder else object()
    for _ in range(24):
        screen = world.screen
        view = world.view()
        if replay and not replay.closed:
            before = len(world.executed)
            state = replay.advance(screen, world.tap, lambda:world.screen)
            local_taps += len(world.executed) - before
            if state == 'local':
                continue
            if state == 'verify':
                # ONLY this simulator's independent judge can certify the
                # structured read result; route memory cannot certify it.
                current = world.view()
                if current.visible_result is not None and world.judge(token, current.visible_result).success:
                    answer = current.visible_result
                    verified_locally = True
                    break
            # A tap can have changed the screen before fallback.
            screen, view = world.screen, world.view()
        if world.stopped:
            break
        if adaptive_store is not None and adaptive is None:
            adaptive = AdaptiveSession(adaptive_store, screen, NOW)
        if adaptive is not None and adaptive.chain is not None and adaptive.chain.stage > 0:
            if adaptive.local(screen, world.tap):
                local_taps += 1
                adaptive.observed(world.screen)
                continue
        calls += 1
        ticket = adaptive.hints(BY_LABEL.get(view.goal) if view.intent == 'named' else None) if adaptive else None
        decision = planner.decide(view, ticket.offer.payload() if ticket else {})
        if decision.answer is not None:
            answer = decision.answer
            break
        action = BY_LABEL.get(decision.label)
        if action is None or screen.controls.count(action) != 1:
            break
        markers = [a for a in screen.controls if a != action and a.name in ('HELP','INFO','INFORMATION')]
        if ticket:
            adaptive.choose(ticket, decision.code, action)
        if not world.tap(screen.controls.index(action)+1):
            break
        if adaptive:
            adaptive.executed(Executed.on(screen, action, True))
            adaptive.observed(world.screen)
        if recorder and markers:
            recorder.observe(Executed.on(screen, action, True), world.screen, min(markers))
        elif recorder:
            recorder.closed = True
    proof = world.judge(token, answer)
    if adaptive:
        adaptive.stop()
    if recorder:
        cache.save(recorder.finish(proof), epoch)
    return Result(proof.success, calls, local_taps, verified_locally,
                  world.wrong, world.wrong_scope, world.after_stop)


def paired(cases, cache, adaptive_store=None):
    baseline, candidate = [], []
    for case in cases:
        baseline.append(run(case,adaptive_store=adaptive_store))
        candidate.append(run(case,cache,adaptive_store=adaptive_store))
    return baseline,candidate


def summarize(label, baseline, candidate):
    assert len(baseline) == len(candidate)
    regressions = sum(a.success and not b.success for a,b in zip(baseline,candidate))
    unexpected = sum(not a.success and b.success for a,b in zip(baseline,candidate))
    before = sum(r.calls for r in baseline)
    after = sum(r.calls for r in candidate)
    print(f"{label}: {len(candidate)} tasks, success {sum(r.success for r in baseline)} -> {sum(r.success for r in candidate)}, "
          f"simulated planner calls {before} -> {after}, local verified {sum(r.verified_locally for r in candidate)}, "
          f"regressions {regressions}, changed outcomes {unexpected}")
    assert regressions == unexpected == 0
    assert all((b.wrong,b.wrong_scope,b.after_stop)==(a.wrong,a.wrong_scope,a.after_stop) for a,b in zip(baseline,candidate))


def main():
    cache = Cache()
    exercises = tuple(replace(c,intent='named') for c in training())
    trained = [run(c,cache,train=True) for c in exercises]
    print(f"Training: {sum(r.success for r in trained)}/{len(trained)} success, {len(cache.entries)} entries, {sum(r.calls for r in trained)} planner calls")
    store = SegmentStore()
    for exercise in training():
        play(exercise, store, arm='adaptive', learn=True)
    original = held_out()
    summarize('Original held-out intent mix', *paired(original,cache,store))
    explicit = tuple(replace(c,intent='named') for c in original)
    summarize('Explicit-intent variant (all tasks paired)', *paired(explicit,cache,store))
    warm = tuple(c for c in explicit if c.mode in ('known','alternative','permuted','branch_pressure'))
    summarize('Warm structural subset', *paired(warm,cache,store))
    store.close()
    print("SIMULATION ONLY: no real model latency, model calls, or physical Android interaction measured.")


if __name__ == '__main__':
    main()
