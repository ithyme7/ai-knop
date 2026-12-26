#!/usr/bin/env python3
"""One offline command for all candidate tests, including the scale invariant."""
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parent
if __name__=='__main__':
    suite=unittest.defaultTestLoader.discover(str(ROOT/'learned_routes/tests'),top_level_dir=str(ROOT))
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(not result.wasSuccessful())
