"""Atomic numeric-only SQLite store. Untrusted database rows fail closed."""
from contextlib import contextmanager
import os
from pathlib import Path
import sqlite3
import threading
from .route import Route
from .scope import Scope, positive_code
from .vocabulary import valid_mask

WEEK = 7 * 86400
CAP = 64
OUTGOING = 8
SCHEMA_VERSION = 1


class StorageUnavailable(RuntimeError):
    pass


def private_file(path):
    # The integration must supply an app-private directory (no shared storage).
    # Reject symlinks, non-regular files and group/world-accessible files.
    import stat
    path = Path(path)
    directory = path.parent.lstat()
    if (not stat.S_ISDIR(directory.st_mode) or directory.st_mode & 0o077
            or directory.st_uid != os.getuid()):
        raise StorageUnavailable('non-private route directory')
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        os.close(fd)
    except FileExistsError:
        pass
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_mode & 0o077 or info.st_uid != os.getuid():
        raise StorageUnavailable('non-private route store')
    return str(path)


class Store:
    def __init__(self, path=':memory:'):
        self.lock = threading.RLock()
        self.db = None
        self.faulted = False
        try:
            self.db = sqlite3.connect(path if path == ':memory:' else private_file(path),
                                      isolation_level=None, check_same_thread=False)
            self.db.execute('PRAGMA secure_delete=ON')
            self.db.execute('PRAGMA trusted_schema=OFF')
            with self.atomic():
                version = self.db.execute('PRAGMA user_version').fetchone()[0]
                if version == 0:
                    if self.db.execute("SELECT 1 FROM sqlite_master WHERE type='table'").fetchone():
                        raise StorageUnavailable('unknown route schema')
                    self.db.execute('CREATE TABLE control (id INTEGER PRIMARY KEY CHECK(id=1), enabled INTEGER NOT NULL CHECK(enabled IN (0,1)), epoch INTEGER NOT NULL CHECK(epoch>0))')
                    self.db.execute('INSERT INTO control VALUES(1,1,1)')
                    self.db.execute('''CREATE TABLE routes (
                      app INTEGER NOT NULL, profile INTEGER NOT NULL, version INTEGER NOT NULL,
                      source INTEGER NOT NULL, first INTEGER NOT NULL, middle INTEGER NOT NULL,
                      second INTEGER NOT NULL, last INTEGER NOT NULL, third INTEGER NOT NULL,
                      marker INTEGER NOT NULL, confirmed INTEGER NOT NULL,
                      PRIMARY KEY(app,profile,version,source,first,middle,second,last,third,marker)
                    ) WITHOUT ROWID''')
                    self.db.execute('CREATE INDEX route_age ON routes(confirmed)')
                    self.db.execute('PRAGMA user_version=1')
                elif version != SCHEMA_VERSION:
                    raise StorageUnavailable('unknown route schema')
                self._validate_schema()
                self._control()
        except (sqlite3.Error, OSError, StorageUnavailable) as exc:
            if self.db is not None:
                self.db.close()
            raise StorageUnavailable('route store unavailable') from None

    def _validate_schema(self):
        objects = set(self.db.execute("SELECT type,name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'"))
        expected = {('table','routes'),('table','control'),('index','route_age')}
        if objects != expected:
            raise StorageUnavailable('unexpected route schema')
        route_fields = ('app','profile','version','source','first','middle','second','last','third','marker','confirmed')
        for table, names in [('routes',route_fields),('control',('id','enabled','epoch'))]:
            columns = self.db.execute('PRAGMA table_info('+table+')').fetchall()
            if tuple(row[1] for row in columns) != names or any(row[2] != 'INTEGER' for row in columns):
                raise StorageUnavailable('unexpected route fields')
        columns = self.db.execute('PRAGMA table_info(routes)').fetchall()
        if tuple(row[5] for row in columns) != (*range(1,11),0):
            raise StorageUnavailable('unexpected route index')
        if self.db.execute('PRAGMA quick_check(1)').fetchone() != ('ok',):
            raise StorageUnavailable('damaged route store')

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
            self.db.close()

    def _control(self):
        row = self.db.execute('SELECT enabled,epoch FROM control WHERE id=1').fetchone()
        if row is None or row[0] not in (0, 1) or not positive_code(row[1]):
            raise StorageUnavailable('invalid control state')
        return row

    def lease(self):
        if self.faulted:
            return None
        try:
            with self.lock:
                enabled, epoch = self._control()
                return epoch if enabled else None
        except (sqlite3.Error, StorageUnavailable):
            return None

    def _valid(self, epoch):
        enabled, current = self._control()
        return not self.faulted and enabled == 1 and type(epoch) is int and epoch == current

    def invalidate(self, enabled=None):
        """Clear data and revoke all in-flight leases, even if already empty."""
        if enabled is not None and type(enabled) is not bool:
            raise ValueError('invalid setting')
        try:
            with self.atomic():
                old, epoch = self._control()
                if not positive_code(epoch + 1):
                    raise StorageUnavailable('lease exhausted')
                self.db.execute('UPDATE control SET enabled=?,epoch=? WHERE id=1',
                                (old if enabled is None else int(enabled), epoch + 1))
                self.db.execute('DELETE FROM routes')
            return True
        except (sqlite3.Error, StorageUnavailable):
            # A failed erase/disable must not leave the live process using
            # the previous lease. Recovery requires operator intervention.
            self.faulted = True
            return False

    def _purge(self, now):
        self.db.execute('DELETE FROM routes WHERE confirmed<=? OR confirmed>?', (now-WEEK, now))

    def _cap(self):
        self.db.execute('''DELETE FROM routes WHERE (app,profile,version,source,first,middle,second,last,third,marker) IN
            (SELECT app,profile,version,source,first,middle,second,last,third,marker FROM routes
             ORDER BY confirmed DESC,app,profile,version,source,first,middle,second,last,third,marker LIMIT -1 OFFSET ?)''', (CAP,))

    def save(self, scope, route, now, epoch):
        if type(scope) is not Scope or type(route) is not Route or not positive_code(now):
            return False
        try:
            with self.atomic():
                if not self._valid(epoch):
                    return False
                self._purge(now)
                self.db.execute('''INSERT INTO routes VALUES(?,?,?,?,?,?,?,?,?,?,?)
                    ON CONFLICT DO UPDATE SET confirmed=max(confirmed,excluded.confirmed)''',
                    (*scope.key, *route.values(), now))
                self._cap()
            return True
        except (sqlite3.Error, StorageUnavailable):
            return False

    def lookup(self, scope, source, now, epoch):
        if type(scope) is not Scope or not valid_mask(source) or not positive_code(now):
            return ()
        try:
            # Range constraints hit the primary key prefix, not every route.
            with self.lock:
                if not self._valid(epoch):
                    return ()
                rows = self.db.execute('''SELECT source,first,middle,second,last,third,marker FROM routes
                    WHERE app=? AND profile=? AND version=? AND source=? AND confirmed>? AND confirmed<=?
                    ORDER BY first,middle,second,last,third,marker LIMIT ?''',
                    (*scope.key, source, now-WEEK, now, OUTGOING+1)).fetchall()
            if len(rows) > OUTGOING:
                return ()
            return tuple(Route.decode(row) for row in rows)
        except (sqlite3.Error, StorageUnavailable, ValueError):
            return ()

    def expire(self, now):
        if not positive_code(now):
            return False
        try:
            with self.atomic():
                self._purge(now)
            return True
        except sqlite3.Error:
            return False
