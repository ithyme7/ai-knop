"""Derive bounded contiguous segments from one independently verified task."""
from .segment import Segment
from learned_routes.vocabulary import Nav, includes,valid_mask

MAX_TASK_ACTIONS=12
MAX_BATCH=2*MAX_TASK_ACTIONS-3


def well_formed(rows):
    return type(rows) is tuple and all(type(r) is tuple and len(r)==2 and valid_mask(r[0]) and type(r[1]) is Nav and includes(r[0],r[1]) for r in rows)


def segment_for(rows):
    if not well_formed(rows) or len(rows) not in (2,3):return None
    shapes=tuple(s for s,_ in rows);actions=tuple(a for _,a in rows)
    markers=[]
    for first,second in zip(shapes,shapes[1:]):
        marker=next((m for m in Nav if m not in actions and includes(first,m) and includes(second,m)),None)
        if marker is None:return None
        markers.append(marker)
    try:return Segment(shapes,actions,tuple(markers))
    except ValueError:return None


def derive(rows):
    """No graph stitching: each returned path is a slice of this task only."""
    if not well_formed(rows) or not 2<=len(rows)<=MAX_TASK_ACTIONS:return ()
    if len({s for s,_ in rows})!=len(rows):return ()
    found=[]
    for i in range(len(rows)-1):
        # Prefer length three when available, then expose its independently
        # witnessed two-action prefix as a shorter candidate.
        for n in (3,2):
            if i+n>len(rows):continue
            item=segment_for(rows[i:i+n])
            if item is not None and item not in found:found.append(item)
    return tuple(found)
