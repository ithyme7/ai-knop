"""Atomic storage of whole witnessed segments; no free-text or task identifiers."""
from dataclasses import dataclass
import sqlite3
from learned_routes.scope import Scope,positive_code
from learned_routes.storage import StorageUnavailable,WEEK,CAP,OUTGOING
from learned_routes.vocabulary import valid_mask,MAX_MASK,Nav
from .database import PrivateDatabase
from .derive import MAX_BATCH
from .segment import Segment

SCHEMA_VERSION=2
HIT_CAP=255
PER_APP_PROFILE_CAP=24
KEY=('app','profile','version','source','first','middle','second','last','third','marker1','marker2')
FIELDS=(*KEY,'confirmed','witnesses')
KEY_SQL=','.join(KEY)


@dataclass(frozen=True)
class Entry:
    segment: Segment
    confirmed: int
    witnesses: int

    def __post_init__(self):
        if (type(self.segment) is not Segment or not positive_code(self.confirmed)
                or type(self.witnesses) is not int or not 1<=self.witnesses<=HIT_CAP):
            raise ValueError('invalid witnessed row')


def table_sql():
    bounds={name:(1,(1<<63)-1) for name in ('app','profile','version','confirmed')}
    bounds.update(source=(1,MAX_MASK),middle=(1,MAX_MASK),last=(0,MAX_MASK),first=(1,len(Nav)),
                  second=(1,len(Nav)),third=(0,len(Nav)),marker1=(1,len(Nav)),marker2=(0,len(Nav)),witnesses=(1,HIT_CAP))
    fields=','.join(f"{name} INTEGER NOT NULL CHECK(typeof({name})='integer' AND {name} BETWEEN {bounds[name][0]} AND {bounds[name][1]})" for name in FIELDS)
    return (f'CREATE TABLE segments ({fields}, CHECK((last=0 AND third=0 AND marker2=0) OR '
            f'(last>0 AND third>0 AND marker2>0)), PRIMARY KEY({KEY_SQL})) WITHOUT ROWID')

INDEX_SQL='CREATE INDEX segment_age ON segments(confirmed)'


def create(db):
    db.execute(table_sql())
    db.execute(INDEX_SQL)


def validate(db):
    if set(db.execute("SELECT type,name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'"))!={('table','segments'),('table','control'),('index','segment_age')}:
        raise StorageUnavailable('unexpected schema objects')
    sql=dict(db.execute("SELECT name,sql FROM sqlite_master WHERE name IN ('segments','segment_age')"))
    if sql!={'segments':table_sql(),'segment_age':INDEX_SQL}:raise StorageUnavailable('unexpected storage constraints')
    for table,names in [('segments',FIELDS),('control',('id','enabled','epoch'))]:
        columns=db.execute('PRAGMA table_info('+table+')').fetchall()
        if tuple(r[1] for r in columns)!=names or any(r[2]!='INTEGER' for r in columns):raise StorageUnavailable('invalid schema fields')
    keys=tuple(r[5] for r in db.execute('PRAGMA table_info(segments)'))
    if keys!=(*range(1,len(KEY)+1),0,0):raise StorageUnavailable('invalid primary key')
    if tuple(r[2] for r in db.execute('PRAGMA index_info(segment_age)'))!=('confirmed',):raise StorageUnavailable('invalid age index')


class SegmentStore(PrivateDatabase):
    def __init__(self,path=':memory:'):
        super().__init__(path,SCHEMA_VERSION,create,validate)

    def _purge(self,now):
        self.db.execute('DELETE FROM segments WHERE confirmed<=? OR confirmed>?',(now-WEEK,now))

    def expire(self,now):
        if not positive_code(now):return False
        try:
            with self.atomic():self._purge(now)
            return True
        except sqlite3.Error:return False

    def save_batch(self,scope,segments,now,epoch):
        if (type(scope) is not Scope or type(segments) is not tuple or not 1<=len(segments)<=MAX_BATCH
                or any(type(s) is not Segment for s in segments) or len(set(segments))!=len(segments)
                or not positive_code(now)):
            return False
        try:
            with self.atomic():
                if not self.valid(epoch):return False
                self._purge(now)
                self.db.executemany('INSERT INTO segments VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT DO UPDATE SET '
                    'confirmed=max(confirmed,excluded.confirmed),witnesses=min(witnesses+1,?)',
                    ((*scope.key,*segment.values(),now,1,HIT_CAP) for segment in segments))
                # One noisy app/profile cannot monopolize the entire map. The
                # quota includes old versions, while lookup still isolates versions.
                self.db.execute(f'DELETE FROM segments WHERE ({KEY_SQL}) IN (SELECT {KEY_SQL} FROM segments '
                    f'WHERE app=? AND profile=? ORDER BY confirmed DESC,witnesses DESC,{KEY_SQL} LIMIT -1 OFFSET ?)',
                    (scope.app,scope.profile,PER_APP_PROFILE_CAP))
                self.db.execute(f'DELETE FROM segments WHERE ({KEY_SQL}) IN (SELECT {KEY_SQL} FROM segments '
                    f'ORDER BY confirmed DESC,witnesses DESC,{KEY_SQL} LIMIT -1 OFFSET ?)',(CAP,))
            return True
        except (sqlite3.Error,StorageUnavailable):return False

    def lookup(self,scope,source,now,epoch):
        if type(scope) is not Scope or not valid_mask(source) or not positive_code(now):return ()
        try:
            with self.lock:
                if not self.valid(epoch):return ()
                rows=self.db.execute('SELECT source,first,middle,second,last,third,marker1,marker2,confirmed,witnesses FROM segments '
                    'WHERE app=? AND profile=? AND version=? AND source=? AND confirmed>? AND confirmed<=? '
                    'ORDER BY first,middle,second,last,third,marker1,marker2 LIMIT ?',(*scope.key,source,now-WEEK,now,OUTGOING+1)).fetchall()
            if len(rows)>OUTGOING:return ()
            return tuple(Entry(Segment.decode(row[:8]),row[8],row[9]) for row in rows)
        except (sqlite3.Error,StorageUnavailable,ValueError):return ()

    def contains(self,scope,segment,now,epoch):
        return any(e.segment==segment for e in self.lookup(scope,segment.source,now,epoch))
