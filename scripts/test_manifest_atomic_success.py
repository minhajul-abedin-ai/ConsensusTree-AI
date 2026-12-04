"""Offline regression: successful manifest replacement leaves no temporary files."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("production_pairs_manifest.py")


class AtomicSuccessTests(unittest.TestCase):
    def test_success_replaces_existing_manifest_without_temp_artifacts(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "benchmark.json"
            destination = root / "manifest.json"
            destination.write_text("stale manifest\\n", encoding="utf-8")
            source.write_text(json.dumps({
                "benchmark_type": "production_Council_vs_single_model",
                "cases": [{
                    "id": "synthetic-case",
                    "source_sha256": "b" * 64,
                    "baseline": "synthetic baseline",
                    "council": "synthetic council",
                    "completion": "complete",
                }],
            }), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(SCRIPT), str(source), str(destination)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(destination.read_text(encoding="utf-8")), {
                "records": [
                    {"case_id": "synthetic-case", "arm": "baseline", "case_sha256": "b" * 64},
                    {"case_id": "synthetic-case", "arm": "council", "case_sha256": "b" * 64},
                ],
            })
            self.assertEqual(list(root.glob(".manifest.json.*.tmp")), [])


if __name__ == "__main__":
    unittest.main()
