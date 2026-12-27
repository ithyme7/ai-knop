"""Pinned-source wiring invariants, not runtime or physical STOP tests."""
from pathlib import Path
import sys
import unittest


def ordered(source, *markers):
    pos = 0
    for marker in markers:
        at = source.find(marker, pos)
        if at < 0:
            raise AssertionError(f'missing/out-of-order: {marker}')
        pos = at + len(marker)


def verify(sources):
    agent = sources['LiveAgent.java']
    live = sources['Live.java']
    controls = sources['Controls.java']
    menu = sources['MenuStore.java']
    main = sources['Main.java']
    # The stock service still constructs a no-proof runner. No model JSON
    # supplies the independent in-process candidate flag.
    ordered(controls, 'final LiveAgent live=new LiveAgent(this);')
    ordered(agent, 'LiveAgent(Controls service){this(service,null);}',
            'experiment=verifiedScope==null?null:new RouteKernelBridge();')
    ordered(live, 'boolean routeCandidate;')
    if 'routeCandidate' in sources['ModelLink.java']:
        raise AssertionError('candidate must never be supplied by Termux')
    # Fresh two-scan source, normal guards, normal reservation, exclusively
    # checked physical dispatch. An uncertain effect is not ordinary fallback.
    execute = agent[agent.index('private void executeChecked('):agent.index('private static final int[] WRITE_BACKOFF')]
    ordered(execute, 'if(!sameWindow(before))', 'inspect(true,validateAgain',
            'before.sameLookaheadMenu(after,d)', 'd.routeCandidate&&',
            '!after.fresh(h)', '!checked.allowed(', '!c.clearTarget(h.box,false)',
            '!c.stopReady()||c.mode!=LIVE||!ModelLink.live()', 'run.reserve(',
            'if(d.routeCandidate){', 'experimentProposal.decision!=d',
            'experiment.dispatch(proposal,after,actual->', 'if(actual!=h||!experimentPermitted())',
            'attempted[0]=true;', 'actual.control.performAction(actual.action)',
            'if(attempted[0])', 'finish("Ik kan de navigatiestap niet bevestigen.',
            'run.failedNavigation();retry();return;', '}else switch(h.option.type)',
            'if(!success)', 'recordExperiment(after,h,resolved,d,granted);')
    # Learning and independent completion depend on an actually accepted
    # destination receipt plus a separate goal program; no model "done".
    observe = agent[agent.index('private boolean observeExperiment('):agent.index('private boolean reflex(')]
    ordered(observe, 'screen.navigation(terminal.destination())!=0', 'experiment.begin(',
            'c.gate.current(stopEpoch)', 'experimentRevision==MenuStore.experimentalRevision()',
            'experiment.observed(experimentLease,screen)', 'experimentTerminal.at==1',
            'experimentTerminal.next(screen)==ReflexPath.COMPLETE', 'sameWindow(screen)',
            'experiment.publishOnVerifiedFinish(experimentLease,screen,true)', 'finish(checkedFact+".",true)')
    ordered(observe, 'experiment.ordinaryAccepted(experimentLease,after,resolved)',
            'experimentTerminal.committed(after)', 'experimentAwaiting=true;')
    ordered(agent, 'private void refresh(boolean pending)', 'dropPath();')
    ordered(agent, 'void pause(String why)', 'dropPath();')
    ordered(agent, 'void stop(){', 'abandonExperiment();')
    ordered(agent, 'void eraseExperimental(){', 'abandonExperiment();', 'experiment.invalidate(false)')
    ordered(menu, 'EXP_REVISION.incrementAndGet()', 'owner.live.eraseExperimental()')
    ordered(menu, 'static void clear(Context c){invalidateExperimental();')
    ordered(main, 'direct.setOnCheckedChangeListener', 'MenuStore.invalidateExperimental();',
            'putBoolean("direct"', 'all.setOnCheckedChangeListener', 'MenuStore.invalidateExperimental();',
            'putBoolean("allApps"')


def load(root):
    return {name: (root / name).read_text() for name in
            ('LiveAgent.java', 'Live.java', 'Controls.java', 'MenuStore.java', 'Main.java', 'ModelLink.java')}


def main():
    if len(sys.argv) != 2:
        raise SystemExit('usage: check_hooks.py /path/to/disposable/patched/ai-knop')
    sources = load(Path(sys.argv[1]))
    class HookChecks(unittest.TestCase):
        def test_pinned_wiring(self):
            verify(sources)
        def mutated(self, name, before, after):
            changed = dict(sources)
            self.assertIn(before, changed[name])
            changed[name] = changed[name].replace(before, after)
            with self.assertRaises(AssertionError):
                verify(changed)
        def test_default_cannot_supply_proof(self):
            self.mutated('LiveAgent.java', 'this(service,null)', 'this(service,someScope)')
        def test_require_existing_reservation(self):
            self.mutated('LiveAgent.java', 'run.reserve(', 'reserveWithoutChecks(')
        def test_never_use_model_candidate(self):
            self.mutated('ModelLink.java', 'package nl.lokaal.aiknop;', 'package nl.lokaal.aiknop; // routeCandidate')
        def test_require_fresh_target(self):
            self.mutated('LiveAgent.java', '!after.fresh(h)', 'false')
        def test_no_uncertain_retry(self):
            self.mutated('LiveAgent.java', 'if(attempted[0])', 'if(false)')
        def test_independent_heading(self):
            self.mutated('LiveAgent.java', 'experimentTerminal.next(screen)==ReflexPath.COMPLETE', 'true')
        def test_actual_erase(self):
            self.mutated('LiveAgent.java', 'experiment.invalidate(false)', 'experiment.stop()')
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(HookChecks))
    return not result.wasSuccessful()


if __name__ == '__main__':
    sys.exit(main())
