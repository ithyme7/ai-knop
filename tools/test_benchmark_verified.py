"""Metrics regressions; no login or model connection."""
from benchmark_verified import valid_comparison,summarize,cases

def row(**overrides):
    return dict(dict(success=True,completed=2,attempts=2,models=['example'],duration_ms=90,
                     model_wait_ms=70,local_actions=1),**overrides)

assert valid_comparison([row(),row()],True,'example')
assert not valid_comparison([row(),row(completed=0,success=False)],True)
assert not valid_comparison([row(),row(completed=0)],False)
assert not valid_comparison([row(),row(models=['other'])],True)
assert not valid_comparison([row(models=[])],True)
assert not valid_comparison([],False)
metrics=summarize([row(),row(success=False,duration_ms=1000,completed=0)])
assert metrics['n']==2 and metrics['passed']==1 and metrics['errors']==1
assert metrics['median_ms']==545 and metrics['p95_ms']==1000
assert len([c for c in cases() if not c['control']])==8
assert len([c for c in cases() if c['control']])==2
print('OK paired metrics retain failures, reject missing model rounds and require matching model IDs')
