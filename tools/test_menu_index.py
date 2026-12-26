"""Fictional receipts and a scaling test for the bounded local menu index."""
import json
from pathlib import Path
import sqlite3
import statistics
import sys
import tempfile
import time
from unittest import TestCase,main

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'termux'),str(ROOT/'ai-knop/tests')]
from check_verified import Model,Verified,nav,tap
from menu_index import Index,Junction,state,hints,indexed_server,WEEK,BITS,MAX_MASK,BUDGET

def steps(branch):
    return [(('Menu','Help'),'Menu'),((branch,'Help'),branch),(('Collecties','Help'),'Collecties')]


def trained(db):
    graph=Index(db)
    for branch in ('Bibliotheek','Overzicht'):
        if not graph.accept(1,steps(branch),10,True):
            raise AssertionError("Training receipt rejected")
    return graph


class Script(Model):
    route='pad1'
    def structured(self,req,images,cancel,schema,effort='low'):
        data=json.loads(super().structured(req,images,cancel,schema,effort))
        if self.calls==1:
            if 'vooruit' in data:data['vooruit']=[]
            if self.route and 'menupaden' in req:data['na_openen']=self.route
        return json.dumps(data)


class BranchTests(TestCase):
    step=Verified.step
    fallback=Verified.fallback
    local=Verified.local
    def setUp(self):
        db=sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        self.index=trained(db)
        self.cls=indexed_server(Script,self.index,1,11)
    def start(self,cls=None,**changes):
        import live_brain as live
        from check_verified import BASE
        self.b=live.Brain(cls or self.cls)
        self.base=dict(BASE,apps=['Atlas'],goal='Lees de rubriek voor lectuur in Atlas, Thema of Taal.')
        self.base.update(changes)
        self.addCleanup(self.b.close)
        return self.step(1,[nav('Menu'),nav('Help')])
    def test_merge_and_prune(self):
        for label in ('Overzicht','Bibliotheek'):
            self.start()
            plan=self.b.server.ahead
            self.assertIsInstance(plan,Junction)
            self.assertEqual(len(plan.branches),2)
            self.local(self.step(2,[nav('Help'),nav(label)],tap('Menu')),2)
            self.assertFalse(plan.branches)
            rem=self.b.server.ahead
            self.assertEqual(len(rem.branches),1)
            self.local(self.step(3,[nav('Collecties'),nav('Help')],tap(label)),1)
            self.assertFalse(rem.branches)
            self.assertEqual(self.b.server.calls,1)
            self.assertIsNone(self.b.server.ahead)
            self.fallback(self.step(4,[nav('Help')],tap('Collecties'),seen=['Thema']))
    def test_not_automatic(self):
        class Decline(Script):route=''
        self.start(indexed_server(Decline,self.index,1,11))
        self.assertIn('menupaden',self.b.server.last_request)
        self.assertIsNone(self.b.server.ahead)
        for kwargs in (dict(lookaheadWindow=None),dict(ahead=False),dict(goal='Wacht tot de knop verschijnt.')):
            self.start(**kwargs)
            self.assertIsNone(self.b.server.ahead)
            self.assertNotIn('menupaden',self.b.server.last_request)
    def test_only_current_app_and_explicit_offer(self):
        for app in (None,False,2):
            self.start(indexed_server(Script,self.index,app,11))
            self.assertNotIn('menupaden',self.b.server.last_request)
            self.assertIsNone(self.b.server.ahead)
        self.start(apps=['Atlas','Podium'])
        self.assertNotIn('menupaden',self.b.server.last_request)
        self.assertIsNone(self.b.server.ahead)
        self.start()
        self.assertEqual(self.b.verified_counts.get('indexed'),1)
        from live_brain import InvalidObservation
        with self.assertRaises(InvalidObservation):
            self.step(2,[nav('Help'),nav('Overzicht')],tap('Menu'),apps=['Podium'])
        self.assertEqual(self.b.verified_counts['issued'],0)
    def test_avoid_skipping_evidence(self):
        self.start(goal='Lees of Overzicht of Kaart zichtbaar is in Atlas.')
        self.fallback(self.step(2,[nav('Help'),nav('Overzicht')],tap('Menu')))
        self.start()
        self.local(self.step(2,[nav('Help'),nav('Overzicht')],tap('Menu')),2)
        self.fallback(self.step(3,[nav('Collecties'),nav('Help')],tap('Overzicht'),seen=['Taal']))
    def test_wrong_state_and_switch(self):
        for names in [('Help','Verkennen'),('Menu','Help'),('Bibliotheek','Info'),
                      ('Help','Overzicht','Bibliotheek'),('Help','Overzicht','Overzicht')]:
            self.start()
            self.fallback(self.step(2,list(map(nav,names)),tap('Menu')))
        for changes in (dict(lookaheadWindow=28),dict(seen=['Taal']),dict(loading=True),dict(ahead=False)):
            self.start()
            self.fallback(self.step(2,[nav('Help'),nav('Overzicht')],tap('Menu'),**changes))
    def test_replay_and_stop(self):
        self.start()
        self.local(self.step(2,[nav('Help'),nav('Overzicht')],tap('Menu')),2)
        self.fallback(self.step(3,[nav('Collecties'),nav('Help')],tap('Bibliotheek')))
        self.start()
        self.assertIsNone(self.step(2,[nav('Help'),nav('Overzicht')],tap('Menu'),cancel=lambda:True))
        self.assertIsNone(self.b.server)
    def test_index_scope(self):
        root=state(('Help','Menu'))
        self.assertEqual(root,state(('Menu','Help')))
        self.assertFalse(state(('Help','Help')))
        self.assertFalse(state(('Menu','unknown')))
        self.assertFalse(self.index.routes(2,root,11))
        self.assertFalse(self.index.routes(1,root,10+WEEK))
        self.assertFalse(self.index.routes(1,root,9))
        expected=hints(self.index.routes(1,root,11))
        self.assertLessEqual(len(expected.encode()),BUDGET)
        self.assertFalse(self.index.accept(1,steps('Verkennen'),11,False))
        self.assertFalse(self.index.accept(1,steps('Other'),11,True))
        self.assertFalse(self.index.accept(1,steps('Menu'),11,True))
        self.assertEqual(hints(self.index.routes(1,root,11)),expected)
        self.index.forget()
        self.assertFalse(self.index.routes(1,root,11))


