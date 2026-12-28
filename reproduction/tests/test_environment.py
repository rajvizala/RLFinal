"""Check the minimum environment for the offline study."""

import platform
import random
import sys
import tempfile
import unittest
from pathlib import Path


class EnvironmentSmokeTest(unittest.TestCase):
    def test_supported_python_runtime(self):
        self.assertEqual(platform.python_implementation(), "CPython")
        self.assertGreaterEqual(sys.version_info[:2], (3, 11))

    def test_seeded_calculation(self):
        first = random.Random(42)
        second = random.Random(42)
        self.assertEqual(
            [first.random() for _ in range(5)],
            [second.random() for _ in range(5)],
        )

    def test_local_file_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = Path(directory) / "fixture.csv"
            contents = "date,price\n2020-01-01,100\n"
            fixture.write_text(contents, encoding="utf-8")
            self.assertEqual(fixture.read_text(encoding="utf-8"), contents)
