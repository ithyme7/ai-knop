"""Deterministic bounded ranking; never infer or persist the user's goal."""
from .storage import Entry


def rank(entries):
    if any(type(e) is not Entry for e in entries):return ()
    # A two-action prefix remains explicitly selectable from a longer path.
    # Suppress it as a separate slot to keep room for another useful branch.
    maximal=[e for e in entries if not any(e.segment.prefix_of(other.segment) for other in entries)]
    return tuple(sorted(maximal,key=lambda e:(-e.witnesses,-e.segment.length,-e.confirmed,e.segment.values())))
