import unittest
from dataclasses import replace
from learned_routes.journal import Journal, Executed, Outcome
from learned_routes.vocabulary import Nav
from .common import frames, route, A, B, C


class JournalTests(unittest.TestCase):
    def setUp(self):
        self.screens=frames(); self.token=object(); self.j=Journal(self.screens[0],self.token)

    def run_path(self):
        for i,action in enumerate((A,B,C)):
            self.assertTrue(self.j.executed(Executed(i+1,action,True,self.screens[0].generation)))
            self.assertTrue(self.j.observe(self.screens[i+1]))

    def test_independent_outcome_releases_and_consumes_route(self):
        self.run_path(); proof=Outcome(self.token,4,True,(1,2,3))
        self.assertEqual(self.j.finish(proof),route())
        self.assertIsNone(self.j.finish(proof))

    def test_wrong_outcome_never_releases(self):
        for proof in (Outcome(object(),4,True,(1,2,3)),Outcome(self.token,4,False,(1,2,3)),
                      Outcome(self.token,3,True,(1,2,3)),Outcome(self.token,4,True,(1,3)),
                      Outcome(self.token,4,True,(True,2,3))):
            self.j=Journal(self.screens[0],self.token); self.run_path()
            self.assertIsNone(self.j.finish(proof))

    def test_receipt_must_be_executed_and_fresh(self):
        for receipt in (Executed(1,A,False,self.screens[0].generation),Executed(2,A,True,self.screens[0].generation),Executed(1,C,True,self.screens[0].generation),Executed(True,A,True,self.screens[0].generation)):
            self.j=Journal(self.screens[0],self.token)
            self.assertFalse(self.j.executed(receipt))
            self.assertFalse(self.j.observe(self.screens[1]))
        self.j=Journal(self.screens[0],self.token)
        self.assertFalse(self.j.observe(self.screens[1]))

    def test_duplicate_receipt_abandons(self):
        event=Executed(1,A,True,self.screens[0].generation)
        self.assertTrue(self.j.executed(event))
        self.assertFalse(self.j.executed(event))
        self.assertFalse(self.j.observe(self.screens[1]))

    def test_unchanged_or_backtracked_screens_abandon(self):
        self.j.executed(Executed(1,A,True,self.screens[0].generation))
        self.assertFalse(self.j.observe(replace(self.screens[0],tick=2)))
        self.j=Journal(self.screens[0],self.token)
        self.j.executed(Executed(1,A,True,self.screens[0].generation));self.j.observe(self.screens[1])
        self.j.executed(Executed(2,B,True,self.screens[0].generation))
        self.assertFalse(self.j.observe(replace(self.screens[0],tick=3)))

    def test_early_result_not_a_full_route(self):
        self.j.executed(Executed(1,A,True,self.screens[0].generation))
        self.assertFalse(self.j.observe(replace(self.screens[3],tick=2)))
        self.assertIsNone(self.j.finish(Outcome(self.token,2,True,(1,))))
