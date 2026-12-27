"""An Android pass bit alone must never pass the independent verifier."""
from reading_trial import parse, tag

header = tag(73) + "synthetic\n"
rows = [(100 + i, 30 + i, 11 if i % 2 else 10) for i in range(12)]
data = header + "active 30 0\ntask 0 11 2 0 1 3 1 0 90 1 0 60 0\nlayout 840 2520 1 61 0\n"
data += "".join("row %d %d %d 62 0\n" % row for row in rows)
data += ("turn 1 0 1 0 1500 0 1 1600 0\nmoved 0 1 840 1603 0\nturn 2 1 1 1 4 0 1 1610 0\nmoved 1 2 1680 1616 0\n"
         "turn 3 2 3 0 1700 1 1 3340 0\nscore 7 103 33 6 1 3340 0\nverified 3350 0\n")
assert parse(data, header)["success"]
pixels = data.replace(" 1600 0", " 0 1600 0").replace(" 1610 0", " 1 1610 0").replace(" 3340 0\nscore", " 1 3340 0\nscore")
tested = parse(pixels, header)
assert tested["success"] and tested["pixels_verified"] == 3 and tested["translations"] == 2
for invalid in [pixels.replace(" 1 1610 0", " 2 1610 0"), pixels.replace(" 0 1600 0", " 1600 0")]:
    try:
        parse(invalid, header)
    except ValueError:
        continue
    raise AssertionError("Inconsistent viewport check accepted")
for cut in range(len(header), len(data)):
    assert parse(data[:cut], header) is None
for source, target in [("103 33 6", "107 37 6"), (" 33 6 1 ", " 33 6 0 "), ("score 7", "score 5"),
                       ("turn 2 1", "turn 2 2"), ("1700 1", "1700 0"), ("turn 2 1 1", "turn 2 1 2"),
                       (" 90 1 0 60", " 90 1 0 999"), ("1700", "9999"), ("verified", "failed"),
                       ("row 103", "row 101"), ("row 106", "row 107"), ("840 2520", "800 2520"), ("1 2 1680", "1 2 0"),
                       ("moved 1 2 1680 1616 0\n", "")]:
    bad = data.replace(source, target)
    assert bad != data
    try:
        parse(bad, header)
    except ValueError:
        continue
    raise AssertionError("Corrupt receipt accepted")
assert not parse(data.replace("103 33 6", "107 37 6").replace("verified", "failed"), header)["success"]
assert not parse(data.split("turn 2")[0]+"stop 1630 0\n", header)["success"]
print("Generated pages, interrupted transfers, stale, reordered, wrong value, wrong proof and false pass OK")
