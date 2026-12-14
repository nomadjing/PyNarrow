import subprocess
import sys
import unittest
from importlib.metadata import version


class TestCLI(unittest.TestCase):
    def test_version(self):
        result = subprocess.run(
            [sys.executable, "-m", "pynarrow", "--version"],
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertEqual(result.stdout.strip(), f"pynarrow {version('pynarrow')}")