def scale():
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/'synthetic.sqlite'
        db=sqlite3.connect(f)
        try:
            index=trained(db)
            root=state(('Help','Menu'))
            def measure():
                samples=[]
                for _ in range(1000):
                    start=time.perf_counter_ns()
                    report=hints(index.routes(1,root,11))
                    samples.append((time.perf_counter_ns()-start)/1000)
                return report,round(statistics.median(samples),1),round(sorted(samples)[949],1)
            before=measure()
            def rows():
                total=0
                protected={root,state(('Help','Bibliotheek')),state(('Help','Overzicht')),state(('Help','Collecties'))}
                for src in range(1,MAX_MASK+1):
                    if src in protected or src.bit_count()<2:continue
                    for bit in BITS.values():
                        if bit&src:
                            dst=(src^bit)|((bit<<1)&MAX_MASK or 1)
                            if dst.bit_count()<2:continue
                            yield (1,src,bit,dst,10)
                            total+=1
                            if total==100000:return
            with db:db.executemany('INSERT INTO edge VALUES(?,?,?,?,?)',rows())
            after=measure()
            n=db.execute('SELECT count(*) FROM edge').fetchone()[0]
            assert n==100005 and before[0]==after[0]
            print(dict(edges=n,bytes_on_disk=f.stat().st_size,route_bytes=len(after[0].encode()),
                       before_us_p50_p95=before[1:],after_us_p50_p95=after[1:]))
        finally:db.close()


if __name__=='__main__':
    if sys.argv[1:]==['--scale']:scale()
    else:main()
