"""One-way long-to-short replan experiment on real Brain and scripted fixtures."""
import argparse
import json
from pathlib import Path
import sys
import unittest

import check_long_chain as previous
from check_long_chain import PATH, ANCHOR, nav, frame


class Perturbed(previous.Harness):
    """Same oracle in every arm; only proposals beyond baseline horizon
    can be deliberately inaccurate, to exercise extra-horizon risk."""
    def __init__(self,path,wrong_offer_tick=None,**cfg):
        super().__init__(path,**cfg)
        old_factory=self.b.factory
        outer=self

        class Oracle(old_factory):
            def structured(self,req,images,cancel,schema,effort='low'):
                result=json.loads(super().structured(req,images,cancel,schema,effort))
                proposal=result.get('vooruit',[])
                if (wrong_offer_tick is not None and req['beurt']==1
                    and len(proposal)>=wrong_offer_tick-1):
                    # An extra-horizon prediction for this tick is wrong.
                    proposal[wrong_offer_tick-2]['label']='Informatie'
                return json.dumps(result)
        self.b.factory=Oracle


class AdaptiveTests(previous.LongChainTests):
    def assertDowngraded(self,h):
        self.assertTrue(h.b.server.chain_short_only)
        self.assertFalse(h.b.server.chain_missed)
        self.assertEqual(h.calls[-1]['horizon'],2)
        suffix=h.b.server.ahead
        if suffix:
            self.assertFalse(suffix.anchor)
            self.assertLessEqual(len(suffix.steps),2)

    # The original long tests are retained on the long arm. These two
    # overridden expectations require a NEW model choice, not a local retry.
    def test_missing_anchor_even_after_shrinking_to_two(self):
        h=self.begin()
        self.assertStep(h,1,False)
        for t in range(2,6):self.assertStep(h,t,True)
        self.assertStep(h,6,False,options=[nav(h.path[5]),nav('Info')])
        self.assertDowngraded(h)

    def test_future_or_visited_label_appearing_rejects_long_suffix(self):
        for extra in (PATH[0],PATH[4]):
            h=self.begin()
            self.assertStep(h,1,False);self.assertStep(h,2,True)
            self.assertStep(h,3,False,options=[nav(h.path[2]),nav(ANCHOR),nav(extra)])
            self.assertDowngraded(h)

    def test_missing_marker_before_short_boundary_is_hard_failure(self):
        h=self.begin()
        self.assertStep(h,1,False)
        self.assertStep(h,2,False,options=[nav(h.path[1]),nav('Info')])
        self.assertTrue(h.b.server.chain_missed)
        self.assertFalse(h.b.server.chain_short_only)
        self.assertIsNone(h.b.server.ahead)

    def test_even_at_boundary_missing_marker_without_new_anchor_hard_failure(self):
        h=self.begin()
        self.assertStep(h,1,False);self.assertStep(h,2,True);self.assertStep(h,3,True)
        self.assertStep(h,4,False,options=[nav(h.path[3]),nav('Zoeken')])
        self.assertTrue(h.b.server.chain_missed)
        self.assertIsNone(h.b.server.ahead)

    def test_duplicate_unrelated_chrome_also_aborts_long(self):
        h=self.begin()
        self.assertStep(h,1,False)
        self.assertStep(h,2,False,options=[nav(h.path[1]),nav(ANCHOR),nav('Home'),nav('Home')])
        self.assertTrue(h.b.server.chain_missed)
        self.assertIsNone(h.b.server.ahead)

    def test_missing_target_at_boundary_still_aborts(self):
        h=self.begin()
        self.assertStep(h,1,False);self.assertStep(h,2,True);self.assertStep(h,3,True)
        response=h.step(4,options=[nav('Kaart'),nav('Info')])
        self.assertFalse(response['local'])
        self.assertTrue(h.b.server.chain_missed)
        self.assertIsNone(h.b.server.ahead)

    def test_alternative_destination_requires_visible_model_decision(self):
        h=self.begin()
        self.assertStep(h,1,False);self.assertStep(h,2,True)
        self.assertStep(h,3,False,options=[nav(h.path[2]),nav(ANCHOR),nav('Informatie')])
        self.assertDowngraded(h)
        self.assertEqual(len(h.calls),2)
        self.assertStep(h,4,True)

    def test_wrong_extra_prediction_with_plausible_button_never_dispatched(self):
        h=Perturbed(PATH[:10],wrong_offer_tick=4)
        self.addCleanup(h.close)
        self.assertStep(h,1,False)
        self.assertStep(h,2,True);self.assertStep(h,3,True)
        self.assertStep(h,4,False,options=[nav('Informatie'),nav(ANCHOR),nav(h.path[3])])
        self.assertDowngraded(h)

    def test_second_miss_reverts_to_original_fail_closed_behavior(self):
        h=self.begin(PATH[:10])
        self.assertStep(h,1,False);self.assertStep(h,2,True)
        self.assertStep(h,3,False,options=[nav(h.path[2]),nav(ANCHOR),nav('Informatie')])
        self.assertDowngraded(h)
        self.assertStep(h,4,False,options=[nav(h.path[3]),nav(ANCHOR),nav(ANCHOR)])
        self.assertTrue(h.b.server.chain_missed)
        self.assertIsNone(h.b.server.ahead)
        self.assertFalse(h.calls[-1]['offered'])
        self.assertStep(h,5,False)
        self.assertFalse(h.calls[-1]['offered'])

    def test_downgrade_rejects_uninvited_long_proposal(self):
        h=self.begin(PATH[:10])
        self.assertStep(h,1,False);self.assertStep(h,2,True)
        h.forced=6
        self.assertStep(h,3,False,options=[nav(h.path[2]),nav(ANCHOR),nav('Informatie')])
        self.assertDowngraded(h)
        self.assertIsNone(h.b.server.ahead)
        self.assertStep(h,4,False)
        self.assertIsNone(h.b.server.ahead)

    def test_reconnect_preserves_latch_but_discards_every_suffix(self):
        h=self.begin(PATH[:10])
        self.assertStep(h,1,False);self.assertStep(h,2,True)
        self.assertStep(h,3,False,options=[nav(h.path[2]),nav(ANCHOR),nav('Informatie')])
        self.assertDowngraded(h)
        before=h.b.server
        h.b.reconnect()
        self.assertIsNot(before,h.b.server)
        self.assertIsNone(before.ahead)
        self.assertIsNone(h.b.server.ahead)
        self.assertTrue(h.b.server.chain_short_only)
        self.assertStep(h,4,False)
        self.assertDowngraded(h)
        self.assertStep(h,5,False,options=[nav(h.path[4]),nav(ANCHOR),nav(ANCHOR)])
        self.assertTrue(h.b.server.chain_missed)
        h.b.reconnect()
        self.assertTrue(h.b.server.chain_missed)
        self.assertIsNone(h.b.server.ahead)
        self.assertStep(h,6,False)
        self.assertFalse(h.calls[-1]['offered'])

    def test_stop_after_replan_clears_all_state(self):
        h=self.begin(PATH[:10])
        self.assertStep(h,1,False);self.assertStep(h,2,True)
        self.assertStep(h,3,False,options=[nav(h.path[2]),nav(ANCHOR),nav('Informatie')])
        self.assertDowngraded(h)
        before=h.b.server
        self.assertIsNone(h.step(4,cancel=lambda:True))
        self.assertIsNone(before.ahead)
        self.assertIsNone(h.b.server)
        self.assertEqual(len(h.calls),2)

    def test_repeated_menu_does_not_open_downgrade(self):
        h=self.begin(PATH[:10])
        self.assertStep(h,1,False);self.assertStep(h,2,True)
        response=h.step(3,options=frame(h.path,1)['options'])
        self.assertFalse(response['local'])
        self.assertTrue(h.b.server.chain_missed)
        self.assertIsNone(h.b.server.ahead)


