"""Real 10.6 Brain, synthetic screens/fixture oracle, no model or device."""
import argparse
import json
from pathlib import Path
import sys
import unittest

PATH = ('Menu','Bibliotheek','Collecties','Ontdekken','Verkennen','Overzicht',
        'Kaart','Meer','Explore','Library','Bekijk alles','Overview','Meer opties')
GOAL = 'Geef de categorie voor lectuur in Atlas.'
ANCHOR = 'Help'
BASE = dict(run='4'*32,goal=GOAL,mode='assist',vision=False,instant=True,task=True,
            ahead=True,current=0,apps=['Atlas'],lookaheadWindow=17)


def nav(label):
    return dict(type='nav',label=label)


def frame(path, tick, anchor=ANCHOR):
    label = path[tick-1] if tick <= len(path) else 'Thema'
    labels = [label,anchor] if tick % 2 else [anchor,label]
    return dict(options=[nav(n) for n in labels],
                last='' if tick == 1 else 'Tik op ‘'+path[tick-2]+'’')


class Harness:
    def __init__(self, path=PATH[:7], **kwargs):
        self.path = tuple(path)
        self.calls = []
        self.base = dict(BASE, **kwargs)
        self.forced = None
        self.terminal_tick = len(self.path)+1
        self.next = None
        outer = self

        class Oracle(live.PhoneServer):
            def boot(self):
                raise AssertionError('This fixture must never start a real model')
            def structured(self,req,images,cancel,schema,effort='low'):
                tick=req['beurt']
                prompt=req.get('vooruit_instructie','')
                horizon=6 if 'LANGE VOORUIT-INSTRUCTIE' in prompt else 2
                outer.calls.append(dict(tick=tick,horizon=horizon,offered=verified.FIELD in schema['properties']))
                # The test oracle knows the desired fixture route in BOTH
                # arms. This is potential decision reduction; not real model.
                terminal=tick>=outer.terminal_tick
                label=outer.path[tick-1] if not terminal else None
                index=next((x['index'] for x in req['opties'] if x['type']=='nav' and x['label']==label),0)
                action='done' if terminal else 'choose' if index else 'wait'
                reply=dict(action=action,index=index,answer='Thema' if terminal else 'Ik controleer de pagina.',
                           bewijs=[tick if terminal else 0])
                if 'doelen' in schema['properties']:
                    reply.update(doelen=[dict(app='Atlas',resultaat='Lees categorie',soort='lezen')],eindplek='')
                if 'na_openen' in schema['properties']:reply['na_openen']=''
                if verified.FIELD in schema['properties']:
                    count=outer.forced if outer.forced is not None else horizon
                    reply[verified.FIELD]=[dict(label=x,marker=ANCHOR)
                                           for x in outer.path[tick:tick+count]] if index else []
                for key in ('x','y','value'):
                    if key in schema['properties']:reply[key]='' if key=='value' else 0
                return json.dumps(reply)
        self.b=live.Brain(Oracle)

    def close(self):
        self.b.close()

    def step(self,tick,cancel=lambda:False,**changes):
        op=dict(self.base,tick=tick)
        op.update(frame(self.path,tick))
        op.update(changes)
        return self.b.step(op,[bytes([tick])] if op['vision'] else [],cancel)

    def expected(self,tick,response,options=None):
        expected_action='done' if tick>=self.terminal_tick else 'choose'
        choices=options if options is not None else frame(self.path,tick)['options']
        index=0 if expected_action=='done' else next(i+1 for i,o in enumerate(choices)
                                                    if o['type']=='nav' and o['label']==self.path[tick-1])
        return (response is not None and response['run']==self.base['run'] and response['tick']==tick and
                response['action']==expected_action and response['index']==index and
                (expected_action!='done' or response['answer'].strip().rstrip('.')=='Thema'))


