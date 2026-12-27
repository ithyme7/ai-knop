"""Deterministic bounded ranking; never infer or persist the user's goal."""
from .storage import Entry
from learned_routes.storage import OUTGOING
from learned_routes.vocabulary import Nav


def rank(entries,target=None):
    if type(entries) is not tuple or not 1<=len(entries)<=OUTGOING or any(type(e) is not Entry for e in entries):return ()
    if len({e.segment for e in entries})!=len(entries) or len({e.segment.source for e in entries})!=1:return ()
    # Optional exact structural destination from a trusted objective parser.
    # It is never stored, and cannot authorize a route or waive observation gates.
    if target is not None:
        if type(target) is not Nav:return ()
        entries=tuple(e for e in entries if target in e.segment.actions[1:])
    # A two-action prefix remains explicitly selectable from a longer path.
    # Suppress it as a separate slot to keep room for another useful branch.
    maximal=[e for e in entries if not any(e.segment.prefix_of(other.segment) for other in entries)]
    return tuple(sorted(maximal,key=lambda e:(-e.witnesses,-e.segment.length,-e.confirmed,e.segment.values())))