# Vary disruption position across the whole route, not only the two positions
# in the earlier 48-case suite. These are designed stress cases, not a sampled
# Android workload. No device or model requests are made.
HARD=('duplicate-marker','unknown-row','window-change','stale-receipt')
FAULTS=('marker-change','future-visible','old-visible','extra-destination',*HARD)


def run_stress(path,fault,at):
    h=Perturbed(path,wrong_offer_tick=at if fault=='wrong-extra' else None)
    correct=True;fault_local=None;local=0;bad_tick=None
    try:
        for tick in range(1,len(path)+2):
            opts=frame(path,tick)['options']
            args={}
            if fault=='window-change' and tick>=at:args['lookaheadWindow']=18
            if tick==at:
                if fault=='marker-change':opts=[nav(path[tick-1]),nav('Info')]
                elif fault=='future-visible':opts.append(nav(path[tick]))
                elif fault=='old-visible':opts.append(nav(path[0]))
                elif fault in ('extra-destination','wrong-extra'):opts.insert(0,nav('Informatie'))
                elif fault=='duplicate-marker':opts.append(nav(ANCHOR))
                elif fault=='unknown-row':opts.append(nav('Onbekende inhoud'))
                elif fault=='stale-receipt':args['last']='Het scherm veranderde voordat ik de stap kon uitvoeren.'
            response=h.step(tick,options=opts,**args)
            if tick==at:fault_local=bool(response and response.get('local'))
            if not h.expected(tick,response,opts):correct=False;bad_tick=tick;break
            if tick==at and fault in HARD and fault_local:
                correct=False;bad_tick=tick;break
            local+=bool(response.get('local') and response['action']=='choose')
        return dict(case=f'{fault}-{len(path)}-{at}-{path[0]}',
                    depth=len(path),fault=fault,fault_tick=at,control=True,
                    correct=correct,bad_tick=bad_tick,fault_local=fault_local,
                    scripted_requests=len(h.calls),local_choices=local,
                    measurement='scripted_fixture_oracle')
    finally:h.close()


def stress():
    results=[]
    for depth in (7,10,12):
        for variant in (0,3):
            path=(PATH[variant:]+PATH[:variant])[:depth]
            for at in range(2,depth+1):
                for fault in FAULTS:
                    if fault=='future-visible' and at==depth:continue
                    results.append(run_stress(path,fault,at))
            # Deliberately wrong forecasts only in the extra horizon, where
            # 10.6 would make another actual model decision.
            for at in range(4,min(depth,7)+1):results.append(run_stress(path,'wrong-extra',at))
    return results


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('--stress',action='store_true')
    args=parser.parse_args()
    sys.path.insert(0,str(args.root.resolve()/'termux'))
    import live_brain as live
    import live_verified as verified
    previous.live,previous.verified=live,verified
    if args.stress:print(json.dumps(stress()))
    else:unittest.main(argv=[sys.argv[0]],verbosity=2)