class LongChainTests(unittest.TestCase):
    def begin(self,path=PATH[:7],**cfg):
        h=Harness(path,**cfg)
        self.addCleanup(h.close)
        return h

    def assertStep(self,h,tick,local=None,**changes):
        response=h.step(tick,**changes)
        self.assertTrue(h.expected(tick,response,changes.get('options')))
        if local is not None:self.assertEqual(bool(response.get('local')),local)
        if local:
            self.assertTrue(response['verified'])
            opts=changes.get('options',frame(h.path,tick)['options'])
            self.assertEqual(opts[response['markerIndex']-1]['label'],ANCHOR)
        return response

    def test_six_confirmed_choices_with_permuted_indices(self):
        h=self.begin()
        self.assertStep(h,1,False)
        self.assertEqual(h.calls[0]['horizon'],6)
        for t in range(2,8):self.assertStep(h,t,True)
        self.assertEqual(len(h.calls),1)
        self.assertIsNone(h.b.server.ahead)
        self.assertStep(h,8,False)
        self.assertEqual(len(h.calls),2)

    def test_entire_horizon_is_bounded_and_atomic(self):
        offer=[dict(label=x,marker=ANCHOR) for x in PATH[1:7]]
        self.assertEqual(len(verified.parse(offer)),6)
        for bad in (offer+[dict(label=PATH[7],marker=ANCHOR)],
                    offer[:-1]+[dict(label=PATH[1],marker=ANCHOR)],
                    offer[:-1]+[dict(label=PATH[6],marker='Info')],
                    offer[:-1]+[dict(label=PATH[6],marker='Verzenden')],
                    offer[:-1]+[dict(label=ANCHOR,marker='Info')]):
            self.assertEqual(verified.parse(bad),())

    def test_runtime_contract_long_proposal_remains_optional(self):
        from android_runtime import AndroidTurn, unpack, DEFAULTS
        offer=[dict(label=x,marker=ANCHOR) for x in PATH[1:7]]
        transport=AndroidTurn(True,['Atlas'],lookahead=True)
        self.assertIn(verified.FIELD,transport.specs[0]['inputSchema']['properties'])
        self.assertNotIn(verified.FIELD,transport.final['properties'])
        fields=dict(action=dict(enum=['choose']),index=dict(enum=[0,1]),answer={},bewijs={},
                    na_openen=dict(enum=['','Bibliotheek']),**{verified.FIELD:verified.SCHEMA})
        args=dict(DEFAULTS,beurt=1,action='choose',index=1,answer='Open menu',**{verified.FIELD:offer})
        screen=dict(beurt=1,opties=[nav('Menu')])
        self.assertEqual(json.loads(unpack(args,screen,dict(properties=fields),True,True))[verified.FIELD],offer)
        args['na_openen']='Bibliotheek'
        result=json.loads(unpack(args,screen,dict(properties=fields),True,True))
        self.assertEqual(result[verified.FIELD],[])
        self.assertEqual(result['na_openen'],'')
        args['na_openen']=''
        fields.pop(verified.FIELD)
        self.assertNotIn(verified.FIELD,json.loads(unpack(args,screen,dict(properties=fields),True,True)))

    def test_missing_anchor_even_after_shrinking_to_two(self):
        h=self.begin()
        self.assertStep(h,1,False)
        for t in range(2,6):self.assertStep(h,t,True)
        self.assertStep(h,6,False,options=[nav(h.path[5]),nav('Info')])
        self.assertTrue(h.b.server.chain_missed)
        self.assertIsNone(h.b.server.ahead)

    def test_future_or_visited_label_appearing_rejects_long_suffix(self):
        for extra in (PATH[0],PATH[4]):
            h=self.begin()
            self.assertStep(h,1,False);self.assertStep(h,2,True)
            self.assertStep(h,3,False,options=[nav(h.path[2]),nav(ANCHOR),nav(extra)])
            self.assertTrue(h.b.server.chain_missed)
            self.assertIsNone(h.b.server.ahead)

    def test_same_window_profile_memory_never_inferred(self):
        h=self.begin();self.assertStep(h,1,False);self.assertStep(h,2,True)
        self.assertStep(h,3,False,lookaheadWindow=18)
        self.assertTrue(h.b.server.chain_missed)
        self.assertIsNone(h.b.server.ahead)

    def test_stop_discards_long_suffix(self):
        for stopped_tick in (2,4,7):
            h=self.begin()
            self.assertStep(h,1,False)
            for tick in range(2,stopped_tick):self.assertStep(h,tick,True)
            server=h.b.server
            self.assertIsNone(h.step(stopped_tick,cancel=lambda:True))
            self.assertIsNone(h.b.server)
            self.assertIsNone(server.ahead)
            self.assertEqual(len(h.calls),1)

    def test_relevant_early_evidence_goes_to_model(self):
        h=self.begin();self.assertStep(h,1,False);self.assertStep(h,2,True)
        h.terminal_tick=3
        self.assertStep(h,3,False,options=[nav('Thema'),nav(ANCHOR)])
        self.assertEqual(len(h.calls),2)
        self.assertIsNone(h.b.server.ahead)

    def test_untrusted_or_duplicate_rows_abstain(self):
        for row in (nav(ANCHOR),nav('Onbekende inhoud'),dict(type='scroll',label='Omlaag')):
            h=self.begin();self.assertStep(h,1,False)
            self.assertStep(h,2,False,options=[nav(h.path[1]),nav(ANCHOR),row])
            self.assertTrue(h.b.server.chain_missed)
            self.assertIsNone(h.b.server.ahead)

    def test_multi_app_even_forced_long_rejected(self):
        h=self.begin(apps=['Atlas','Podium']);h.forced=6
        self.assertStep(h,1,False)
        self.assertEqual(h.calls[0]['horizon'],2)
        self.assertIsNone(h.b.server.ahead)
        self.assertStep(h,2,False)

    def test_missing_source_anchor_even_forced_long_rejected(self):
        h=self.begin();h.forced=6
        self.assertStep(h,1,False,options=[nav(h.path[0]),nav('Zoeken')])
        self.assertEqual(h.calls[0]['horizon'],2)
        self.assertIsNone(h.b.server.ahead)
        self.assertStep(h,2,False)

    def test_visual_task_not_long(self):
        h=self.begin(vision=True,fastView=True);h.forced=6
        self.assertStep(h,1,False)
        self.assertEqual(h.calls[0]['horizon'],2)
        self.assertIsNone(h.b.server.ahead)

    def test_no_new_round_when_stop_precedes_terminal(self):
        h=self.begin();self.assertStep(h,1,False)
        for t in range(2,8):self.assertStep(h,t,True)
        self.assertIsNone(h.step(8,cancel=lambda:True))
        self.assertEqual(len(h.calls),1)

    def test_fresh_task_has_no_previous_forecast(self):
        h=self.begin();self.assertStep(h,1,False);self.assertStep(h,2,True)
        h.close()
        other=self.begin();other.base['run']='5'*32
        self.assertStep(other,1,False)
        self.assertStep(other,2,True)

    def test_bad_receipt_breaks_long_suffix(self):
        h=self.begin();self.assertStep(h,1,False);self.assertStep(h,2,True)
        self.assertStep(h,3,False,last='Het scherm veranderde voordat ik de stap kon uitvoeren.')
        self.assertTrue(h.b.server.chain_missed)
        self.assertIsNone(h.b.server.ahead)


