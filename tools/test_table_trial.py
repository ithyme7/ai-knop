"""Offline-only checks for the numeric Android table trial receipt."""
from table_trial import parse, trial_tag


def test_receipt():
    head = "AICHECKE synthetic\n"
    report = head + "active 30 0\n"
    for tick, action in enumerate([2, 2, 1, 1, 1, 1, 1, 3, 4], 1):
        up, down = int(tick != 3), int(tick < 8)
        moved, local = int(1 < tick < 9), int(tick < 9)
        report += f"view {tick} {up} {down} {moved} {tick} {3*tick} {100*tick} 25 {local} {action}\n"
    report += "grade 0 127 7 1 930\nmeasured 960 9\n"
    assert parse(report, head) == dict(checks=7, scrolls=7, model_calls=1, model_ms=25, total_ms=930)
    assert trial_tag(56, False) == trial_tag(58, False) == "AICHECKE "
    tag = trial_tag(58, True)
    assert tag == "AICHECKK "
    mixed = tag + "synthetic\n"
    assert parse(report.replace(head, mixed), mixed) == parse(report, head)
    assert trial_tag(62, True, True) == "AICHECKL "
    gated = "AICHECKL synthetic\n"
    recovery = report.replace(head, gated).replace("grade 0", "guard 235\ngrade 0")
    assert parse(recovery, gated) == dict(parse(report, head), guard_ms=235)
    for bad in (report.replace(head, gated), recovery.replace("guard 235", "guard 0"),
                recovery.replace("guard 235", "guard 955"), recovery.replace("235", "2601"),
                recovery.replace("guard 235", "guard private"), recovery.replace("guard 235", "guard 1\nguard 2")):
        try:
            parse(bad, gated)
        except ValueError:
            continue
        raise AssertionError("Invalid recovery proof")
    for version, mode in [(61, True), (62, False)]:
        try:
            trial_tag(version, mode, True)
        except ValueError:
            continue
        raise AssertionError("Missing recovery precondition")
    for version, mode in [(55, False), (56, True), (57, True)]:
        try:
            trial_tag(version, mode)
        except ValueError:
            continue
        raise AssertionError("This Android version cannot run the requested trial")
    for n in range(len(head), len(report)):
        assert parse(report[:n], head) is None
    for bad in [head+"stop 20 0\n", head+"active 1 0\nstop 20 0\n",
                report.replace("view 2 1 1 1", "view 2 1 1 0"),
                report.replace("127 7 1", "127 7 2"), report.replace("127 7", "119 7"),
                report.replace(" 960 9", " 960 8"), report.replace(" 0 4\n", " 1 4\n"),
                report.replace("grade 0", "grade 3"), report.replace("synthetic", "other")]:
        try:
            parse(bad, head)
        except ValueError:
            continue
        raise AssertionError("Invalid trial accepted")


if __name__ == "__main__":
    test_receipt()
    print("Synthetic table receipts, cancellation, movement and final verification OK")
