"""Confirm redirects, wrong paths, stale presses and final output independently."""
from itertools import product
from widget_trial import parse, tag

header = tag(75)+"synthetic\n"
for a, b, c, word, extra in product(range(3), repeat=5):
    path = (a, b+3, c+6)
    lines = ["active 2 0", "route %d %d %d %d %d 0 73 1 0 807 3 0" % (*path, word, extra)]
    receipts = [(0, 9, 5), (5, 11, 0), (0, 12, 0)]
    for i, button in enumerate(path):
        start = i
        if extra and i == extra:
            receipts.append((i, 10, 4))
            start = 4
        receipts.append((start, button, i+1))
    for tick, (before, button, after) in enumerate(receipts, 1):
        lines.append(f"press {tick} {before} {button} {after} 0 0 2 {10*tick} 0")
    count = len(receipts)+1
    lines.append(f"finish {count} 3 {word+1} {word+1} 0 1 1 2 90 0")
    data = header+"\n".join(lines)+"\nverified 100 0\n"
    result = parse(data, header)
    assert result["success"] and result["moves"] == len(receipts)-1
    for original, altered in (("press 1 0 9 5", "press 1 0 9 1"), ("press 2 5 11", "press 2 5 9"),
                              ("0 1 1 2 90", "0 0 1 2 90"), ("verified", "failed"),
                              ("0 1 1 2 90", "1 1 1 2 90"), (" 0 0 2 10 ", " 0 1 2 10 ")):
        assert original in data
        try:
            parse(data.replace(original, altered), header)
        except ValueError:
            continue
        raise AssertionError("Corrupt widget result accepted")
for cut in range(len(header), len(data)):
    assert parse(data[:cut], header) is None
print("243 routes, detours, dead ends, 1458 altered receipts and partial transmissions OK")
