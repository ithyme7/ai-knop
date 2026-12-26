"""Invalid receipts and incomplete/incomparable model pairs cannot be counted."""
from menu_trial import parse, tag
from benchmark_menus import summary


def rejects(f, *args):
    try:
        f(*args)
    except ValueError:
        return
    raise AssertionError("Expected malformed receipt to be rejected")


def test_device():
    rejects(tag, 65, 'stable')
    head = tag(66, 'stable') + 'synthetic\n'
    row = 'menu 0 3 2 2 2 1234 998 1240 0'
    report = head + 'active 6 0\n' + row + '\nverified 1250 0\n'
    assert parse(report, head) == dict(taps=3, local=2, verified=2, model_calls=2,
                                      total_ms=1234, decision_ms=998)
    for i in range(len(head), len(report)):
        assert parse(report[:i], head) is None
    for bad in ('menu 0 3 2 2 1 1234 998 1240 0', 'menu 0 3 0 2 4 1234 998 1240 0',
                'menu 0 2 2 2 2 1234 998 1240 0', 'menu 13 3 2 2 2 1234 998 1240 0',
                'menu 0 3 2 2 2 1234 1998 1240 0', 'menu 0 3 2 2 2 1234 998 1230 0',
                'menu 0 3 2 2 2 1234 998 1240 0\n'+row, 'stop 10 0', 'private'):
        rejects(parse, report.replace(row, bad), head)
    rejects(parse, report.replace('verified', 'stop'), head)
    other = tag(66, 'control') + 'synthetic\n'
    rejects(parse, report.replace(head, other), other)
    assert tag(66, 'detour') == 'AICHECKN '
    rejects(tag, 66, 'handoff')
    rejects(tag, 66, 'discard')
    assert tag(67, 'handoff') == 'AICHECKP '
    assert tag(67, 'discard') == 'AICHECKQ '


def test_comparison():
    a = dict(arm='control',case='travel',repeat=0,model='test',ok=True,calls=3,
             completed=3,verified=0,local=1,total=5.0)
    b = dict(a,arm='candidate',calls=2,completed=2,verified=2,local=2,total=3.0)
    assert summary([a,b])['candidate']['calls']==2
    for bad in (dict(b,ok=False),dict(b,model=''),dict(b,model='different'),dict(b,completed=1),
                dict(b,repeat=1),dict(b,case='book'),dict(b,calls=0,completed=0)):
        assert not summary([a,bad])['comparable']
    assert not summary([a,b,b,a])['comparable']
    assert not summary([])['comparable']


if __name__ == '__main__':
    test_device()
    test_comparison()
    print('Menu trial receipts and model comparison checks OK')
