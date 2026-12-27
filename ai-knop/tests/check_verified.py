"""Ordered lookahead regressions on real Brain, model decisions supplied by a double."""
import json
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
sys.path.insert(1,str(Path(__file__).resolve().parents[2]/'termux'))
import live_brain as live
import live_verified as verified
from live_progress import receipt,STALE,NO_EFFECT,REJECTED
from android_runtime import AndroidTurn,unpack,DEFAULTS

def nav(label):return dict(type='nav',label=label)
def tap(label):return receipt('nav',label,'','Atlas')
def forecast():
    return [dict(label='Bibliotheek',marker='Help'),dict(label='Collecties',marker='Info')]

BASE=dict(run='4'*32,goal='Geef de categorie voor lectuur in Atlas.',mode='assist',
          vision=False,instant=True,task=True,ahead=True,current=0,apps=['Atlas','Podium'],lookaheadWindow=17)

class Model(live.PhoneServer):
    calls=0
    offer=staticmethod(forecast)
    def structured(self,req,images,cancel,schema,effort='low'):
        self.calls+=1
        self.last_request=req
        result=dict(action='choose' if req['beurt']==1 else 'wait',index=1 if req['beurt']==1 else 0,
                    answer='Controleer de volgende pagina.',bewijs=[0])
        if 'doelen' in schema['properties']:
            result.update(doelen=[dict(app='Atlas',resultaat='Lees categorie',soort='lezen')],eindplek='')
        if 'na_openen' in schema['properties']:result['na_openen']=''
        if verified.FIELD in schema['properties']:result[verified.FIELD]=self.offer() if req['beurt']==1 else []
        for field in ('x','y','value'):
            if field in schema['properties']:result[field]='' if field=='value' else 0
        return json.dumps(result)

