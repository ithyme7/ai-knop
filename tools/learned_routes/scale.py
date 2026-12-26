"""Stress the actual lookup with unrelated complete routes beyond the live cap."""
from pathlib import Path
import tempfile
import time
from .experiment import NOW,play
from .metrics import percentile
from .scenarios import training
from .storage import Store
from .vocabulary import mask


def run_scale(count=100000,repeats=1000):
    with tempfile.TemporaryDirectory() as folder:
        path=Path(folder)/'stress.db'
        store=Store(path)
        try:
            case=training()[0];assert play(case,store,enabled=True,learn=True).learned
            source=mask((case.path[0],case.marker));epoch=store.lease()
            expected=store.lookup(case.scope,source,NOW,epoch)
            if not expected:raise AssertionError('missing learned route')
            def measure():
                samples=[]
                for _ in range(repeats):
                    started=time.perf_counter_ns()
                    actual=store.lookup(case.scope,source,NOW,epoch)
                    samples.append((time.perf_counter_ns()-started)/1000)
                    if actual!=expected:raise AssertionError('lookup changed')
                return {'p50_us':round(percentile(samples,.5),2),'p95_us':round(percentile(samples,.95),2)}
            before=measure()
            # Artificial scale fixture intentionally bypasses the production
            # 64-route cap. Each row is a structurally valid but unrelated path.
            with store.atomic():
                store.db.executemany('INSERT INTO routes VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                    ((1000+i,1,1,*expected[0].values(),NOW) for i in range(count)))
            after=measure()
            return dict(unrelated_routes=count,unrelated_transitions=3*count,rows=count+1,
                        bytes_on_disk=path.stat().st_size,before=before,after=after,
                        identical_routes=True)
        finally:store.close()
