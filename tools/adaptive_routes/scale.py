"""Actual adaptive indexed lookup stress: unrelated rows deliberately bypass quota."""
from pathlib import Path
import tempfile
import time
from learned_routes.metrics import percentile
from .storage import SegmentStore
from .experiment import play,NOW
from .scenarios import training


def scale(count=100000,repeats=1000):
    with tempfile.TemporaryDirectory() as folder:
        path=Path(folder)/'stress.db';store=SegmentStore(path)
        try:
            task=training()[0];assert play(task,store,arm='adaptive',learn=True).learned
            from learned_routes.vocabulary import mask
            src=mask((task.path[0],*task.anchors[0]));epoch=store.lease()
            expected=store.lookup(task.scope,src,NOW,epoch)
            if not expected:raise AssertionError('missing learned segment')
            plan=' '.join(str(x) for row in store.db.execute('EXPLAIN QUERY PLAN SELECT * FROM segments WHERE app=? AND profile=? AND version=? AND source=?',(*task.scope.key,src)) for x in row)
            def measure():
                samples=[]
                for _ in range(repeats):
                    started=time.perf_counter_ns();actual=store.lookup(task.scope,src,NOW,epoch);samples.append((time.perf_counter_ns()-started)/1000)
                    if actual!=expected:raise AssertionError('lookup changed')
                return {'p50_us':round(percentile(samples,.5),2),'p95_us':round(percentile(samples,.95),2)}
            before=measure();segment=expected[0].segment
            with store.atomic():store.db.executemany('INSERT INTO segments VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',((1000+i,1,1,*segment.values(),NOW,1) for i in range(count)))
            after=measure();rows=store.db.execute('SELECT count(*) FROM segments').fetchone()[0]
            return dict(unrelated_segments=count,unrelated_transitions=segment.length*count,rows=rows,bytes=path.stat().st_size,
                        identical=True,primary_key_search='PRIMARY KEY' in plan,before=before,after=after)
        finally:store.close()
