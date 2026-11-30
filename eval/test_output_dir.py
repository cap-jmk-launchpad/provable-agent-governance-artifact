#!/usr/bin/env python3
import tempfile
import unittest
from pathlib import Path

from common import REPO_ROOT, assert_output_outside_repo


class TestOutputDir(unittest.TestCase):
    def test_rejects_in_repo(self) -> None:
        with self.assertRaises(ValueError):
            assert_output_outside_repo(REPO_ROOT / "eval" / "results")

    def test_accepts_tmp(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = assert_output_outside_repo(Path(tmp))
            self.assertTrue(path.exists())


if __name__ == "__main__":
    unittest.main()