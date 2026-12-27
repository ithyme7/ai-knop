"""Verify readback independently of both Android and model success claims."""
from itertools import product
from zlib import crc32
from draft_trial import parse, tag

header = tag(77)+"synthetic\n"
for high, sep, local, delay in product(range(2), range(3), range(2), range(2)):
    prefix = header+"active 2 0\ndraft 2 %d %d 401 1 77 1 0 3 0\n" % (high, sep)
    prefix += "".join("entry %d %d 4 0\n" % pair for pair in ((3, 137), (4, 10), (6, 279), (0, 100)))
    prefix += "do 1 0 1 0 0 2 50 54 0\ndo 2 1 1 0 1 2 63 117 0\n"
    if delay:
        prefix += "do 3 2 0 0 1 2 5 122 0\n"
    for state in (2, 3):
        prefix += "do %d %d 1 %d 1 2 15 %d 0\n" % (state+1+delay, state, local, 200+state*50)
    assert parse(prefix, header) is None
    goal = ("Ideeën" if high else "Café")+(" ", " - ", " / ")[sep]+("279" if high else "10")
    check = crc32(goal.encode())
    line = "readback 1 %d %d %d 720 423 0\n" % (len(goal), check//65536, check % 65536)
    good = prefix+line+"verified 425 0\n"
    assert parse(good, header)["success"]
    assert not parse(prefix+"motion 424 0\n", header)["success"]
    assert not parse(prefix+line.replace("readback 1 ", "readback 0 ")+"failed 424 0\n", header)["success"]
    for corrupted in (good.replace("entry 4 10 ", "entry 4 279 "), good.replace(" 1 2 63 ", " 3 2 63 "),
                      good.replace("readback 1 ", "readback 0 "), good.replace("do 2 1 ", "do 2 0 "),
                      good.replace("verified", "failed"), good.replace(" 720 423 ", " 720 12 "),
                      good.replace(line, ""), good.replace(" 401 ", " 0 "),
                      good.replace(line, "readback 1 22 665 333 891 424 0\n")):
        try:
            parse(corrupted, header)
        except ValueError:
            continue
        raise AssertionError("Corrupt draft receipt accepted")
print("24 draft routes and 216 corrupted receipts checked")
