import unittest
from dataclasses import replace
from learned_routes.adapter import observation
from learned_routes.scope import Scope
from learned_routes.vocabulary import Nav, mask
from .common import SCOPE, frames


class ObservationTests(unittest.TestCase):
    def test_strict_scope(self):
        for value in (0,-1,None,True,'1',2**63):
            for i in range(3):
                values=[1,1,1]; values[i]=value
                with self.assertRaises(ValueError): Scope(*values)
        self.assertNotEqual(Scope(1,1,1), Scope(1,2,1))
        self.assertNotEqual(Scope(1,1,1), Scope(2,1,1))
        self.assertNotEqual(Scope(1,1,1), Scope(1,1,2))

    def test_order_and_duplicates(self):
        root=frames()[0]
        moved=replace(root,controls=root.controls[::-1])
        self.assertEqual(root.shape,moved.shape)
        self.assertNotEqual(root.index(Nav.MENU),moved.index(Nav.MENU))
        self.assertFalse(replace(root,controls=(Nav.MENU,Nav.MENU)).shape)
        self.assertFalse(mask((1,2)))

    def test_unknown_or_non_navigation_not_stored(self):
        kwargs=dict(clean=True,evidence=False,permitted=True,pending_read=True)
        def make(rows):return observation(SCOPE,3,1,rows,**kwargs)
        self.assertTrue(make([('nav','Menu'),('nav','Help')]).shape)
        for row in [('nav','unknown private text'),('write','Help'),('nav',123),('nav','help'),('nav','Menu')]:
            result=make([('nav','Menu'),('nav','Help'),row])
            self.assertFalse(result.shape)
            self.assertNotIn('private text',repr(result))

    def test_flags_and_provenance(self):
        root=frames()[0]
        for change in (dict(window=None),dict(window=True),dict(scope=None),dict(tick=False),
                       dict(plain=False),dict(evidence=True),dict(permitted=False),dict(pending_read=False)):
            self.assertFalse(replace(root,**change).shape)
        mid=frames()[1]
        self.assertTrue(mid.next_to(root))
        for change in (dict(tick=1),dict(tick=3),dict(window=4),dict(scope=Scope(1,2,1))):
            self.assertFalse(replace(mid,**change).next_to(root))
