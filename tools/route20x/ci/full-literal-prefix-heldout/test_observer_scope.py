import re,unittest
from prepare_observer import OLD,NEW,rewrite
from grade_heldout import IDS
class HeldoutScope(unittest.TestCase):
    def test_exact_frozen_selection(self):
        want={k for group in IDS for k in group}
        self.assertEqual(len(want),16)
        actual={f'case-{n:04d}' for n in range(10000) if re.fullmatch(NEW,f'case-{n:04d}')}
        self.assertEqual(actual,want)
        self.assertTrue(all(not re.fullmatch(OLD,k) for k in want if k not in ('case-0020','case-0021','case-0022','case-0023')))
    def test_fail_changed_source(self):
        with self.assertRaises(AssertionError):rewrite(b'variant.matches("'+OLD.encode()+b'")')
if __name__=='__main__':unittest.main()
