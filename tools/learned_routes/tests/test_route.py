import unittest
from dataclasses import replace
from learned_routes.route import Route
from learned_routes.vocabulary import Nav
from .common import route

class RouteTests(unittest.TestCase):
    def test_numeric_round_trip(self):
        r=route(); self.assertEqual(Route.decode(r.values()),r)
        for change in (dict(marker=r.first),dict(middle=r.source),dict(second=r.first),
                       dict(last=0),dict(third=1),dict(source=True)):
            with self.assertRaises(ValueError): replace(r,**change)
        for bad in ((1,2),tuple(str(x) for x in r.values()),(True,*r.values()[1:])):
            with self.assertRaises(ValueError):Route.decode(bad)

    def test_no_stitching_without_common_marker(self):
        r=route()
        rows=((r.source,r.first),(r.middle,r.second),(r.last ^ (1<<(int(r.marker)-1)),r.third))
        self.assertIsNone(Route.from_rows(rows))
