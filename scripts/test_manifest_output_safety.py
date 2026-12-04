"""Regression checks for safe output handling by the production adapter.

Synthetic inputs only; no provider calls or empirical performance claims.
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ADAPTER = Path(__file__).with_name("production_pairs_manifest.py")


class ManifestOutputSafetyTests(unittest.TestCase):
    def test_failed_conversion_does_not_overwrite_existing_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "invalid.json"
            output = root / "approved-manifest.json"
            original = b'{"records":[{"preserved":"do not overwrite"}]}\n'
            output.write_bytes(original)
            source.write_text(
                json.dumps(
                    {
                        "benchmark_type": "production_Council_vs_single_model",
                        "cases": [
                            {
                                "id": "synthetic-1",
                                "source_sha256": "a" * 64,
                                "baseline": "synthetic baseline",
                                "council": {"answer": "synthetic council"},
                                "completion": "partial",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            result = subprocess.run(
                [sys.executable, str(ADAPTER), str(source), str(output)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("council execution not complete", result.stderr)
            self.assertEqual(output.read_bytes(), original)

    def test_successful_conversion_replaces_existing_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "complete.json"
            output = root / "manifest.json"
            output.write_text("old content", encoding="utf-8")
            source.write_text(
                json.dumps(
                    {
                        "benchmark_type": "production_Council_vs_single_model",
                        "cases": [
                            {
                                "id": "synthetic-1",
                                "source_sha256": "a" * 64,
                                "baseline": "synthetic baseline",
                                "council": {"answer": "synthetic council"},
                                "completion": "complete",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            result = subprocess.run(
                [sys.executable, str(ADAPTER), str(source), str(output)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            records = json.loads(output.read_text(encoding="utf-8"))["records"]
            self.assertEqual(["baseline", "council"], [row["arm"] for row in records])


if __name__ == "__main__":
    unittest.main()
