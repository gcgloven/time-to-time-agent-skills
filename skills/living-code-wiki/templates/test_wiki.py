"""Fail the test suite when the wiki no longer matches the code: copy into tests/ and set WIKI."""

import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WIKI = ROOT / "docs" / "wiki"  # the folder that holds src/wiki.json


@unittest.skipUnless((WIKI / "manifest.json").exists(), "wiki not built yet")
class WikiMatchesCode(unittest.TestCase):
    def test_check(self):
        result = subprocess.run([sys.executable, str(WIKI / "src" / "livewiki.py"), "check"],
                                cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
