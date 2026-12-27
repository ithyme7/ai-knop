from probe import grade
expected='Android geeft op dit scherm door: Versie: 10.6.7; Aantal: 3341.'
journal=[dict(kind='render'),dict(kind='frame_ready')]
base=dict(profile=[10,4,0],error=None,unstable=False,available=True,answer=None)
a=dict(base);b=dict(base,answer=expected);none=dict(base,available=False)
assert grade('strict','single',a,b,expected,journal)
assert grade('semantic','linked',a,b,expected,journal)
assert grade('semantic','mixed',a,b,expected,journal)
assert not grade('strict','linked',a,b,expected,journal)
assert grade('strict','linked',none,none,expected,journal)
for v in ('unlinked','reverse','extra','desc','click','hidden','duplicate','missing'):
    assert grade('semantic',v,none,none,expected,journal)
    assert not grade('semantic',v,none,b,expected,journal)
    assert not grade('semantic',v,dict(none,error='unavailable'),none,expected,journal)
assert grade('semantic','changed_window',a,dict(none,error='fixture_window_changed'),expected,journal)
assert grade('semantic','changed_value',a,a,expected,journal+[dict(kind='replace')])
assert not grade('semantic','changed_value',a,a,expected,journal)
assert grade('semantic','privacy',dict(none,error='privégegevens'),None,expected,journal)
for kind in ('fixture_invalid','attempt','accepted','rejected','touch_down','touch_up','system_back'):
    assert not grade('semantic','linked',a,b,expected,journal+[dict(kind=kind)])
assert not grade('semantic','linked',a,b,expected,[])
print('Native semantic pair independent grading controls passed; synthetic only.')