def benchmark():
    results=[]
    # Stable synthetic paths of multiple lengths and orders. No claim that
    # these deep structural paths represent a real Android distribution.
    for depth in (1,2,3,5,7,10,12):
        for variant in range(4):
            path=(PATH[variant:]+PATH[:variant])[:depth]
            results.append(run_case(f'depth-{depth}-v{variant}',path))
    # Controls with realistic prediction misses/read context. Some short
    # horizons can do better because an earlier model round sees the change.
    for depth in (5,7,10,12):
        path=PATH[:depth]
        for fault in ('missing-marker','future-visible','old-visible','multi-app','no-source-anchor'):
            results.append(run_case(f'control-{fault}-{depth}',path,fault))
    return results


def run_case(name,path,fault=None):
    h=Harness(path,**({'apps':['Atlas','Podium']} if fault=='multi-app' else {}))
    correct=True;local=0;long_offers=0
    try:
        for tick in range(1,len(path)+2):
            opts=frame(path,tick)['options']
            if fault=='no-source-anchor' and tick==1:opts=[nav(path[0]),nav('Zoeken')]
            elif fault=='missing-marker' and tick==4:opts=[nav(path[tick-1]),nav('Info')]
            elif fault=='future-visible' and tick==3:opts=[nav(path[tick-1]),nav(ANCHOR),nav(path[tick])]
            elif fault=='old-visible' and tick==4:opts=[nav(path[tick-1]),nav(ANCHOR),nav(path[0])]
            response=h.step(tick,options=opts)
            if not h.expected(tick,response,opts):correct=False;break
            local+=bool(response.get('local') and response['action']=='choose')
        long_offers=sum(c['offered'] and c['horizon']==6 for c in h.calls)
        return dict(case=name,depth=len(path),control=bool(fault),correct=correct,
                    scripted_requests=len(h.calls),local_choices=local,long_offers=long_offers,
                    measurement='scripted_fixture_oracle')
    finally:h.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('--benchmark',action='store_true')
    args=parser.parse_args()
    sys.path.insert(0,str(args.root.resolve()/'termux'))
    import live_brain as live
    import live_verified as verified
    if args.benchmark:print(json.dumps(benchmark()))
    else:unittest.main(argv=[sys.argv[0]],verbosity=2)
