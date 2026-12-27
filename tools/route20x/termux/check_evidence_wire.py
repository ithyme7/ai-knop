"""Actual AndroidTurn through a scoped scripted host; no model, device or user data."""
import argparse
import copy
import json
import random
from pathlib import Path
import sys
import time
import unittest

TOOL='android_step'


class Host:
    thread='fixture-thread'
    def __init__(self):
        self.turn=None;self.calls=0;self.queue=[]
        self.payload=None;self.payload_bytes=0;self.last_success=True
        self.fail_check=False

    def schedule(self,screen,*,compact=False,invalid=False,final=False,wrong_thread=False):
        tick=screen['beurt']
        if self.turn is None:self.turn='turn-'+str(self.calls+1)
        self.calls+=1
        nonce=f'call-{self.calls}-{tick}'
        context=dict(threadId=self.thread,turnId=self.turn)
        proof=(screen.get('resultaatcontrole') or {}).get('bewijs',[])
        args=dict(rt.DEFAULTS,beurt=tick,action='choose',index=999 if invalid else 1,
                  answer='Ik controleer de pagina.',bewijs=proof)
        self.queue=[]
        if compact:
            self.queue.append(dict(method='item/completed',params=dict(context,item=dict(type='contextCompaction'))))
        if final:
            args={k:v for k,v in args.items() if k not in ('index','value','na_openen')}
            args.update(action='done',blokkade='',answer='Gecontroleerd.')
            self.queue.extend([dict(method='item/completed',params=dict(context,item=dict(type='agentMessage',text=json.dumps(args)))),
                               dict(method='turn/completed',params=dict(context,turn=dict(id=self.turn,status='completed')))])
        else:
            self.queue.extend([dict(method='item/started',params=dict(context,item=dict(type='dynamicToolCall',tool=TOOL,id=nonce))),
                               dict(id=self.calls,method='item/tool/call',params=dict(context,tool=TOOL,
                                    callId=nonce,arguments=args))])
            if wrong_thread:self.queue[-1]['params']['threadId']='wrong'
        self.payload=None;self.payload_bytes=0

    def receive(self,parts):
        self.payload=json.loads(parts[0]['text'])
        self.payload_bytes=len(parts[0]['text'].encode('utf-8'))
    def rpc(self,method,params):
        assert method=='turn/start'
        self.receive(params['input'])
        self.last_success=True
        return dict(turn=dict(id=self.turn))
    def write(self,msg):
        self.last_success=msg['result']['success']
        self.receive(msg['result']['contentItems'])
    def read(self,phone=False):
        assert phone
        if not self.queue:raise AssertionError('unexpected host read')
        return self.queue.pop(0)
    def check_time(self):
        if self.fail_check:raise live.Interrupted()


class Receiver:
    """Independent exact reconstruction from wire data, no ledger internals.
    Memory reset simulates context compaction discarding earlier full input.
    This is not a claim about a real model's recall or comprehension."""
    def __init__(self):
        self.reset()
    def reset(self):
        self.rows={};self.goal=None
    def check(self,raw,wire,previous=0):
        issues=[]
        full=raw['resultaatcontrole']
        seen=wire['resultaatcontrole']
        expected=full['waarnemingen'];shown=seen['waarnemingen']
        if 'geldige_beurten' in seen:
            valid=[str(n) for n in seen['geldige_beurten']]
            if valid!=list(expected):issues.append('wrong-valid-ids')
            self.rows={key:row for key,row in self.rows.items() if key in valid}
        else:
            self.rows={}
        self.rows.update(copy.deepcopy(shown))
        if self.rows!=expected:issues.append('unreconstructable-facts')
        if any(seen.get(k)!=full[k] for k in ('doelen','bewijs','eindplek')):
            issues.append('changed-evidence-metadata')
        if any(str(i) not in shown for i in full['bewijs'] if i):
            issues.append('missing-pinned-proof')
        latest={v['app']:k for k,v in expected.items()}
        if not set(latest.values())<=set(shown):issues.append('missing-last-app')
        if str(raw['beurt']) not in shown:issues.append('missing-current')
        if previous and any(int(k)>=previous for k in expected if k not in shown):
            issues.append('missing-new-or-previous-tick')
        if wire['doel']==raw['doel']:self.goal=wire['doel']
        elif self.goal!=raw['doel']:issues.append('missing-actual-goal')
        # All current option indices, rows, user answers and constraints are
        # exact. Only executed history may use the existing baseline tail.
        for key,value in raw.items():
            if key in ('doel','resultaatcontrole','uitgevoerd'):continue
            if wire.get(key)!=value:issues.append('changed-'+key)
        if 'uitgevoerd' in raw:
            tail=wire.get('uitgevoerd',[])
            prior=raw['uitgevoerd']
            if (tail!=prior[-len(tail):] if tail else bool(prior)):
                issues.append('wrong-action-history')
            if previous and len(tail)<min(len(prior),raw['beurt']-previous):
                issues.append('missing-local-actions')
        return issues


