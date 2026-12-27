"""Offline checks for the numeric measurement, with no Android launch."""
import unittest

from fifty_trial import parse, tag

HEADER = tag(69) + "0" * 24 + "\n"
START = HEADER + "active 123 0\n"
ROW = "sample 50 30 100 40 400 1234 1000000 0 42 100 10 544 1\n"
END = "verified 214 50\n"


class Receipts(unittest.TestCase):
    def test_batch_then_final(self):
        for count in range(51):
            self.assertIsNone(parse(START + ROW * count, HEADER))
        result = parse(START + ROW * 50 + END, HEADER)
        self.assertEqual((result["verified"], result["median_ms"], result["p95_ms"]), (50, 1, 1))

    def test_stop_even_after_last_click(self):
        for count in range(51):
            with self.assertRaises(ValueError):
                parse(START + ROW * count + f"stop 212 {count}\n", HEADER)

    def test_missing_or_unproven(self):
        for content in (ROW * 49, ROW * 51, ROW.replace(" 544 ", " 0 ") * 50,
                        ROW.replace(" 1234 ", " 0 ") * 50, ROW * 49 + "sample 1\n"):
            with self.assertRaises(ValueError):
                parse(START + content + END, HEADER)
        complete = START + ROW * 50 + END
        for bad in (complete.replace("214 50", "214 49"), complete.replace("214 50", "7 50"),
                    complete.replace("AICHECKS", "AICHECKR")):
            with self.assertRaises(ValueError):
                parse(bad, HEADER)
        with self.assertRaises(ValueError):
            tag(68)


if __name__ == "__main__":
    unittest.main()
