import unittest
from learned_routes.vocabulary import Nav
from adaptive_routes.storage import Entry
from adaptive_routes.rank import rank
from adaptive_routes.offer import Offer
from adaptive_routes.chain import Chain
from .common import PATH,NOW,frames,segments

class OfferTests(unittest.TestCase):
    def test_rank_suppresses_redundant_prefix_and_prefers_witnesses(self):
        a,b,*_=segments();other=segments((PATH[0],Nav.OVERVIEW,PATH[2]))[0]
        r=rank((Entry(a,NOW,3),Entry(b,NOW,4),Entry(other,NOW-1,4)))
        self.assertEqual(tuple(e.segment for e in r),(other,a))
        self.assertNotIn(b,[e.segment for e in r])

    def test_short_choice_and_combined_alternatives_explicit(self):
        a,b,*_=segments();other=segments((PATH[0],Nav.OVERVIEW,PATH[2]))[0]
        offer=Offer.build((Entry(a,NOW,3),Entry(b,NOW,4),Entry(other,NOW,2)))
        self.assertEqual(len(offer.entries),2);self.assertLessEqual(len(offer.summary()),384)
        self.assertEqual(offer.combination(),'s1+s2');self.assertIn('s1kort',offer.schema()['enum'])
        self.assertEqual(offer.select('s1kort',PATH[0]).steps,2)
        self.assertEqual(len(offer.select('s1+s2',PATH[0]).paths),2)
        for code,action in (('s1kort',PATH[1]),('s3',PATH[0]),('',PATH[0]),(True,PATH[0])): self.assertIsNone(offer.select(code,action))
        for field in ('scope','app','profile','window','witnesses','confirmed','generation'):self.assertNotIn(field,str(offer.payload()))

    def test_short_and_group_chain_prune_after_observation(self):
        a=segments()[0];other=segments((PATH[0],Nav.OVERVIEW,PATH[2]))[0]
        offer=Offer.build((Entry(a,NOW,2),Entry(other,NOW,1)))
        short=Chain.arm(offer.select('s1kort',PATH[0]));s=frames()
        chain,state=short.advance(s[1]);self.assertEqual(state,'armed');self.assertEqual(chain.action,PATH[1]);self.assertEqual(chain.advance(s[2]),(None,'exhausted'))
        both=Chain.arm(offer.select('s1+s2',PATH[0]));other_frames=frames((PATH[0],Nav.OVERVIEW,PATH[2]))
        chain,state=both.advance(other_frames[1]);self.assertEqual(state,'armed');self.assertEqual(chain.path,other)
        self.assertEqual(len(chain.paths),1)

    def test_exact_target_ranking_resists_popular_unrelated_paths(self):
        a=segments((PATH[0],PATH[1],PATH[2]))[0]
        b=segments((PATH[0],Nav.OVERVIEW,Nav.MAP))[0]
        c=segments((PATH[0],Nav.EXPLORE,Nav.VIEW_ALL))[0]
        entries=(Entry(a,NOW,50),Entry(b,NOW,40),Entry(c,NOW,1))
        self.assertNotIn(c,[p for _,p in Offer.build(entries).entries])
        targeted=Offer.build(entries,Nav.VIEW_ALL)
        self.assertEqual(targeted.entries,(('s1',c),))
        self.assertEqual(Offer.build(entries,'Bekijk alles').entries,())
        self.assertEqual(Offer.build(entries,Nav.INFO).entries,())
        self.assertIsNone(targeted.select('s1',PATH[1]))

    def test_rank_rejects_mixed_sources_duplicate_and_oversized_batches(self):
        a,_,b=segments()[:3];entry=Entry(a,NOW,1)
        for malformed in ((entry,entry),(entry,Entry(b,NOW,1)),tuple(entry for _ in range(9)),[entry],(None,)):
            self.assertEqual(rank(malformed),())
