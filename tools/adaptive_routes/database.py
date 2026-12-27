"""Private SQLite transactions and revocable leases for the adaptive candidate."""
from contextlib import contextmanager
import sqlite3
import threading
from learned_routes.scope import positive_code
from learned_routes.storage import private_file,StorageUnavailable


BUSY_SECONDS=0.05
CONTROL_SQL='CREATE TABLE control (id INTEGER PRIMARY KEY CHECK(id=1),enabled INTEGER NOT NULL CHECK(enabled IN (0,1)),epoch INTEGER NOT NULL CHECK(epoch>0))'


class PrivateDatabase:
    def __init__(self,path,version,create,validate):
        self.lock=threading.RLock()
        self.db=None
        self.faulted=False
        try:
            self.db=sqlite3.connect(path if path==':memory:' else private_file(path),isolation_level=None,check_same_thread=False,timeout=BUSY_SECONDS)
            self.db.execute('PRAGMA secure_delete=ON')
            self.db.execute('PRAGMA trusted_schema=OFF')
            with self.atomic():
                current=self.db.execute('PRAGMA user_version').fetchone()[0]
                if current==0:
                    if self.db.execute('SELECT 1 FROM sqlite_master').fetchone():raise StorageUnavailable('nonempty unknown schema')
                    self.db.execute(CONTROL_SQL)
                    self.db.execute('INSERT INTO control VALUES(1,1,1)')
                    create(self.db)
                    self.db.execute('PRAGMA user_version='+str(version))
                elif current!=version:raise StorageUnavailable('incompatible schema')
                row=self.db.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='control'").fetchone()
                if row!=(CONTROL_SQL,):raise StorageUnavailable('unexpected control constraints')
                validate(self.db)
                self._control()
                if self.db.execute('PRAGMA quick_check(1)').fetchone()!=('ok',):raise StorageUnavailable('damaged database')
        except (sqlite3.Error,OSError,StorageUnavailable):
            if self.db is not None:self.db.close()
            raise StorageUnavailable('adaptive route store unavailable') from None

    @contextmanager
    def atomic(self):
        with self.lock:
            self.db.execute('BEGIN IMMEDIATE')
            try:
                yield
                self.db.execute('COMMIT')
            except BaseException:
                self.db.execute('ROLLBACK')
                raise

    def close(self):
        with self.lock:
            self.faulted=True
            self.db.close()

    def _control(self):
        rows=self.db.execute('SELECT id,enabled,epoch FROM control LIMIT 2').fetchall()
        if (len(rows)!=1 or rows[0][0]!=1 or type(rows[0][1]) is not int or rows[0][1] not in (0,1)
                or not positive_code(rows[0][2])):raise StorageUnavailable('damaged lease state')
        return rows[0][1:]

    def lease(self):
        with self.lock:
            try:
                if self.faulted:return None
                enabled,epoch=self._control()
                return epoch if enabled else None
            except (sqlite3.Error,StorageUnavailable):return None

    def valid(self,epoch):
        return type(epoch) is int and epoch==self.lease()

    def invalidate(self,enabled=None):
        if enabled is not None and type(enabled) is not bool:raise ValueError('invalid setting')
        with self.lock:
            try:
                with self.atomic():
                    old,epoch=self._control()
                    if not positive_code(epoch+1):raise StorageUnavailable('lease exhausted')
                    self.db.execute('UPDATE control SET enabled=?,epoch=? WHERE id=1', (old if enabled is None else int(enabled),epoch+1))
                    self.db.execute('DELETE FROM segments')
                return True
            except (sqlite3.Error,StorageUnavailable):
                self.faulted=True
                return False
