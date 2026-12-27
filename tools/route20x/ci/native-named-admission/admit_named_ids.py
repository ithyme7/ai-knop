#!/usr/bin/env python3
"""Permit two previously omitted synthetic named corpus IDs in a disposable observer.
No additional action, review, timeout, goal or oracle permissions.
"""
import hashlib,sys
from pathlib import Path
OLD=b'case-00(?:0[0-3]|2[0-3])'
NEW=b'case-00(?:0[012367]|2[0-3])'
EXPECTED={
    ('admitted-observer-source','StudyObserver.java'):(
        'd819b9c5803c190914f00d1d023b53f934e8f5d51e728457bcf372d37a22df05',
        'a8fa05a16b8d6d33ca23c82fb9dc0b9590bcf4debf0aafdde3dfbb97e39153d7'),
    ('cross-observer-src','NavObserver.java'):(
        'f7ff8db645d8a5f98988af8ccdac2fdd6ab571de04ae9b6ef6fba79c35cd70e2',
        '8c62fc59701942bc9758a3101a2947fcc89f14bdaff2f36357e97f21f052ce89')
}
def patch(path):
    if path.is_symlink():raise ValueError('symlink not allowed')
    key=(path.parent.name,path.name)
    if key not in EXPECTED:raise ValueError('not disposable observer source')
    before=path.read_bytes()
    orig,expected=EXPECTED[key]
    if hashlib.sha256(before).hexdigest()!=orig or before.count(OLD)!=1:raise AssertionError('observer source drift')
    after=before.replace(OLD,NEW)
    if hashlib.sha256(after).hexdigest()!=expected:raise AssertionError('observer patch drift')
    path.write_bytes(after)
    print(f'finite named IDs only: {orig} -> {expected}')
if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('usage: admit_named_ids.py DISPOSABLE_OBSERVER_SOURCE')
    patch(Path(sys.argv[1]))
