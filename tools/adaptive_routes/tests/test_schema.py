import sqlite3
import tempfile
import unittest
from pathlib import Path
from adaptive_routes.storage import SegmentStore
from learned_routes.storage import StorageUnavailable
from .common import train

class SchemaTests(unittest.TestCase):
    def test_database_rejects_text_and_invalid_sentinels(self):
        s=SegmentStore();self.addCleanup(s.close);train(s)
        for statement in ("UPDATE segments SET app='private label'",'UPDATE segments SET witnesses=256',
                          'UPDATE segments SET marker1=0','UPDATE segments SET last=0,third=2,marker2=2'):
            with self.assertRaises(sqlite3.IntegrityError):s.db.execute(statement)

    def test_restart_rejects_altered_index_and_constraint_fingerprint(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'r.db';s=SegmentStore(path);train(s);s.db.execute('DROP INDEX segment_age');s.db.execute('CREATE INDEX segment_age ON segments(witnesses)');s.close()
            with self.assertRaises(StorageUnavailable):SegmentStore(path)
