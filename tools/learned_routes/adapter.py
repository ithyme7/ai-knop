"""Reference scanner adapter, to be called on the trusted side only.

The caller must inspect *all* controls (including duplicates beyond UI cap),
provenance and app/profile/version before using this adapter. No raw fields are
retained in Screen, and arbitrary non-navigation controls invalidate the menu.
"""
from .observation import Screen
from .vocabulary import BY_LABEL


def observation(scope, window, tick, options, generation, *, clean, evidence, permitted, pending_read):
    controls = []
    # Unknown, ambiguous, gated, editable, scrollable or content options are
    # not safe structural menus. Even a single unknown label fails closed.
    if type(options) not in (tuple, list) or len(options) > 16:
        clean = False
        options = ()
    for row in options:
        if type(row) is not tuple or len(row) != 2 or row[0] != 'nav' or type(row[1]) is not str:
            clean = False
            break
        code = BY_LABEL.get(row[1])
        if code is None:
            clean = False
            break
        controls.append(code)
    return Screen(scope, window, tick, tuple(controls) if clean is True else (), generation,
                  plain=clean, evidence=evidence, permitted=permitted, pending_read=pending_read)
