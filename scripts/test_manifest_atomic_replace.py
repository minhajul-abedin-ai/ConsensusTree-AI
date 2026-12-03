"""Synthetic failure-injection checks for atomic manifest replacement."""

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).with_name("production_pairs_manifest.py")
spec = importlib.util.spec_from_file_location("production_pairs_manifest_atomic", SCRIPT)
adapter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(adapter)


class AtomicManifestTests(unittest.TestCase):
    def test_failed_replace_preserves_prior_manifest_and_cleans_temp(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, destination = root / "input.json", root / "manifest.json"
            previous = b"previous approved manifest\n"
            destination.write_bytes(previous)
            source.write_text(json.dumps({
                "benchmark_type": "production_Council_vs_single_model",
                "cases": [{
                    "id": "synthetic-1", "source_sha256": "a" * 64,
                    "baseline": "synthetic baseline", "council": "synthetic council",
                    "completion": "complete",
                }],
            }), encoding="utf-8")
            with patch.object(sys, "argv", [str(SCRIPT), str(source), str(destination)]):
                with patch.object(adapter.os, "replace", side_effect=OSError("injected failure")):
                    with self.assertRaises(SystemExit) as error:
                        adapter.main()
            self.assertEqual(error.exception.code, 1)
            self.assertEqual(destination.read_bytes(), previous)
            self.assertEqual(list(root.glob(".manifest.json.*.tmp")), [])


if __name__ == "__main__":
    unittest.main()
