import tempfile
import unittest
from pathlib import Path
from adaptive_routes.storage import SegmentStore
from .common import SCOPE,NOW,segments,train

class ContentionTests(unittest.TestCase):
    def test_busy_writer_returns_failure_without_partial_store(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'r.db';one=SegmentStore(path);two=SegmentStore(path)
            try:
                self.assertEqual(two.db.execute('PRAGMA busy_timeout').fetchone()[0],50)
                lease=two.lease()
                with one.atomic():
                    self.assertFalse(two.save_batch(SCOPE,segments(),NOW,lease))
                    self.assertFalse(two.invalidate(False))
                    self.assertIsNone(two.lease())
                self.assertEqual(one.db.execute('SELECT count(*) FROM segments').fetchone()[0],0)
            finally:two.close();one.close()
