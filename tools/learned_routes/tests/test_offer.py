import unittest
import json
from learned_routes.offer import Offer, BUDGET, INSTRUCTION, compact
from learned_routes.vocabulary import Nav
from .common import route,A,B,C

class OfferTests(unittest.TestCase):
    def test_bounded_and_no_private_scope(self):
        choices=[route(branch=b) for b in (B,Nav.EXPLORE,Nav.DISCOVER)]
        offer=Offer.build(choices)
        self.assertEqual(len(offer.entries),2)
        self.assertLessEqual(len(offer.summary()),BUDGET)
        self.assertEqual(offer.schema()['enum'],['','pad1','pad2','pad1+pad2'])
        self.assertEqual(offer.wire_bytes(),len(compact(offer.payload()))+len(compact({'menupad':offer.schema()})))
        self.assertEqual(json.loads(offer.summary())['pad1'],['Menu','Bibliotheek','Collecties'])
        self.assertEqual(offer.select('pad2',A),choices[1])
        self.assertEqual(offer.selected_paths('pad1+pad2',A),tuple(choices[:2]))
        self.assertEqual(offer.selected_paths('pad1+pad2',B),())
        for code, action in (('',A),('pad3',A),('pad1',C),('pad1',int(A)),(True,A)):
            self.assertIsNone(offer.select(code,action))
        for key in ('scope','app','profile','version','window','tick','confirmed'):
            self.assertNotIn(key,offer.summary().decode())
        self.assertEqual(Offer.build([]).wire_bytes(),0)
