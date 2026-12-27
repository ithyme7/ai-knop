import tempfile
import unittest
from pathlib import Path
from learned_routes.scope import Scope
from learned_routes.storage import Store,StorageUnavailable,WEEK,CAP,OUTGOING
from learned_routes.vocabulary import Nav
from adaptive_routes.storage import SegmentStore,HIT_CAP
from .common import SCOPE,NOW,PATH,segments,train

class StorageTests(unittest.TestCase):
    def setUp(self):
        self.s=SegmentStore();self.addCleanup(self.s.close);self.epoch=self.s.lease();self.items=segments()

    def lookup(self,scope=SCOPE,now=NOW):return self.s.lookup(scope,self.items[0].source,now,self.epoch)

    def test_batch_and_separate_scopes(self):
        self.assertEqual(self.lookup(),());self.assertEqual(train(self.s),len(self.items))
        self.assertEqual({e.segment for e in self.lookup()},{p for p in self.items if p.source==self.items[0].source})
        for scope in (Scope(2,1,1),Scope(1,2,1),Scope(1,1,2),None):self.assertEqual(self.lookup(scope),())
        self.assertEqual(train(self.s),len(self.items));self.assertTrue(all(e.witnesses==2 for e in self.lookup()))
        self.assertFalse(self.s.save_batch(SCOPE,(self.items[0],self.items[0]),NOW,self.epoch))

    def test_expiry_future_confirmation_and_erase(self):
        train(self.s);self.assertEqual(self.lookup(now=NOW-1),());self.assertTrue(self.lookup(now=NOW+WEEK-1))
        self.assertEqual(self.lookup(now=NOW+WEEK),());self.assertTrue(self.s.expire(NOW+WEEK))
        self.assertEqual(self.s.db.execute('SELECT count(*) FROM segments').fetchone()[0],0)
        train(self.s);self.assertTrue(self.s.invalidate(False));self.assertIsNone(self.s.lease());self.assertFalse(self.lookup())
        self.assertFalse(self.s.save_batch(SCOPE,self.items,NOW,self.epoch));self.assertTrue(self.s.invalidate(True));self.assertNotEqual(self.s.lease(),self.epoch)

    def test_cap_and_saturating_witnesses(self):
        segment=self.items[0]
        for i in range(CAP+2):self.assertTrue(self.s.save_batch(Scope(i+1,1,1),(segment,),NOW+i,self.epoch))
        self.assertEqual(self.s.db.execute('SELECT count(*) FROM segments').fetchone()[0],CAP)
        self.s.db.execute('UPDATE segments SET witnesses=?',(HIT_CAP,))
        self.assertTrue(self.s.save_batch(Scope(CAP+2,1,1),(segment,),NOW+CAP+1,self.epoch))
        row=self.s.lookup(Scope(CAP+2,1,1),segment.source,NOW+CAP+1,self.epoch)[0]
        self.assertEqual(row.witnesses,HIT_CAP)

    def test_overfull_scope_and_damaged_numeric_row_fail_closed(self):
        for label in Nav:
            if label in (PATH[0],Nav.HELP):continue
            self.s.save_batch(SCOPE,segments((PATH[0],label)),NOW,self.epoch)
        self.assertEqual(self.lookup(),())
        self.s.db.execute('DELETE FROM segments');train(self.s);self.s.db.execute('PRAGMA ignore_check_constraints=ON');self.s.db.execute('UPDATE segments SET marker1=999')
        self.assertEqual(self.lookup(),())

    def test_transaction_does_not_publish_partial_batch(self):
        self.s.db.execute(f"CREATE TRIGGER broken BEFORE INSERT ON segments WHEN new.source={self.items[-1].source} BEGIN SELECT RAISE(ABORT,'broken'); END")
        self.assertFalse(self.s.save_batch(SCOPE,self.items,NOW,self.epoch))
        self.assertEqual(self.s.db.execute('SELECT count(*) FROM segments').fetchone()[0],0)

class DiskTests(unittest.TestCase):
    def test_restart_no_private_text_and_cross_instance_clear(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'segments.db';one=SegmentStore(path);train(one);lease=one.lease();one.close();one=SegmentStore(path);two=SegmentStore(path)
            try:
                self.assertEqual(path.stat().st_mode&0o777,0o600)
                self.assertTrue(one.lookup(SCOPE,segments()[0].source,NOW,one.lease()))
                self.assertTrue(all(type(v) is int for row in one.db.execute('SELECT * FROM segments') for v in row))
                for raw in (b'Bibliotheek',b'Menu',b'Collecties',b'generation',b'window',b'goal'):self.assertNotIn(raw,path.read_bytes())
                self.assertTrue(two.invalidate());self.assertFalse(one.save_batch(SCOPE,segments(),NOW,lease))
            finally:two.close();one.close()

    def test_wrong_schema_and_old_store_never_migrated(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'old.db';old=Store(path);old.close();before=path.read_bytes()
            with self.assertRaises(StorageUnavailable):SegmentStore(path)
            self.assertEqual(path.read_bytes(),before)
            fresh=Path(tmp)/'v2.db';s=SegmentStore(fresh);s.db.execute('CREATE TABLE unexpected (x TEXT)');s.close()
            with self.assertRaises(StorageUnavailable):SegmentStore(fresh)

class QuotaTests(unittest.TestCase):
    def test_noisy_application_does_not_evict_unrelated_scopes(self):
        from adaptive_routes.storage import PER_APP_PROFILE_CAP
        s=SegmentStore();self.addCleanup(s.close);epoch=s.lease();r=segments()[0]
        for app in range(2,5):self.assertTrue(s.save_batch(Scope(app,1,1),(r,),NOW,epoch))
        items=[segments((a,b))[0] for a in Nav for b in Nav if a!=b and Nav.HELP not in (a,b)]
        for i,item in enumerate(items[:PER_APP_PROFILE_CAP+10]):
            self.assertTrue(s.save_batch(Scope(1,1,(i%3)+1),(item,),NOW+i,epoch))
        self.assertEqual(s.db.execute('SELECT count(*) FROM segments WHERE app=1 AND profile=1').fetchone()[0],PER_APP_PROFILE_CAP)
        for app in range(2,5):self.assertTrue(s.contains(Scope(app,1,1),r,NOW+PER_APP_PROFILE_CAP+10,epoch))