class Timeline:
    """Frozen synthetic screens, real Objectives.prepare for both arms."""
    def __init__(self,apps=('Atlas',),long_goal=False,rich=False,visual=False):
        self.apps=list(apps)
        self.goal=('Lees de beschikbare categorieën en vergelijk de uitkomsten in '+', '.join(apps)+'.')
        if long_goal:self.goal+=' '+('Bewaar ieder genoemd criterium. Gebruik geen privégegevens. '*35)+' LAATSTE GRENS: verstuur niets.'
        self.rich=rich;self.visual=visual
        self.cert=objectives.Objectives()
        self.cert.typed=True
        self.cert.items=[dict(app=x,soort='lezen',resultaat='Lees categorie in '+x) for x in apps]
        self.cert.proofs=[0]*len(apps)
        self.steps=[];self.last_tick=0

    def screen(self,tick,*,stale=False,changed=False,reset=None):
        assert tick==self.last_tick+1
        self.last_tick=tick
        app=self.apps[((tick-1)//10)%len(self.apps)]
        labels=[route.CANON[(i+tick)%len(route.CANON)] for i in range(10 if self.rich else 4)]
        rows=[dict(index=i+1,type='nav',label=x) for i,x in enumerate(labels)]
        if tick>1:
            self.steps.append(dict(app=app,actie='nav',keuze=labels[0],effect='uitgevoerd'))
        obs=dict(doel=self.goal,actief=app,gekozen_apps=self.apps,modus='Bedienen',
                 beurt=tick,beeld=self.visual,opties=rows,vorige_stap=progress.STALE if stale else 'Een stap verder',
                 uitgevoerd=self.steps[-12:])
        if self.rich:
            # Artificial visible text, intentionally sizeable, not private or
            # derived from real app content. Preserve exact Unicode in wire.
            obs['zichtbaar']=[f'Categorie {tick:03d} • voorbeeld {i:02d} – Ω' for i in range(8)]
        if reset:obs[reset]='Fixture: volledige waarneming nodig.'
        self.cert.observe(obs)
        # Pin one source's early proof; keep others pending to exercise ledger.
        if len(self.apps)>1 and tick in (1,11):self.cert.proofs[(tick-1)//10]=tick
        if changed:
            # An adversarial same-ID correction on a prior unpinned fact.
            assert 2 in self.cert.facts
            self.cert.facts[2]['zichtbaar']=['GECORRIGEERDE CATEGORIE']
        return self.cert.prepare(obs,live.response_schema(obs))


def adapter(apps,delta):
    return rt.AndroidTurn(True,apps,**({'evidence_delta':True} if delta else {}))


def submit(machine,host,screen,schema,**flags):
    host.schedule(screen,**flags)
    return machine.step(host,screen,[b'\xff\xd8\xff\xd9'] if screen['beeld'] else [],schema,'low')


CASES={
    'short-text':dict(n=12),
    'long-text':dict(n=100,apps=('Atlas','Podium','Noord'),rich=True),
    'local-gaps':dict(n=90,apps=('Atlas','Podium','Noord'),rich=True),
    'visual-control':dict(n=70,apps=('Atlas','Podium','Noord'),rich=True,visual=True),
    'changed-history':dict(n=35,apps=('Atlas','Podium','Noord'),rich=True),
    'recovery-long-goal':dict(n=30,apps=('Atlas','Podium','Noord'),rich=True,long_goal=True),
    'hard-constraints':dict(n=35,apps=('Atlas','Podium','Noord'),rich=True),
}


def replay(name,delta):
    config=dict(CASES[name]);n=config.pop('n')
    t=Timeline(**config);m=adapter(t.apps,delta);h=Host();r=Receiver()
    rows=[];previous=0
    for tick in range(1,n+1):
        changing=name=='changed-history' and tick==15
        stale=name=='changed-history' and tick==24
        reset=('route_onderbroken' if name=='recovery-long-goal' and tick==22 else
               'harde_eisen' if name=='hard-constraints' and tick%4==0 else None)
        screen,schema=t.screen(tick,stale=stale,changed=changing,reset=reset)
        if name=='local-gaps' and (tick in range(13,18) or tick in range(35,45) or tick in range(61,64)):
            # Local observations have never been sent to this model.
            continue
        compact=name=='recovery-long-goal' and tick==10
        invalid=name=='recovery-long-goal' and tick==16
        before=copy.deepcopy(screen)
        start=time.perf_counter_ns()
        try:
            choice=json.loads(submit(m,h,screen,schema,compact=compact,invalid=invalid))
            valid_action=not invalid and choice['action']=='choose' and choice['index']==1
        except live.InvalidSelection:
            valid_action=invalid
        elapsed=time.perf_counter_ns()-start
        assert screen==before, 'mutated full verifier input'
        assert valid_action, 'different scoped action'
        assert h.payload is not None
        issues=r.check(screen,h.payload,previous)
        rows.append(dict(tick=tick,bytes=h.payload_bytes,adapter_ns=elapsed,
                         issues=issues,invalid_expected=invalid,compaction_after=compact))
        if compact or invalid:r.reset()
        previous=tick
    return dict(case=name,calls=len(rows),wire_bytes=sum(x['bytes'] for x in rows),
                adapter_ns=sum(x['adapter_ns'] for x in rows),
                issue_counts={name:sum(name in x['issues'] for x in rows)
                              for name in sorted({i for x in rows for i in x['issues']})},
                exact=sum(not x['issues'] for x in rows),rows=rows,
                actual_model_calls=0,device_runs=0,measurement='scripted_android_wire')


PATH=('Menu','Bibliotheek','Collecties','Ontdekken','Verkennen','Overzicht',
      'Kaart','Meer','Explore','Library','Bekijk alles','Overview','Meer opties')


def brain_replay(delta,wrong_proof=False,stop_early=False):
    """Actual Brain + Server.ask + AndroidTurn + full Objectives checks.
    The host script supplies fixture decisions; it cannot start a real model.
    """
    goal='Geef de categorie voor lectuur in Atlas.'
    base=dict(run='4'*32,goal=goal,mode='assist',vision=False,instant=True,task=True,
              ahead=False,current=0,apps=['Atlas'],lookaheadWindow=17)
    wire_records=[]
    receiver=Receiver()
    count=len(PATH)+1
    class Phone(live.PhoneServer):
        def __init__(self):
            super().__init__()
            self.tools=adapter(['Atlas'],delta)
            self.host=Host()
        def boot(self):raise AssertionError('No real model in this fixture')
        def structured(self,req,images,cancel,schema,effort='low'):
            tick=req['beurt']
            self.host.schedule(req,final=tick==count)
            if tick==count:
                event=self.host.queue[0]['params']['item']
                args=json.loads(event['text'])
                args.update(answer='Thema',bewijs=[999 if wrong_proof else tick])
                event['text']=json.dumps(args)
            else:
                args=self.host.queue[-1]['params']['arguments']
                args['index']=next(x['index'] for x in req['opties'] if x['label']==PATH[tick-1])
                if tick==1:args.update(
                    doelen=[dict(app='Atlas',resultaat='Lees categorie',soort='lezen')],bewijs=[0])
            result=self.tools.step(self.host,req,images,schema,effort)
            wire_records.append(dict(bytes=self.host.payload_bytes,
                issues=receiver.check(req,self.host.payload,tick-1)))
            return result
    brain=live.Brain(Phone,accelerate=False)
    try:
        for tick in range(1,count+1):
            current=PATH[tick-1] if tick<count else 'Thema'
            labels=[current,'Help'] if tick%2 else ['Help',current]
            op=dict(base,tick=tick,options=[dict(type='nav',label=x) for x in labels],
                    last='' if tick==1 else 'Tik op ‘'+PATH[tick-2]+'’')
            if stop_early and tick==9:
                old=brain.server.tools
                assert brain.step(op,[],lambda:True) is None
                assert brain.server is None
                if delta:assert not old.evidence_ledger.known and old.evidence_ledger.ack_tick is None
                return dict(actions=8,correct=True,wire_records=wire_records)
            result=brain.step(op,[],lambda:False)
            if tick<count:
                assert result['action']=='choose' and result['index']==labels.index(current)+1
            elif wrong_proof:
                assert result['action']!='done', 'invalid proof promoted to completion'
            else:
                assert result['action']=='done' and result['answer'].rstrip('.')=='Thema'
        assert all(not row['issues'] for row in wire_records)
        return dict(actions=count,correct=True,wire_records=wire_records)
    finally:brain.close()


class WireTests(unittest.TestCase):
    def begin(self,**kwargs):
        t=Timeline(**kwargs);return t,adapter(t.apps,True),Host(),Receiver()

    def frame(self,t,m,h,r,tick,previous=None,**change):
        screen,schema=t.screen(tick,**change)
        before=copy.deepcopy(screen)
        submit(m,h,screen,schema)
        self.assertEqual(screen,before)
        self.assertEqual(r.check(screen,h.payload,tick-1 if previous is None else previous),[])
        return screen,h.payload

    def test_actual_brain_valid_result_invalid_proof_and_stop(self):
        for delta in (False,True):
            for wrong_proof,stop_early in ((False,False),(True,False),(False,True)):
                self.assertTrue(brain_replay(delta,wrong_proof,stop_early)['correct'])

    def test_seeded_mixed_text_sequences_are_exactly_reconstructable(self):
        for seed in range(40):
            rng=random.Random(seed)
            t,m,h,r=self.begin(apps=('Atlas','Podium','Noord'),rich=bool(seed%2),long_goal=bool(seed%3))
            previous=0
            for tick in range(1,51):
                raw,schema=t.screen(tick,stale=tick>2 and rng.random()<.05,
                    reset=rng.choice(('harde_eisen','route_onderbroken','antwoord_op_vraag')) if rng.random()<.08 else None)
                if tick>2 and rng.random()<.12:
                    old=[key for key in t.cert.facts if key<tick]
                    if old:
                        target=t.cert.facts[rng.choice(old)]
                        target['zichtbaar'].append('Gewijzigd '+str(seed)+'-'+str(tick))
                if tick not in (1,50) and rng.random()<.25:continue
                compact=rng.random()<.07;invalid=rng.random()<.07
                try:submit(m,h,raw,schema,compact=compact,invalid=invalid)
                except live.InvalidSelection:self.assertTrue(invalid)
                else:self.assertFalse(invalid)
                self.assertEqual(r.check(raw,h.payload,previous),[],(seed,tick))
                if compact or invalid:r.reset()
                previous=tick

    def test_exact_reconstructable_old_facts_and_periodic_full_anchor(self):
        t,m,h,r=self.begin(rich=True)
        compact=full_again=0
        for tick in range(1,34):
            raw,wire=self.frame(t,m,h,r,tick)
            if 'geldige_beurten' in wire['resultaatcontrole']:compact+=1
            elif tick>10:full_again+=1
        self.assertGreater(compact,10)
        self.assertGreaterEqual(full_again,1)
        self.assertLessEqual(len(m.evidence_ledger.known),32)

    def test_unseen_local_screens_all_sent(self):
        t,m,h,r=self.begin(rich=True)
        for tick in range(1,11):self.frame(t,m,h,r,tick)
        for tick in range(11,16):t.screen(tick)
        raw,wire=self.frame(t,m,h,r,16,previous=10)
        self.assertTrue(set(map(str,range(10,17)))<=set(wire['resultaatcontrole']['waarnemingen']))

    def test_large_gap_forces_full(self):
        t,m,h,r=self.begin(long_goal=True)
        for tick in range(1,11):self.frame(t,m,h,r,tick)
        for tick in range(11,20):t.screen(tick)
        raw,wire=self.frame(t,m,h,r,20,previous=10)
        self.assertEqual(wire['resultaatcontrole'],raw['resultaatcontrole'])
        self.assertEqual(wire['doel'],raw['doel'])

    def test_same_id_correction_and_eviction(self):
        t,m,h,r=self.begin(rich=True)
        for tick in range(1,15):self.frame(t,m,h,r,tick)
        raw,wire=self.frame(t,m,h,r,15,changed=True)
        self.assertEqual(wire['resultaatcontrole']['waarnemingen']['2']['zichtbaar'],['GECORRIGEERDE CATEGORIE'])
        for tick in range(16,45):self.frame(t,m,h,r,tick,stale=tick==24)
        self.assertEqual(set(m.evidence_ledger.known),set(map(str,t.cert.facts)))
        self.assertNotIn('23',m.evidence_ledger.known)

    def test_context_compaction_resends_entire_long_goal_and_facts(self):
        t,m,h,r=self.begin(long_goal=True,rich=True)
        for tick in range(1,12):self.frame(t,m,h,r,tick)
        raw,schema=t.screen(12)
        submit(m,h,raw,schema,compact=True)
        self.assertIsNone(m.evidence_ledger.ack_tick)
        r.reset()
        raw,wire=self.frame(t,m,h,r,13)
        self.assertEqual(wire['doel'],raw['doel'])
        self.assertTrue(wire['doel'].endswith('LAATSTE GRENS: verstuur niets.'))
        self.assertEqual(wire['resultaatcontrole'],raw['resultaatcontrole'])

    def test_declined_action_never_acknowledges_partial_payload(self):
        t,m,h,r=self.begin(long_goal=True,rich=True)
        for tick in range(1,12):self.frame(t,m,h,r,tick)
        raw,schema=t.screen(12)
        with self.assertRaises(live.InvalidSelection):submit(m,h,raw,schema,invalid=True)
        self.assertIsNone(m.evidence_ledger.ack_tick)
        self.assertFalse(m.evidence_ledger.known)
        r.reset()
        raw,wire=self.frame(t,m,h,r,13)
        self.assertFalse(h.last_success)
        self.assertEqual(wire['doel'],raw['doel'])
        self.assertEqual(wire['resultaatcontrole'],raw['resultaatcontrole'])

    def test_wrong_thread_and_stop_cannot_acknowledge(self):
        for wrong_thread in (True,False):
            t,m,h,r=self.begin()
            for tick in range(1,9):self.frame(t,m,h,r,tick)
            raw,schema=t.screen(9)
            h.fail_check=not wrong_thread
            with self.assertRaises(live.LiveError if wrong_thread else live.Interrupted):
                submit(m,h,raw,schema,wrong_thread=wrong_thread)
            self.assertIsNone(m.evidence_ledger.ack_tick)
            self.assertFalse(m.evidence_ledger.known)

    def test_recovery_constraints_and_route_interruption_force_full(self):
        t,m,h,r=self.begin(long_goal=True)
        for tick in range(1,12):self.frame(t,m,h,r,tick)
        for tick,reason in enumerate(('route_onderbroken','bewijscontrole','herstelroute'),12):
            raw,wire=self.frame(t,m,h,r,tick,reset=reason)
            self.assertEqual(wire['resultaatcontrole'],raw['resultaatcontrole'])
            self.assertEqual(wire['doel'],raw['doel'])

    def test_hard_constraints_keep_at_least_baseline_facts_and_exact_limits(self):
        t,m,h,r=self.begin(rich=True)
        for tick in range(1,16):self.frame(t,m,h,r,tick)
        raw,wire=self.frame(t,m,h,r,16,reset='harde_eisen')
        original=rt.incremental(raw,15)
        self.assertEqual(wire['harde_eisen'],raw['harde_eisen'])
        self.assertTrue(set(original['resultaatcontrole']['waarnemingen'])<=set(wire['resultaatcontrole']['waarnemingen']))

    def test_private_snapshot_detects_equal_looking_scalar_type_and_inplace_change(self):
        t,m,h,r=self.begin(rich=True)
        for tick in range(1,14):
            raw,schema=t.screen(tick)
            if tick==2:t.cert.facts[2]['laden']=True
            submit(m,h,raw,schema)
            self.assertEqual(r.check(raw,h.payload,tick-1),[])
        # Python considers True == 1, but the JSON types are not identical.
        raw,schema=t.screen(14)
        t.cert.facts[2]['laden']=1
        submit(m,h,raw,schema)
        self.assertIs(type(h.payload['resultaatcontrole']['waarnemingen']['2']['laden']),int)
        raw,schema=t.screen(15)
        t.cert.facts[2]['zichtbaar'][0]='Andere categorie'
        submit(m,h,raw,schema)
        self.assertEqual(h.payload['resultaatcontrole']['waarnemingen']['2']['zichtbaar'][0],'Andere categorie')

    def test_visual_and_direct_ordinary_policy_matches_baseline(self):
        t,m,h,r=self.begin(visual=True,rich=True)
        baseline=adapter(t.apps,False);other=Host()
        for tick in range(1,24):
            raw,schema=t.screen(tick)
            submit(m,h,raw,schema);submit(baseline,other,raw,schema)
            self.assertEqual(h.payload,other.payload)
            self.assertFalse(m.evidence_ledger.known)
        # Non-evidence navigation continues to use the original policy.
        t,m,h,r=self.begin()
        baseline=adapter(t.apps,False);other=Host()
        for tick in range(1,12):
            raw,schema=t.screen(tick)
            raw.pop('resultaatcontrole')
            submit(m,h,raw,schema);submit(baseline,other,raw,schema)
            self.assertEqual(h.payload,other.payload)
            self.assertFalse(m.evidence_ledger.known)

    def test_unknown_nested_fact_never_elided(self):
        t,m,h,r=self.begin()
        for tick in range(1,12):self.frame(t,m,h,r,tick)
        raw,schema=t.screen(12)
        raw['resultaatcontrole']['waarnemingen']['3']['unknown_detail']={'nested':True}
        submit(m,h,raw,schema)
        self.assertEqual(h.payload['resultaatcontrole'],raw['resultaatcontrole'])
        self.assertFalse(m.evidence_ledger.known)

    def test_new_model_turn_clears_previous_evidence(self):
        t,m,h,r=self.begin()
        for tick in range(1,10):self.frame(t,m,h,r,tick)
        raw,schema=t.screen(10)
        submit(m,h,raw,schema,final=True)
        self.assertFalse(m.evidence_ledger.known)
        self.assertIsNone(m.turn)
        h.turn=None
        raw,schema=t.screen(11)
        submit(m,h,raw,schema)
        self.assertEqual(h.payload['resultaatcontrole'],raw['resultaatcontrole'])

    def test_same_adapter_different_binding_resends_full(self):
        t,m,h,r=self.begin()
        for tick in range(1,12):self.frame(t,m,h,r,tick)
        t.goal+=' Een gecorrigeerde opdracht.'
        raw,schema=t.screen(12)
        submit(m,h,raw,schema)
        self.assertEqual(h.payload['resultaatcontrole'],raw['resultaatcontrole'])
        self.assertEqual(h.payload['doel'],raw['doel'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('--benchmark',action='store_true')
    parser.add_argument('--delta',action='store_true')
    args=parser.parse_args()
    sys.path.insert(0,str(args.root.resolve()/'termux'))
    import android_runtime as rt
    import live_brain as live
    import live_objectives as objectives
    import live_route as route
    import live_progress as progress
    if args.benchmark:print(json.dumps([replay(name,args.delta) for name in CASES]))
    else:unittest.main(argv=[sys.argv[0]],verbosity=2)