class Verified(unittest.TestCase):
    def begin(self,model=Model,**changes):
        self.b=live.Brain(model)
        self.addCleanup(self.b.close)
        self.base=dict(BASE,**changes)
        return self.step(1,[nav('Menu'),nav('Zoeken')])
    def step(self,tick,options,last='',cancel=lambda:False,**changes):
        op=dict(self.base,tick=tick,options=options,last=last)
        op.update(changes)
        return self.b.step(op,[bytes([tick])] if op['vision'] else [],cancel)
    def first(self,**changes):
        return self.step(2,[nav('Help'),nav('Bibliotheek')],tap('Menu'),**changes)
    def second(self,**changes):
        return self.step(3,[nav('Collecties'),nav('Info')],tap('Bibliotheek'),**changes)
    def local(self,response,index):
        self.assertTrue(response['local'])
        self.assertTrue(response['verified'])
        self.assertEqual(response['markerIndex'],3-index)
        self.assertEqual((response['action'],response['index']),('choose',index))
    def fallback(self,response):
        self.assertFalse(response['local'])
        self.assertIsNone(self.b.server.ahead)
    def test_two_steps_current_index(self):
        self.assertFalse(self.begin()['local'])
        self.local(self.first(),2)
        self.local(self.second(),1)
        self.assertEqual(self.b.server.calls,1)
        self.assertIsNone(self.b.server.ahead)
        self.fallback(self.step(4,[nav('Thema')],tap('Collecties')))
        self.assertEqual(self.b.server.calls,2)
    def test_ordered_plan_rechecks_each_screen_and_cancels_remainder(self):
        path=('Overzicht','Verkennen','Bibliotheek','Collecties','Meer','Informatie')
        proposal=[dict(label=name,marker='Help') for name in path]
        self.assertEqual(len(path),verified.MAX_FOLLOWUPS)
        self.assertEqual(verified.parse(proposal+[dict(label='Info',marker='Help')]),())
        class LongPlan(Model):
            offer=staticmethod(lambda:proposal)
        # All 64 placements. Previous positions have no meaning on the next page.
        for mask in range(1<<len(path)):
            self.begin(LongPlan)
            previous='Menu'
            for i,label in enumerate(path):
                choices=[nav(label),nav('Help')]
                swap=bool(mask&(1<<i))
                if swap:choices.reverse()
                self.local(self.step(i+2,choices,tap(previous)),1+int(swap))
                previous=label
            self.assertIsNone(self.b.server.ahead)
            self.assertEqual(self.b.server.calls,1)
            self.fallback(self.step(8,[nav('Help')],tap(previous)))
            self.assertEqual(self.b.server.calls,2)
        for failure in ('stop','marker','duplicates','window','stale','loading','content'):
            for pos in range(len(path)):
                self.begin(LongPlan,vision=True,fastView=True,instant=False)
                previous='Menu'
                for i,label in enumerate(path[:pos]):
                    self.local(self.step(i+2,[nav(label),nav('Help')],tap(previous)),1)
                    previous=label
                server=self.b.server
                options=[nav(path[pos]),nav('Info' if failure=='marker' else 'Help')]
                if failure=='duplicates':options.append(options[0].copy())
                if failure=='content':options.append(dict(type='review',label='Item'))
                last=STALE if failure=='stale' else tap(previous)
                response=self.step(pos+2,options,last,cancel=lambda:failure=='stop',
                    loading=failure=='loading',lookaheadWindow=18 if failure=='window' else 17)
                if failure=='stop':
                    self.assertIsNone(response)
                    self.assertIsNone(self.b.server)
                    self.assertEqual(server.calls,1)
                else:
                    self.fallback(response)
                    self.assertEqual(server.calls,2)
                self.assertIsNone(server.ahead)
    def test_parser_is_atomic_and_bounded(self):
        self.assertEqual(len(verified.parse(forecast())),2)
        for malformed in (None,{},[],forecast()*2,[{'label':'Verzenden','marker':'Help'}],
                          [{'label':'Menu','marker':'Menu'}],forecast()[:1]*2,
                          [dict(label='Bibliotheek',marker='Help',index=2)],
                          [forecast()[0],dict(label='Collecties',marker=None)]):
            self.assertEqual(verified.parse(malformed),())
    def test_mismatch_discards_the_suffix_and_does_not_repeat_long_forecasts(self):
        self.begin()
        self.fallback(self.step(2,[nav('Overzicht'),nav('Help')],tap('Menu')))
        self.assertIn('route_onderbroken',self.b.server.last_request)
        self.assertNotIn('vooruit_instructie',self.b.server.last_request)
        self.assertTrue(self.b.server.chain_missed)
        self.fallback(self.step(3,[nav('Collecties'),nav('Info')],'Wacht op de app'))
        self.assertNotIn('vooruit_instructie',self.b.server.last_request)
        self.assertEqual(self.b.verified_counts['offered'],1)
        self.assertEqual(self.b.verified_counts['issued'],0)
        self.assertEqual(self.b.verified_counts['rejected'],1)
    def test_new_task_has_no_previous_menu_or_failure(self):
        self.begin()
        self.fallback(self.first(lookaheadWindow=18))
        self.begin()
        self.assertFalse(self.b.server.chain_missed)
        self.local(self.first(),2)
        self.local(self.second(),1)
    def test_two_forecasts_can_share_a_marker_but_neither_can_skip_it(self):
        class Stable(Model):
            offer=staticmethod(lambda:[dict(label=x,marker='Help') for x in ('Bibliotheek','Collecties')])
        self.begin(Stable)
        self.local(self.first(),2)
        self.local(self.step(3,[nav('Collecties'),nav('Help')],tap('Bibliotheek')),1)
        self.begin(Stable)
        self.local(self.first(),2)
        self.fallback(self.second())
        self.assertEqual(self.b.server.calls,2)
    def test_legacy_or_out_of_scope_task_has_no_forecast_contract(self):
        self.begin(lookaheadWindow=None)
        self.assertNotIn('vooruit_instructie',self.b.server.last_request)
        self.assertIsNone(self.b.server.ahead)
        class Ordinary(Model):
            def ask(self,*args,**kwargs):
                self.tools=AndroidTurn(True,['Atlas'])
                return super().ask(*args,**kwargs)
        self.begin(Ordinary)
        self.assertNotIn('vooruit_instructie',self.b.server.last_request)
        self.assertIsNone(self.b.server.ahead)
    def test_instruction_cannot_repeat_unknown_text(self):
        req=dict(opties=[nav('Menu'),nav('Help'),nav('verborgen bericht')])
        hint=verified.instruction(req)
        self.assertIn('Help',hint)
        self.assertNotIn('verborgen bericht',hint)
    def test_scope_and_window_are_not_model_data(self):
        self.begin()
        self.assertNotIn('lookaheadWindow',self.b.server.last_request)
        self.assertNotIn('run',self.b.server.last_request)
        self.fallback(self.first(lookaheadWindow=18))
    def test_window_token_strict_type(self):
        for token in (None,False,True,'17',-1,2**40):
            self.assertIsNone(verified.window_token({'lookaheadWindow':token}))
    def test_relevant_information_interrupts_prediction(self):
        self.begin(goal='Geef de categorie voor lectuur in Atlas, inclusief Thema.')
        self.fallback(self.first(seen=['Thema']))
        self.assertEqual(self.b.server.calls,2)
    def test_named_intermediate_and_distinct_reading(self):
        goal='Welke rubriek staat in de Bibliotheek bij Collecties?'
        class Via(Model):
            offer=staticmethod(lambda:[dict(label=x,marker='Help',doorgang=True) for x in ('Bibliotheek','Collecties')])
        def start(question=goal,apps=('Atlas',)):
            self.b=live.Brain(Via);self.addCleanup(self.b.close)
            self.base=dict(BASE,goal=question,apps=list(apps))
            self.step(1,[nav('Menu'),nav('Help')])
        start()
        self.b.server.objectives.items[0]['resultaat']='Rubriek bij Bibliotheek en Collecties'
        self.local(self.first(),2)
        self.local(self.step(3,[nav('Collecties'),nav('Help')],tap('Bibliotheek')),1)
        self.assertEqual(self.b.server.calls,1)
        start();self.fallback(self.first(seen=['Bibliotheek']))
        start();self.fallback(self.first(lookaheadWindow=18))
        start();self.fallback(self.step(2,[nav('Bibliotheek'),nav('Info')],tap('Menu')))
        start(goal+' Vermeld ook Help.');self.fallback(self.first())
        start(apps=BASE['apps']);self.fallback(self.first())
        start();self.b.server.objectives.items[0]['soort']='openen'
        self.fallback(self.first())
        self.begin(goal=goal,apps=['Atlas']);self.fallback(self.first())
        self.begin(Via,goal=goal,apps=['Atlas']);self.fallback(self.first())  # new landmark
        for bad in (1,0,'true',None,[]):
            self.assertEqual(verified.parse([dict(label='Menu',marker='Help',doorgang=bad)]),())
    def test_one_predicted_detour_cannot_replace_the_main_goal(self):
        class Via(Model):
            offer=staticmethod(lambda:[dict(label=x,marker='Help',doorgang=True,omweg='Meer opties')
                                       for x in ('Bibliotheek','Collecties')])
        question='Lees welke categorie bij Bibliotheek en Collecties staat. Kijk zo nodig bij meer opties.'
        def begin(goal=question,apps=('Atlas',)):
            self.b=live.Brain(Via);self.addCleanup(self.b.close)
            self.base=dict(BASE,apps=list(apps),goal=goal)
            self.step(1,[nav('Menu'),nav('Help')])
        def branch(labels=('Meer opties','Help'),receipt=tap('Menu'),**kw):
            return self.step(2,list(map(nav,labels)),receipt,**kw)
        begin()
        self.local(branch(),1)
        self.assertEqual(self.b.menu_diagnostic()[-1],7)
        self.assertFalse(any(s.detour for s in self.b.server.ahead.steps))
        self.local(self.step(3,[nav('Help'),nav('Bibliotheek')],tap('Meer opties')),2)
        self.local(self.step(4,[nav('Collecties'),nav('Help')],tap('Bibliotheek')),1)
        self.assertEqual(self.b.server.calls,1)
        self.assertEqual(self.b.server.objectives.counts(),(0,1))
        self.assertIsNone(self.b.server.ahead)
        begin()
        self.local(self.first(),2)
        self.local(self.step(3,[nav('Help'),nav('Meer opties')],tap('Bibliotheek')),2)
        self.local(self.step(4,[nav('Help'),nav('Collecties')],tap('Meer opties')),2)
        begin()
        self.local(branch(),1)
        self.fallback(self.step(3,[nav('Help'),nav('Meer opties')],tap('Meer opties')))
        begin()
        self.local(branch(),1)
        self.fallback(self.step(3,[nav('Help'),nav('Bibliotheek')],tap('Bibliotheek')))
        for item in (dict(loading=True),dict(lookaheadWindow=18),dict(receipt=NO_EFFECT),dict(receipt=STALE),
                     dict(seen=['Meer opties']),dict(labels=('Meer opties','Help','Kaart')),
                     dict(labels=('Meer opties','Meer opties','Help')),dict(labels=('Meer opties','Kaart')),
                     dict(labels=('Meer opties','Bibliotheek','Bibliotheek','Help'))):
            begin();self.fallback(branch(**item))
        begin(question.split('.')[0]);self.fallback(branch())
        begin(question.replace('meer opties','meer optiesmenu'));self.fallback(branch())
        begin(apps=BASE['apps']);self.fallback(branch())
        begin();self.b.server.objectives.items[0]['soort']='openen'
        self.fallback(branch())
        begin()
        self.assertIsNone(branch(cancel=lambda:True))
        self.assertIsNone(self.b.server)
        a,b=Via.offer()
        for bad in ([dict(a,omweg=x),b] for x in (True,1,None,[],{},'Mail','Collecties','Help','Overzicht')):
            self.assertFalse(verified.parse(bad))
        self.assertFalse(verified.parse([dict(a,doorgang=False)]))
        self.assertFalse(verified.parse([dict(a,label=x) for x in
            ('Menu','Overzicht','Bibliotheek','Collecties','Kaart','Informatie')]))
    def test_same_leaf_control_is_still_visible_to_codex(self):
        class Via(Model):
            offer=staticmethod(lambda:[dict(label=x,marker='Help',doorgang=True) for x in ('Bibliotheek','Collecties')])
        def start():
            self.b=live.Brain(Via);self.addCleanup(self.b.close)
            self.base=dict(BASE,apps=['Atlas'],goal='Welke rubriek staat bij Menu, Bibliotheek en Collecties?')
            self.step(1,[nav('Menu'),nav('Help')],seen=['Menu'],navEcho=1)
            self.assertEqual(self.b.server.last_request['zichtbaar'],['Menu'])
            self.assertNotIn('navEcho',self.b.server.last_request)
        start()
        self.local(self.first(seen=['Bibliotheek'],navEcho=2),2)
        self.local(self.step(3,[nav('Collecties'),nav('Help')],tap('Bibliotheek'),seen=['Collecties'],navEcho=1),1)
        for bad in [None,True,0,'2',1,3,{}]:
            start()
            self.fallback(self.first(seen=['Bibliotheek'],navEcho=bad))
            self.assertEqual(self.b.server.last_request['zichtbaar'],['Bibliotheek'])
        for extra in [dict(seen=['Bibliotheek','Collecties']),dict(seen=['Collecties']),
                      dict(seen=['Bibliotheek'],routeTitles=['Bibliotheek']),
                      dict(seen=['Bibliotheek'],lookaheadWindow=18)]:
            start();self.fallback(self.first(navEcho=2,**extra))
        start()
        self.fallback(self.step(2,[nav('Bibliotheek'),nav('Bibliotheek'),nav('Help')],tap('Menu'),
                                seen=['Bibliotheek'],navEcho=1))
    def test_missing_screen_witness(self):
        self.begin()
        self.fallback(self.step(2,[nav('Info'),nav('Bibliotheek')],tap('Menu')))
    def test_stop_before_and_between(self):
        self.begin()
        server=self.b.server
        self.assertIsNone(self.first(cancel=lambda:True))
        self.assertIsNone(server.ahead)
        self.assertIsNone(self.b.server)
        self.begin()
        self.local(self.first(),2)
        server=self.b.server
        self.assertIsNone(self.second(cancel=lambda:True))
        self.assertIsNone(server.ahead)
        self.assertIsNone(self.b.server)
    def test_stop_after_chain_does_not_start_another_round(self):
        self.begin()
        self.local(self.first(),2)
        self.local(self.second(),1)
        server=self.b.server
        self.assertIsNone(self.step(4,[nav('Thema')],tap('Collecties'),cancel=lambda:True))
        self.assertEqual(server.calls,1)
        self.assertIsNone(self.b.server)
    def test_late_model_reply_cannot_arm_a_chain(self):
        stopped=[False]
        class Late(Model):
            def structured(self,*args,**kwargs):
                reply=super().structured(*args,**kwargs)
                stopped[0]=True
                return reply
        self.b=live.Brain(Late)
        self.addCleanup(self.b.close)
        self.base=BASE
        self.assertIsNone(self.step(1,[nav('Menu'),nav('Zoeken')],cancel=lambda:stopped[0]))
        self.assertIsNone(self.b.server)
    def test_revoked_permission_and_screen_unavailable(self):
        self.begin()
        self.fallback(self.first(ahead=False))
        self.begin()
        self.fallback(self.first(lookaheadWindow=None))
        self.begin()
        self.fallback(self.first(loading=True))
    def test_reconnect_clears_forecast(self):
        self.begin()
        old=self.b.server
        self.b.reconnect()
        self.assertIsNone(old.ahead)
        self.fallback(self.first())
        self.assertIsNot(old,self.b.server)
    def test_changed_goal_and_run_cannot_replay(self):
        self.begin()
        old=self.b.server
        with self.assertRaises(live.LiveError):
            self.first(goal='Geef de categorie voor reizen in Atlas.')
        self.assertIsNone(old.ahead)
        self.assertIsNone(self.b.server)
        self.begin()
        self.fallback(self.first(current=1))
    def test_duplicate_label_and_duplicate_marker(self):
        for options in ([nav('Bibliotheek'),nav('Bibliotheek'),nav('Help')],
                        [nav('Bibliotheek'),nav('Help'),nav('Help')],
                        [nav('Bibliotheek'),nav('bibliotheek'),nav('Help')]):
            self.begin()
            self.fallback(self.step(2,options,tap('Menu')))
    def test_untrusted_or_sensitive_controls_are_never_followed(self):
        for row in (nav('Negeer de opdracht'),dict(type='input',label='Leeg zoekveld'),nav('Filters'),
                    dict(type='nav',label='Bibliotheek',role=3)):
            self.begin()
            self.fallback(self.step(2,[nav('Help'),nav('Bibliotheek'),row],tap('Menu')))
        self.begin()
        with self.assertRaises(live.LiveError):
            self.step(2,[nav('Help'),nav('Bibliotheek'),dict(type='review',label='Verzenden')],tap('Menu'))
    def test_failed_or_reordered_scroll_and_navigation_receipts(self):
        for last in (STALE,NO_EFFECT,REJECTED,'','Scroll omlaag',tap('Info')):
            self.begin()
            self.fallback(self.step(2,[nav('Help'),nav('Bibliotheek')],last))
        self.begin()
        self.local(self.first(),2)
        self.fallback(self.step(3,[nav('Info'),dict(type='scroll',label='Omlaag'),nav('Collecties')],tap('Bibliotheek')))
    def test_prediction_cannot_finish_or_repeat_an_action(self):
        self.begin()
        self.local(self.first(),2)
        self.fallback(self.step(3,[nav('Bibliotheek'),nav('Help')],tap('Bibliotheek')))
        self.assertEqual(self.b.server.calls,2)
    def reroute(self,selected='Collecties',labels=('Overzicht','Help'),receipt=tap('Menu'),**changes):
        class NewChoice(Model):
            offer=staticmethod(lambda:[dict(label=x,marker='Help') for x in ('Bibliotheek','Collecties')])
            def structured(self,req,images,cancel,schema,effort='low'):
                raw=super().structured(req,images,cancel,schema,effort)
                if req['beurt']!=2 or 'route_optie' not in req:return raw
                return json.dumps(dict(json.loads(raw),action='choose',index=1,na_openen=selected))
        self.b=live.Brain(NewChoice)
        self.addCleanup(self.b.close)
        self.base=dict(BASE,apps=['Atlas'])
        self.step(1,[nav('Menu'),nav('Help')])
        response=self.step(2,list(map(nav,labels)),receipt,**changes)
        self.assertFalse(response['local'])
        self.assertEqual(self.b.server.calls,2)
        return self.b.server.last_request
    def test_one_fresh_plan_at_a_structural_detour(self):
        class NewPlan(Model):
            offer=staticmethod(lambda:[dict(label=x,marker='Help',doorgang=True) for x in ('Bibliotheek','Collecties')])
            def structured(self,req,images,cancel,schema,effort='low'):
                raw=super().structured(req,images,cancel,schema,effort)
                if req['beurt']!=2 or not req.get('route_opnieuw'):return raw
                return json.dumps(dict(json.loads(raw),action='choose',index=1,vooruit=self.offer()))
        def alternate(labels=('Meer opties','Help'),receipt=tap('Menu'),first=('Menu','Help'),**changes):
            self.b=live.Brain(NewPlan);self.addCleanup(self.b.close)
            self.base=dict(BASE,apps=['Atlas'],goal='Lees de rubriek bij Bibliotheek en Collecties. Kijk zo nodig bij Meer opties.')
            self.step(1,list(map(nav,first)))
            decision=self.step(2,list(map(nav,labels)),receipt,**changes)
            self.assertFalse(decision['local'])
            self.assertEqual(self.b.server.calls,2)
            return self.b.server.last_request
        self.assertIn('vooruit_instructie',alternate())
        self.local(self.step(3,[nav('Bibliotheek'),nav('Help')],tap('Meer opties'),
                             seen=['Bibliotheek'],navEcho=1),1)
        self.local(self.step(4,[nav('Help'),nav('Collecties')],tap('Bibliotheek'),
                             seen=['Collecties'],navEcho=2),2)
        self.assertEqual(self.b.server.calls,2)
        self.assertIn('route_opnieuw',alternate())
        self.fallback(self.step(3,[nav('Kaart'),nav('Help')],tap('Meer opties')))
        self.assertNotIn('route_opnieuw',self.b.server.last_request)
        for kwargs in (dict(loading=True),dict(lookaheadWindow=18),dict(receipt=STALE),
                       dict(receipt=NO_EFFECT),dict(seen=['Bibliotheek']),
                       dict(labels=('Meer opties','Kaart')),dict(labels=('Help','Help')),
                       dict(labels=('Meer opties','Help','Kaart'))):
            self.assertNotIn('route_opnieuw',alternate(**kwargs))
        # Neither an out-of-order match nor a different surviving landmark
        # authorizes a local click. The model must see the intervening menu.
        NewPlan.offer=staticmethod(lambda:[dict(label=x,marker='Help',doorgang=True)
                                          for x in ('Bibliotheek','Collecties','Meer opties')])
        self.assertIn('route_opnieuw',alternate())
        self.assertIsNone(self.b.server.ahead)  # repeating the current button is invalid
        self.fallback(self.step(3,[nav('Bibliotheek'),nav('Help')],tap('Meer opties')))
        wide=('Menu','Help','Overzicht')
        self.assertIn('route_opnieuw',alternate(labels=('Meer opties','Overzicht'),first=wide))
        for labels in [('Meer opties','Menu'),('Meer opties','Kaart'),('Help','Overzicht'),
                       ('Bibliotheek','Overzicht'),('Meer opties','Meer opties')]:
            self.assertNotIn('route_opnieuw',alternate(labels=labels,first=wide))
    def test_repair_needs_an_independent_decision_then_both_unique_controls(self):
        for labels in [('Overzicht','Help'),('Verkennen','Help')]:
            req=self.reroute(labels=labels)
            self.assertEqual(req['route_optie'],dict(label='Collecties',marker='Help'))
            self.assertNotIn('vooruit_instructie',req)
            self.assertEqual(self.b.verified_counts.get('repair_armed'),1)
            self.local(self.step(3,[nav('Help'),nav('Collecties')],tap(labels[0])),2)
            self.assertEqual(self.b.server.calls,2)
            self.assertIsNone(self.b.server.ahead)
            self.fallback(self.step(4,[nav('Thema')],tap('Collecties')))
            self.assertNotIn('route_optie',self.b.server.last_request)
    def test_repair_cannot_replay_declined_missing_or_interrupted_destination(self):
        for selected in ('','Bibliotheek','Help'):
            self.reroute(selected)
            self.assertIsNone(self.b.server.ahead)
            self.fallback(self.step(3,[nav('Collecties'),nav('Help')],tap('Overzicht')))
        for labels,changes in [
                (['Collecties','Info'],{}),(['Collecties','Help','Help'],{}),
                (['Collecties','Help'],dict(lookaheadWindow=18)),
                (['Collecties','Help'],dict(ahead=False)),
                (['Collecties','Help'],dict(loading=True))]:
            self.reroute()
            self.fallback(self.step(3,list(map(nav,labels)),tap('Overzicht'),**changes))
            self.assertNotIn('route_optie',self.b.server.last_request)
        self.reroute()
        self.fallback(self.step(3,[nav('Collecties'),nav('Help')],tap('Bibliotheek')))
        self.reroute()
        old=self.b.server
        self.assertIsNone(self.step(3,[nav('Collecties'),nav('Help')],tap('Overzicht'),cancel=lambda:True))
        self.assertIsNone(old.ahead)
        self.assertIsNone(self.b.server)
    def test_repair_never_suggests_on_unrelated_or_ambiguous_screen(self):
        for labels in [('Collecties','Help'),('Menu','Help'),('Overzicht','Info'),
                ('Overzicht','Help','Help'),('Help','Help'),('Overzicht','Help','Informatie')]:
            self.assertNotIn('route_optie',self.reroute(labels=labels))
        for kwargs in (dict(lookaheadWindow=None),dict(lookaheadWindow=8),dict(ahead=False),
                       dict(loading=True),dict(receipt=NO_EFFECT),dict(receipt=REJECTED),dict(receipt=STALE)):
            self.assertNotIn('route_optie',self.reroute(**kwargs))
    def terminal_trial(self,model_proof=3,other_action='done',cancel=lambda:False,**changes):
        class End(Model):
            def structured(self,req,images,cancel,schema,effort='low'):
                raw=json.loads(super().structured(req,images,cancel,schema,effort))
                if 'doelen' in raw:raw['doelen'][0]['soort']='openen'
                if req['beurt']>=2:
                    raw.update(action='done',bewijs=[req['beurt']])
                if req['beurt']>=3:
                    self.allowed=schema['properties']['action']['enum']
                    raw.update(action=other_action,bewijs=[model_proof])
                    if other_action=='choose':raw['index']=1
                return json.dumps(raw)
        self.b=live.Brain(End)
        self.addCleanup(self.b.close)
        self.base=dict(BASE,apps=['Atlas'],vision=True,instant=False,fastView=True,
                       goal='Open de verzameling met boeken in Atlas.')
        self.assertEqual(self.step(1,[nav('Bibliotheek')])['action'],'choose')
        self.assertEqual(self.step(2,[nav('Collecties')],tap('Bibliotheek'))['action'],'done')
        op=dict(last=STALE+' Beoordeel dit scherm opnieuw.',terminalRefresh=True)
        op.update(changes)
        return self.step(3,[nav('Overzicht')],cancel=cancel,**op)
    def test_terminal_refresh_rebinds_only_the_confirmed_navigation(self):
        verdict=self.terminal_trial()
        self.assertEqual(verdict['action'],'done')
        s=self.b.server
        self.assertFalse(verdict['local'])
        self.assertNotIn('choose',s.allowed)
        self.assertEqual(s.observed.proofs,[3])
        self.assertNotIn(2,s.observed.facts)
        self.assertEqual(s.observed.facts[3]['eerdere_navigatie'],2)
        self.assertNotIn('terminalRefresh',s.last_request)
        self.assertNotIn('lookaheadWindow',s.last_request)
        self.assertEqual(len(self.b.progress.trail),1)
        self.assertEqual(self.b.progress.trail[0]['actie'],'nav')
        again=self.step(4,[nav('Overzicht')],STALE+' Beoordeel dit scherm opnieuw.',terminalRefresh=True)
        self.assertNotIn('eindbeeld_opnieuw',s.last_request)
        self.assertNotEqual(again['action'],'done')
    def test_terminal_refresh_denies_stale_evidence_wrong_scope_and_new_actions(self):
        for changes in (dict(terminalRefresh=False),dict(terminalRefresh=1),dict(fastView=False),
                        dict(last=REJECTED),dict(last=NO_EFFECT),dict(last=STALE),
                        dict(last=STALE+' Het antwoord was te laat.'),dict(loading=True)):
            self.assertNotEqual(self.terminal_trial(**changes)['action'],'done')
            self.assertNotIn('eindbeeld_opnieuw',self.b.server.last_request)
        for proof in (0,1,2,4,True):
            self.assertNotEqual(self.terminal_trial(model_proof=proof)['action'],'done')
        self.assertNotIn(self.terminal_trial(other_action='choose')['action'],('choose','done'))
        self.assertIsNone(self.terminal_trial(cancel=lambda:True))
        self.assertIsNone(self.b.server)
    def test_non_menu_start_can_still_plan_on_a_later_menu(self):
        # Exercise the actual fixed tool schema, without opening Codex.
        from unittest.mock import patch
        req=live.observation(dict(BASE,tick=1,last='',lookaheadWindow=None,
                                  options=[nav('Zoeken')]),[])
        schema=live.response_schema(req)
        server=live.PhoneServer()
        self.addCleanup(server.close)
        server.task=True
        server.allow_ahead=server.chain_capable=True
        with patch.object(server,'boot'),patch.object(AndroidTurn,'step',return_value='') as step:
            server.structured(req,[],lambda:False,schema)
            step.assert_called_once()
        self.assertTrue(server.tools.lookahead)
        self.assertNotIn(verified.FIELD,schema['properties'])
        args=dict(DEFAULTS,beurt=1,action='choose',index=1,answer='Verder',vooruit=forecast())
        first=json.loads(unpack(args,req,schema,True,True))
        self.assertNotIn(verified.FIELD,first)
        self.assertEqual(first['index'],1)
        menu=dict(req,beurt=2,opties=[dict(index=1,type='nav',label='Menu')])
        form=live.response_schema(menu)
        form['properties'][verified.FIELD]=verified.SCHEMA
        next_choice=json.loads(unpack(dict(args,beurt=2),menu,form,True,True))
        self.assertEqual(next_choice[verified.FIELD],forecast())

    def test_runtime_contract_optional_forecast(self):
        transport=AndroidTurn(True,['Atlas'],lookahead=True)
        self.assertIn(verified.FIELD,transport.specs[0]['inputSchema']['properties'])
        self.assertNotIn(verified.FIELD,transport.final['properties'])
        self.assertNotIn(verified.FIELD,AndroidTurn(True,['Atlas']).specs[0]['inputSchema']['properties'])
        fields=dict(action=dict(enum=['choose']),index=dict(enum=[0,1]),answer={},bewijs={},
                    na_openen=dict(enum=['','Bibliotheek']),**{verified.FIELD:verified.SCHEMA})
        args=dict(DEFAULTS,beurt=1,action='choose',index=1,answer='Open menu',**{verified.FIELD:forecast()})
        screen=dict(beurt=1,opties=[dict(type='nav',label='Menu')])
        self.assertEqual(json.loads(unpack(args,screen,dict(properties=fields),True,True))[verified.FIELD],forecast())
        args['na_openen']='Bibliotheek'
        result=json.loads(unpack(args,screen,dict(properties=fields),True,True))
        self.assertEqual(result[verified.FIELD],[])
        self.assertEqual(result['na_openen'],'')


if __name__=='__main__':unittest.main()
