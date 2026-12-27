import unittest
from dataclasses import replace
from learned_routes.vocabulary import Nav,mask
from adaptive_routes.segment import Segment
from adaptive_routes.derive import derive,segment_for,MAX_BATCH,MAX_TASK_ACTIONS
from .common import PATH,MARKER,frames,segments

class SegmentTests(unittest.TestCase):
    def test_numeric_round_trip_and_prefix(self):
        long,short,*_=segments()
        self.assertEqual(long.length,3);self.assertEqual(short.length,2)
        self.assertTrue(short.prefix_of(long));self.assertFalse(long.prefix_of(short))
        for item in segments():self.assertEqual(Segment.decode(item.values()),item)
        for malformed in ((1,2),tuple(str(x) for x in long.values()),(*short.values()[:-1],1)):
            with self.assertRaises(ValueError):Segment.decode(malformed)

    def test_adjacent_markers_may_change_but_both_must_be_witnessed(self):
        a,b,c=PATH[:3];m=Nav.HELP;n=Nav.INFO
        rows=((mask((a,m)),a),(mask((b,m,n)),b),(mask((c,n)),c))
        result=segment_for(rows)
        self.assertEqual(result.markers,(m,n))
        self.assertIsNone(segment_for((rows[0],rows[1],(mask((c,Nav.INFORMATION)),c))))

    def test_reject_repeated_shape_marker_action_and_visible_future(self):
        long=segments()[0]
        for altered in (dict(shapes=(long.shapes[0],long.shapes[0],long.shapes[2])),
                        dict(markers=(long.actions[0],long.markers[1])),
                        dict(actions=(long.actions[0],long.actions[0],long.actions[2])),
                        dict(shapes=(long.shapes[0]|(1<<(int(long.actions[1])-1)),*long.shapes[1:])),
                        dict(markers=(Nav.INFO,Nav.INFO))):
            with self.assertRaises(ValueError):replace(long,**altered)

    def test_all_segments_are_contiguous_and_bounded(self):
        path=tuple(a for a in Nav if a!=MARKER)[:MAX_TASK_ACTIONS]
        result=segments(path)
        self.assertEqual(len(result),MAX_BATCH)
        for segment in result:
            self.assertTrue(any(segment.actions==path[i:i+segment.length] for i in range(len(path))))
        self.assertEqual(segments(path+(Nav.MORE,)),())
        self.assertEqual(segments(path[:1]),())
        self.assertEqual(len(segments(path[:2])),1)

    def test_malformed_learning_rows_rejected_without_exception(self):
        for rows in (None,[],((0,PATH[0]),(1,PATH[1])),((True,PATH[0]),(2,PATH[1])),((2,'text'),(8,PATH[1])),((2,),)):
            self.assertEqual(derive(rows),());self.assertIsNone(segment_for(rows))
        with self.assertRaises(ValueError):Segment(None,(),())
