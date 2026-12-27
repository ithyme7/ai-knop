"""Actual local CPU timings; NOT Android end-to-end or model latency."""
from statistics import median
from time import perf_counter_ns
from learned_routes.scope import Scope
from learned_routes.observation import Screen
from learned_routes.vocabulary import Nav, mask
from .replay import Cache, Intent, Step, Witness
from .continuation import SuffixCache


def measure(size=64, loops=100, trials=7):
    old,new=Cache(),SuffixCache()
    samples=[]
    for n in range(1,size+1):
        scope=Scope(n,1,1)
        intent=Intent(scope,Nav.LIBRARY)
        frame=Screen(scope,1,1,(Nav.MENU,Nav.HELP),object())
        w=Witness(intent,(Step(frame.shape,Nav.MENU,Nav.HELP),
                  Step(mask((Nav.LIBRARY,Nav.HELP)),Nav.LIBRARY,Nav.HELP)))
        assert old.save(w,old.epoch) and new.save(w,new.epoch)
        samples.append((intent,frame))
        assert old.lookup(intent,frame)==new.lookup(intent,frame)
    def run(cache):
        start=perf_counter_ns()
        for _ in range(loops):
            for intent,frame in samples:
                result=cache.lookup(intent,frame)
                if not result:raise AssertionError('missing lookup')
        return (perf_counter_ns()-start)/(loops*size)
    run(old);run(new)
    old_ns=[];new_ns=[]
    for index in range(trials):
        # Alternate order to avoid a simple warm-up/order advantage.
        if index%2:
            new_ns.append(run(new));old_ns.append(run(old))
        else:
            old_ns.append(run(old));new_ns.append(run(new))
    baseline,candidate=median(old_ns),median(new_ns)
    return baseline,candidate,baseline/candidate


if __name__=='__main__':
    for count in (1,16,64):
        old,new,ratio=measure(count)
        print(f'{count} witnesses: median ns/lookup {old:.0f} -> {new:.0f}; {ratio:.2f}x')
    print('Local CPU lookup only; no model, Android or end-to-end timing.')
