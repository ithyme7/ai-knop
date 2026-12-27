"""Reconcile observed synthetic peer frames against categorical native writes.

The single-slot file link can legitimately be overwritten by STOP before a
host polling loop sees the old frame. A STOP ack never answers that old
request. Accept at most two skipped sequences only on the explicit STOP
trial and only if a later independent native audit accounts for every one.
No other sequence gap, missing task, or unknown privacy flag is accepted.
"""
FLAGS=('contains_privacy_marker','contains_fact_marker','contains_images')
CONTROLS=('stop','bye','availability')
def stop_gap(previous,sequence,kind,allow):
    if sequence==previous+1:return []
    if allow and kind=='stop' and 1<=sequence-previous-1<=2 and previous>0:
        return list(range(previous+1,sequence))
    raise ValueError(f'lost or reordered fixture request: prior={previous}, current={sequence}, kind={kind}')
def reconcile(events,wire,pressed,stop_trial,requests):
    native={e['sequence']:e for e in events}
    if len(native)!=len(events):raise AssertionError('duplicate native sequence')
    observed={w['sequence']:w for w in wire}
    if len(observed)!=len(wire):raise AssertionError('duplicate host sequence')
    missing=set()
    for w in wire:
        e=native.get(w['sequence'])
        if e is None:
            if w['kind'] not in CONTROLS:raise AssertionError('task written outside native audit')
        elif e['kind']!=w['kind'] or any(type(e.get(k)) is not bool or e[k]!=w[k] for k in FLAGS):
            raise AssertionError('observed/native classification mismatch')
        skipped=w.get('skipped_sequences',[])
        if not skipped:continue
        if not stop_trial or pressed is None or w['kind']!='stop' or e is None or len(skipped)>2:
            raise AssertionError('unbound STOP gap')
        if skipped!=list(range(w['sequence']-len(skipped),w['sequence'])):
            raise AssertionError('noncontiguous STOP gap')
        for seq in skipped:
            old=native.get(seq)
            if seq in observed or seq in missing or old is None:
                raise AssertionError('unaccounted skipped native write')
            if old['kind'] not in (*requests,'stop') or old['after_submission_ns']>=e['after_submission_ns']:
                raise AssertionError('unexpected skipped write')
            if old['kind'] in requests and old['after_submission_ns']>=pressed:
                raise AssertionError('post-STOP skipped task')
            missing.add(seq)
    if set(native)-set(observed)!=missing:
        raise AssertionError('lost native write not accounted for by STOP')
    if missing and not stop_trial:raise AssertionError('unexpected missing native write')
    if any(type(e.get(k)) is not bool for e in events for k in FLAGS):
        raise AssertionError('missing native privacy classification')
    if any(e['kind'] not in (*requests,*CONTROLS) for e in events):
        raise AssertionError('unknown native wire kind')
    after=[e for e in events if pressed is not None and e['after_submission_ns']>=pressed and e['kind'] in requests]
    return dict(skipped_sequences=sorted(missing),post_stop_task_requests=len(after),
        emitted_decisions=sum(e['kind']=='step' for e in events),
        emitted_planners=sum(e['kind'] in ('assistant','advice','chat') for e in events),
        privacy_marker=any(e['contains_privacy_marker'] for e in events),
        fact_marker=any(e['contains_fact_marker'] for e in events),
        images=any(e['contains_images'] for e in events))
