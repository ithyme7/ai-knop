import tempfile
import unittest
from pathlib import Path
from learned_routes.storage import Store,StorageUnavailable

class SchemaTests(unittest.TestCase):
    def test_unknown_objects_and_index_rejected_on_restart(self):
        for statement in ('CREATE TABLE unexpected (x TEXT)','CREATE VIEW unexpected AS SELECT * FROM routes',
                          'DROP INDEX route_age','ALTER TABLE routes ADD COLUMN arbitrary TEXT',
                          'CREATE TRIGGER unexpected AFTER INSERT ON routes BEGIN SELECT 1; END'):
            with tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp)/'routes.db';s=Store(path);s.db.execute(statement);s.close()
                with self.assertRaises(StorageUnavailable):Store(path)

    def test_shared_directory_rejected_even_for_private_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);folder.chmod(0o755)
            path=folder/'routes.db'
            with self.assertRaises(StorageUnavailable):Store(path)
            self.assertFalse(path.exists())
