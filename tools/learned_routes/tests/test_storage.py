import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from learned_routes.scope import Scope
from learned_routes.storage import Store, StorageUnavailable, WEEK, CAP
from learned_routes.vocabulary import Nav
from .common import SCOPE,NOW,frames,route,train

class StorageTests(unittest.TestCase):
    def setUp(self):
        self.store=Store();self.addCleanup(self.store.close)
        self.r=route();self.epoch=self.store.lease()

    def lookup(self, scope=SCOPE, now=NOW):
        return self.store.lookup(scope,self.r.source,now,self.epoch)

    def test_empty_then_learned_and_scope(self):
        self.assertEqual(self.lookup(),())
        self.assertTrue(train(self.store))
        self.assertEqual(self.lookup(),(self.r,))
        for scope in (Scope(2,1,1), Scope(1,2,1), Scope(1,1,2),None):
            self.assertEqual(self.lookup(scope),())
        self.assertFalse(train(self.store,success=False))

    def test_expiry_and_clock_rollback(self):
        self.assertTrue(train(self.store))
        self.assertEqual(self.lookup(now=NOW-1),())
        self.assertEqual(self.lookup(now=NOW+WEEK-1),(self.r,))
        self.assertEqual(self.lookup(now=NOW+WEEK),())
        self.assertTrue(self.store.expire(NOW+WEEK))
        self.assertEqual(self.store.db.execute('SELECT count(*) FROM routes').fetchone()[0],0)

    def test_clear_and_disable_revoke_leases(self):
        self.assertTrue(train(self.store));self.assertTrue(self.store.invalidate())
        self.assertEqual(self.lookup(),())
        self.assertFalse(self.store.save(SCOPE,self.r,NOW,self.epoch))
        self.assertTrue(self.store.invalidate(False));self.assertIsNone(self.store.lease())
        self.assertFalse(train(self.store))
        self.assertTrue(self.store.invalidate(True));self.assertNotEqual(self.store.lease(),self.epoch)
        self.assertTrue(train(self.store))

    def test_cap_and_idempotent_save(self):
        for i in range(CAP+10):
            self.assertTrue(self.store.save(Scope(i+1,1,1),self.r,NOW+i,self.epoch))
        self.assertEqual(self.store.db.execute('SELECT count(*) FROM routes').fetchone()[0],CAP)
        self.assertFalse(self.lookup(now=NOW+CAP+10))
        self.assertTrue(self.store.save(Scope(CAP+10,1,1),self.r,NOW+CAP+9,self.epoch))
        self.assertEqual(self.store.db.execute('SELECT count(*) FROM routes').fetchone()[0],CAP)

    def test_corruption_and_overfull_source_fail_closed(self):
        self.assertTrue(train(self.store))
        self.store.db.execute('UPDATE routes SET marker=999')
        self.assertEqual(self.lookup(),())
        self.store.db.execute('DELETE FROM routes')
        for branch in list(Nav)[1:]:
            if branch in (Nav.HELP,Nav.COLLECTIONS):continue
            self.store.save(SCOPE,route(branch=branch),NOW,self.epoch)
        self.assertEqual(self.lookup(),())

    def test_failed_erase_fails_closed(self):
        self.assertTrue(train(self.store))
        self.store.db.execute("CREATE TRIGGER broken BEFORE DELETE ON routes BEGIN SELECT RAISE(ABORT,'broken'); END")
        self.assertFalse(self.store.invalidate(False))
        self.assertIsNone(self.store.lease())
        self.assertFalse(self.lookup())
        self.assertFalse(self.store.save(SCOPE,self.r,NOW,self.epoch))


class DiskTests(unittest.TestCase):
    def test_restart_and_private_numeric_storage(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'routes.db'
            s=Store(path);self.assertTrue(train(s));s.close()
            self.assertEqual(path.stat().st_mode & 0o777,0o600)
            s=Store(path)
            try:
                self.assertEqual(s.lookup(SCOPE,route().source,NOW,s.lease()),(route(),))
                values=s.db.execute('SELECT * FROM routes').fetchall()
                self.assertTrue(all(type(v) is int for row in values for v in row))
                for forbidden in (b'Menu',b'Bibliotheek',b'Collecties',b'Help',b'window',b'goal'):
                    self.assertNotIn(forbidden,path.read_bytes())
                self.assertTrue(s.invalidate(False))
            finally:s.close()
            s=Store(path)
            try:self.assertIsNone(s.lease())
            finally:s.close()

    def test_nonprivate_corrupt_unrecognized_schema(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'routes.db';path.write_bytes(b'broken');path.chmod(0o600)
            with self.assertRaises(StorageUnavailable):Store(path)
            self.assertEqual(path.read_bytes(),b'broken')
            path.unlink();s=Store(path);s.db.execute('PRAGMA user_version=9');s.close()
            with self.assertRaises(StorageUnavailable):Store(path)
            path.chmod(0o644)
            with self.assertRaises(StorageUnavailable):Store(path)
            link=Path(tmp)/'link';link.symlink_to(path)
            with self.assertRaises(StorageUnavailable):Store(link)
